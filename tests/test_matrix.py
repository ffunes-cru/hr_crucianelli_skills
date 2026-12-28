"""@file
Tests de la matriz F09-07: participantes, cobertura y, sobre todo, quién califica a quién.
"""
from datetime import timedelta

from odoo.exceptions import AccessError, UserError
from odoo.tests import HttpCase, tagged

from .test_team import TeamCommon


class MatrixCommon(TeamCommon):
    """Una función de Logística sobre el equipo de `TeamCommon`."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        f0907 = cls.env.ref("hr_crucianelli_skills.skill_type_f0907")
        cls.puesto = cls.env["hr.job"].create({"name": "Clarkista de prueba"})
        Skill = cls.env["hr.skill"]
        cls.recibir = Skill.create({
            "name": "Recibir materiales", "skill_type_id": f0907.id, "department_id": cls.logistica.id,
            "category": "RECEPCIÓN", "min_coverage": 1})
        cls.Matrix = cls.env["hr.polyvalence.matrix"]

    def _rate(self, user, employee, value=2, function=None, **kwargs):
        return self.Matrix.with_user(user).rate(employee.id, (function or self.recibir).id, value, **kwargs)

    def _names(self, matrix, key="people"):
        return {row["name"] for row in matrix[key]}


@tagged("post_install", "-at_install")
class TestMatrix(MatrixCommon):
    """Lo que definió RR. HH. en hr_crucianelli#16."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.manejar = cls.recibir.copy({
            "name": "Manejar autoelevador", "job_id": cls.puesto.id, "category": "ALMACÉN"})

    def test_quien_califica_a_quien(self):
        self.lider.additional_department_ids = self.logistica
        fuera = self.env["hr.employee"].create({"name": "Fuera", "department_id": self.logistica.id})
        # usuario: a quién sí
        permitido = {
            self.rrhh: self.persona | self.de_otra | self.externa | self.lider | fuera,
            self.usuario_lider: self.persona | self.de_otra | self.externa,
            self.usuario_sector: self.persona | self.lider | fuera,
            self.interno: self.env["hr.employee"],
        }
        for user, si in permitido.items():
            for employee in self.persona | self.de_otra | self.externa | self.lider | fuera:
                with self.subTest(user=user.login, employee=employee.name):
                    if employee in si:
                        self.assertEqual(self._rate(user, employee)["value"], 2)
                    else:
                        with self.assertRaises(AccessError):
                            self._rate(user, employee)

    def test_nadie_se_califica_a_si_mismo(self):
        self.equipo.member_ids = [(0, 0, {"employee_id": self.lider.id})]
        with self.assertRaises(AccessError):
            self._rate(self.usuario_lider, self.lider)
        self.usuario_sector.employee_id = self.env["hr.employee"].create({
            "name": "Responsable", "user_id": self.usuario_sector.id, "department_id": self.logistica.id})
        with self.assertRaises(AccessError):
            self._rate(self.usuario_sector, self.usuario_sector.employee_id)

    def test_el_responsable_solo_califica_funciones_de_su_equipo(self):
        ajena = self.recibir.copy({"name": "Pintar", "department_id": self.pintura.id})
        with self.assertRaises(AccessError):
            self._rate(self.usuario_lider, self.persona, function=ajena)

    def test_deja_de_calificar_a_quien_salio_del_equipo(self):
        member = self.equipo.member_ids.filtered(lambda m: m.employee_id == self.persona)
        member.date_end = self.today - timedelta(days=1)
        with self.assertRaises(AccessError):
            self._rate(self.usuario_lider, self.persona)

    def test_calificar_deja_historial(self):
        self.env["hr.employee.skill"].create({
            "employee_id": self.persona.id, "skill_id": self.recibir.id,
            "skill_type_id": self.recibir.skill_type_id.id, "valid_from": self.today - timedelta(days=60),
            "skill_level_id": self.Matrix._levels().filtered(lambda lvl: lvl.polyvalence_value == 1).id})
        cell = self._rate(self.usuario_lider, self.persona, 2, note="Ya trabaja solo")
        self.assertEqual((cell["value"], cell["evaluator"], cell["note"]),
                         (2, self.usuario_lider.name, "Ya trabaja solo"))
        ratings = self.persona.employee_skill_ids.filtered(lambda r: r.skill_id == self.recibir)
        self.assertEqual(sorted(ratings.mapped("polyvalence_value")), [1, 2])
        self._rate(self.usuario_lider, self.persona, 2)
        self.assertEqual(len(self.persona.employee_skill_ids), 2, "Repetir el nivel no abre otra")

    def test_nivel_fuera_de_la_escala(self):
        with self.assertRaises(UserError):
            self._rate(self.rrhh, self.persona, 7)

    def test_por_puesto_muestra_principal_y_secundario(self):
        self.persona.job_id = self.puesto
        self.env["hr.employee.job.assignment"].create({
            "employee_id": self.lider.id, "job_id": self.puesto.id, "department_id": self.logistica.id,
            "date_start": self.today})
        matrix = self.Matrix.with_user(self.rrhh).get_matrix(self.logistica.id, False, self.puesto.id)
        self.assertEqual(self._names(matrix), {"Persona", "Líder"})
        self.assertEqual(self._names(matrix, "functions"), {"Recibir materiales", "Manejar autoelevador"})
        self.assertEqual(matrix["job"]["id"], self.puesto.id)

    def test_equipo_con_categoria(self):
        self.equipo.skill_category = "recepción"
        matrix = self.Matrix.with_user(self.usuario_lider).get_matrix(False, self.equipo.id)
        self.assertEqual(self._names(matrix, "functions"), {"Recibir materiales"})
        self.assertEqual(self._names(matrix), {"Persona", "De otra empresa", "Consultora"})

    def test_cobertura_y_no_aplica(self):
        self._rate(self.rrhh, self.persona, 3)
        self._rate(self.rrhh, self.de_otra, 1)
        self._rate(self.rrhh, self.persona, -1, function=self.manejar)
        matrix = self.Matrix.with_user(self.rrhh).get_matrix(False, self.equipo.id)
        functions = {f["name"]: f for f in matrix["functions"]}
        recibir, manejar = functions["Recibir materiales"], functions["Manejar autoelevador"]
        self.assertEqual((recibir["autonomous"], recibir["instructors"], recibir["status"]), (1, 1, "ok"))
        self.assertEqual((manejar["autonomous"], manejar["status"]), (0, "none"))
        self.assertEqual(matrix["summary"], {
            "coverage": 50, "uncovered": 1, "critical": 1, "without_instructor": 1})
        people = {p["name"]: p["polyvalence"] for p in matrix["people"]}
        self.assertEqual(people, {"Persona": 100, "De otra empresa": 0, "Consultora": 0}, "N/A no baja el porcentaje")

    def test_cada_rol_abre_solo_lo_suyo(self):
        with self.assertRaises(AccessError):
            self.Matrix.with_user(self.usuario_lider).get_matrix(self.logistica.id)
        with self.assertRaises(AccessError):
            self.Matrix.with_user(self.usuario_sector).get_matrix(self.pintura.id)
        with self.assertRaises(AccessError):
            self.Matrix.with_user(self.interno).get_matrix(False, self.equipo.id)
        options = self.Matrix.with_user(self.usuario_lider).get_options()
        self.assertEqual([t["id"] for t in options["teams"]], self.equipo.ids)
        self.assertFalse(options["sectors"])
        options = self.Matrix.with_user(self.usuario_sector).get_options()
        self.assertEqual([s["id"] for s in options["sectors"]], self.logistica.ids)
        options = self.Matrix.with_user(self.interno).get_options()
        self.assertFalse(options["teams"] or options["sectors"])


@tagged("post_install", "-at_install")
class TestMatrixTour(MatrixCommon, HttpCase):
    """La pantalla. Sin Chrome (el CI) se saltea."""

    def test_calificar_desde_la_matriz(self):
        # Más gente de la que entra en la pantalla, para comprobar que el pie queda a la vista
        relleno = self.env["hr.employee"].create([{"name": f"Persona {i}"} for i in range(30)])
        self.equipo.member_ids = [(0, 0, {"employee_id": employee.id}) for employee in relleno]
        action = self.env.ref("hr_crucianelli_skills.polyvalence_matrix_action")
        self.start_tour(f"/odoo/action-{action.id}", "hr_crucianelli_matriz", login="equipo_lider")
        rating = self.de_otra.employee_skill_ids
        self.assertEqual((rating.polyvalence_value, rating.note), (2, "Trabaja solo"))
