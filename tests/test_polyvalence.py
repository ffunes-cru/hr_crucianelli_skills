"""@file
Tests de la escala F09-07, el catálogo de funciones y las calificaciones (fase 5, pasos 2 y 3).
"""
from datetime import date, timedelta

from odoo.exceptions import AccessError, ValidationError
from odoo.tests import TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestPolyvalence(TransactionCase):
    """Escala, funciones y calificaciones F09-07."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.f0907 = cls.env.ref("hr_crucianelli_skills.skill_type_f0907")
        cls.level = {lvl.polyvalence_value: lvl for lvl in cls.f0907.skill_level_ids}
        cls.produccion = cls.env["hr.department"].create({"name": "Producción"})
        cls.funcion = cls.env["hr.skill"].create({
            "name": "Soldar MIG", "skill_type_id": cls.f0907.id, "department_id": cls.produccion.id,
            "min_coverage": 2})
        cls.operario = new_test_user(cls.env, login="operario_f0907", groups="base.group_user")
        cls.employee = cls.env["hr.employee"].create({"name": "Persona uno", "user_id": cls.operario.id})
        cls.rrhh = new_test_user(cls.env, login="rrhh_f0907", groups="hr.group_hr_user")

    def _rate(self, value, valid_from, user=None, **vals):
        Skill = self.env["hr.employee.skill"].with_user(user) if user else self.env["hr.employee.skill"]
        return Skill.create({
            "employee_id": self.employee.id, "skill_id": self.funcion.id, "skill_type_id": self.f0907.id,
            "skill_level_id": self.level[value].id, "valid_from": valid_from, **vals})

    def test_escala_de_cinco_niveles(self):
        self.assertEqual(sorted(self.level), [-1, 0, 1, 2, 3])

    def test_funcion_con_nivel_objetivo_autonomo(self):
        self.assertEqual(self.funcion.target_level_id, self.level[2])

    def test_funcion_sin_sector(self):
        with self.assertRaises(ValidationError):
            self.env["hr.skill"].create({"name": "Sin sector", "skill_type_id": self.f0907.id})

    def test_rrhh_califica_y_queda_quien_evaluo(self):
        rating = self._rate(2, date.today(), user=self.rrhh)
        self.assertEqual(rating.evaluator, self.rrhh.name)
        self.assertEqual(rating.origin, "manual")
        self.assertEqual(rating.department_id, self.produccion)

    def test_nadie_se_califica_a_si_mismo(self):
        """`hr_skills` deja editar las habilidades propias; las F09-07 no."""
        with self.assertRaises(AccessError):
            self._rate(3, date.today(), user=self.operario)
        rating = self._rate(1, date.today())
        with self.assertRaises(AccessError):
            rating.with_user(self.operario).skill_level_id = self.level[3]
        with self.assertRaises(AccessError):
            rating.with_user(self.operario).unlink()

    def test_las_demas_habilidades_propias_siguen_editables(self):
        idiomas = self.env["hr.skill.type"].create({
            "name": "Idiomas", "skill_level_ids": [(0, 0, {"name": "Básico", "level_progress": 30})],
            "skill_ids": [(0, 0, {"name": "Inglés"})]})
        self.env["hr.employee.skill"].with_user(self.operario).create({
            "employee_id": self.employee.id, "skill_id": idiomas.skill_ids.id, "skill_type_id": idiomas.id,
            "skill_level_id": idiomas.skill_level_ids.id})

    def test_cambio_de_nivel_deja_historial(self):
        """Un nivel nuevo cierra la calificación anterior: queda con fecha de fin, no se pisa."""
        anterior = self._rate(1, date.today() - timedelta(days=90), evaluator="Evaluador A")
        self.employee.with_user(self.rrhh).write({"employee_skill_ids": [(0, 0, {
            "skill_id": self.funcion.id, "skill_type_id": self.f0907.id, "skill_level_id": self.level[2].id,
            "note": "Ya trabaja solo"})]})
        self.assertEqual(anterior.valid_to, date.today() - timedelta(days=1))
        self.assertEqual(anterior.evaluator, "Evaluador A")
        vigente = self.employee.employee_skill_ids.filtered(lambda s: s.skill_id == self.funcion and not s.valid_to)
        self.assertEqual(vigente.skill_level_id, self.level[2])
        self.assertEqual(vigente.note, "Ya trabaja solo")
