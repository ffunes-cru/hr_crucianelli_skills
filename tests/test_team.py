"""@file
Tests de los equipos de polivalencia: participación con fechas, varias empresas, externos y quién ve qué.
"""
from datetime import timedelta

from odoo import fields
from odoo.exceptions import AccessError, ValidationError
from odoo.tests import Form, TransactionCase, new_test_user, tagged


class TeamCommon(TransactionCase):
    """Un equipo con su responsable, una persona de otra empresa y una externa."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.today = fields.Date.context_today(cls.env.user)
        cls.otra_empresa = cls.env["res.company"].create({"name": "Empresa B"})
        Department = cls.env["hr.department"]
        cls.logistica = Department.create({"name": "Logística de prueba"})
        cls.pintura = Department.create({"name": "Pintura de prueba"})
        cls.rrhh = new_test_user(cls.env, login="equipo_rrhh", groups="hr.group_hr_user")
        cls.usuario_lider = new_test_user(cls.env, login="equipo_lider", groups="base.group_user")
        cls.usuario_sector = new_test_user(
            cls.env, login="equipo_sector", groups="hr_crucianelli.group_sector_manager")
        cls.usuario_sector.hr_sector_ids = cls.logistica
        cls.interno = new_test_user(cls.env, login="equipo_interno", groups="base.group_user")
        Employee = cls.env["hr.employee"]
        cls.lider = Employee.create({
            "name": "Líder", "user_id": cls.usuario_lider.id, "department_id": cls.pintura.id})
        cls.persona = Employee.create({
            "name": "Persona", "department_id": cls.logistica.id, "user_id": cls.interno.id})
        cls.de_otra = Employee.create({
            "name": "De otra empresa", "company_id": cls.otra_empresa.id, "department_id": cls.pintura.id})
        cls.externa = Employee.create({"name": "Consultora", "employee_type": "contractor"})
        cls.equipo = cls.env["hr.polyvalence.team"].create({
            "name": "Depósito", "department_id": cls.logistica.id, "leader_id": cls.lider.id,
            "member_ids": [(0, 0, {"employee_id": e.id, "date_start": cls.today - timedelta(days=30)})
                           for e in cls.persona | cls.de_otra | cls.externa]})


@tagged("post_install", "-at_install")
class TestTeam(TeamCommon):
    """Lo que definió RR. HH. en hr_crucianelli#18."""

    def test_varias_empresas_externos_y_varios_equipos(self):
        otro = self.env["hr.polyvalence.team"].create({
            "name": "Proyecto", "department_id": self.pintura.id,
            "member_ids": [(0, 0, {"employee_id": self.persona.id})]})
        self.assertEqual((self.equipo.member_count, otro.member_count), (3, 1))
        self.assertEqual(self.persona.department_id, self.logistica, "Conserva su sector")

    def test_baja_del_equipo_por_fecha(self):
        member = self.equipo.member_ids.filtered(lambda m: m.employee_id == self.persona)
        member.date_end = self.today - timedelta(days=1)
        self.assertFalse(member.is_current)
        self.assertEqual(self.equipo._current_members().employee_id, self.de_otra | self.externa)

    def test_quien_egreso_no_cuenta(self):
        self.persona.action_archive()
        self.assertEqual(self.equipo._current_members().employee_id, self.de_otra | self.externa)
        self.assertEqual(self.equipo.member_count, 2)
        self.assertEqual(len(self.equipo.member_ids), 3, "La participación queda en el historial")

    def test_no_se_superpone_en_el_mismo_equipo(self):
        with self.assertRaises(ValidationError):
            self.equipo.member_ids = [(0, 0, {"employee_id": self.persona.id})]

    def test_vuelve_al_equipo(self):
        self.equipo.member_ids.filtered(lambda m: m.employee_id == self.persona).date_end = (
            self.today - timedelta(days=10))
        self.equipo.member_ids = [(0, 0, {"employee_id": self.persona.id})]
        self.assertEqual(self.equipo.member_count, 3)

    def test_integrado_en_otro_sigue_existiendo(self):
        destino = self.env["hr.polyvalence.team"].create({"name": "Destino", "department_id": self.logistica.id})
        self.equipo.merged_into_id = destino
        self.assertTrue(self.equipo.active)
        self.assertEqual(self.equipo.member_count, 3)
        with self.assertRaises(ValidationError):
            destino.merged_into_id = self.equipo

    def test_partes_de_un_equipo(self):
        almacen = self.env["hr.polyvalence.team"].create({
            "name": "Almacén", "department_id": self.logistica.id, "parent_id": self.equipo.id,
            "member_ids": [(0, 0, {"employee_id": self.persona.id}), (0, 0, {"employee_id": self.lider.id})]})
        self.assertEqual(almacen.display_name, "Depósito / Almacén")
        self.assertEqual(self.equipo.member_count, 4, "Cuenta a cada persona una vez")

    def test_el_responsable_ve_su_equipo_completo(self):
        """También a quien es de una empresa a la que el responsable no entra. No ve otros equipos ni los edita."""
        otro = self.env["hr.polyvalence.team"].create({"name": "Ajeno", "department_id": self.pintura.id})
        Team = self.env["hr.polyvalence.team"].with_user(self.usuario_lider)
        self.assertEqual(Team.search([("id", "in", (self.equipo | otro).ids)]), self.equipo)
        with Form(Team.browse(self.equipo.id)) as form:
            nombres = [form.member_ids.edit(i).employee_name for i in range(3)]
        self.assertEqual(sorted(nombres), ["Consultora", "De otra empresa", "Persona"])
        with self.assertRaises(AccessError):
            Team.browse(self.equipo.id).name = "Otro nombre"

    def test_el_responsable_de_sector_ve_los_equipos_de_su_sector(self):
        otro = self.env["hr.polyvalence.team"].create({"name": "Ajeno", "department_id": self.pintura.id})
        Team = self.env["hr.polyvalence.team"].with_user(self.usuario_sector)
        self.assertEqual(Team.search([("id", "in", (self.equipo | otro).ids)]), self.equipo)

    def test_un_usuario_interno_no_ve_equipos(self):
        with self.assertRaises(AccessError):
            self.equipo.with_user(self.interno).read(["name"])

    def test_el_responsable_recibe_el_menu(self):
        """Lo nombra RR. HH., que no administra usuarios."""
        menu = self.env.ref("hr_crucianelli_skills.polyvalence_team_menu")
        ve = lambda user: menu.id in self.env["ir.ui.menu"].with_user(user)._visible_menu_ids()  # noqa: E731
        self.assertTrue(ve(self.usuario_lider))
        self.assertFalse(ve(self.interno))
        self.equipo.with_user(self.rrhh).leader_id = self.persona
        self.assertTrue(ve(self.interno))
        self.assertFalse(self.env["hr.polyvalence.team"].with_user(self.usuario_lider).search(
            [("id", "=", self.equipo.id)]), "El anterior deja de verlo")
