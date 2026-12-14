"""@file
Tests de la escala F09-07, el catálogo de funciones y las calificaciones (fase 5, pasos 2 y 3).
"""
from odoo.exceptions import ValidationError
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

    def test_escala_de_cinco_niveles(self):
        self.assertEqual(sorted(self.level), [-1, 0, 1, 2, 3])

    def test_funcion_con_nivel_objetivo_autonomo(self):
        self.assertEqual(self.funcion.target_level_id, self.level[2])

    def test_funcion_sin_sector(self):
        with self.assertRaises(ValidationError):
            self.env["hr.skill"].create({"name": "Sin sector", "skill_type_id": self.f0907.id})
