"""@file
Tests del perfil de puesto (fase 5, paso 1): las líneas se separan en responsabilidades y tareas, el puesto se
busca por código, RR. HH. edita y un usuario interno solo lee, y las líneas siguen la regla multiempresa del puesto.
"""
from odoo.exceptions import AccessError
from odoo.tests import Form, TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestJobProfile(TransactionCase):
    """Perfil de puesto sobre `hr.job`."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.job = cls.env["hr.job"].create({
            "name": "Soldador MIG", "code": "PRD-07", "mission": "Soldar conjuntos según plano.",
            "duty_ids": [
                (0, 0, {"kind": "responsibility", "name": "Cumplir las normas de seguridad"}),
                (0, 0, {"kind": "task", "name": "Preparar la máquina"}),
                (0, 0, {"kind": "task", "name": "Controlar la soldadura"}),
            ],
            "requirement_ids": [
                (0, 0, {"category": "education", "requirement": "mandatory", "name": "Técnica", "level": "Secundario"}),
                (0, 0, {"category": "experience", "requirement": "desirable", "name": "Soldadura MIG",
                        "duration": "2 años"}),
            ],
        })
        cls.rrhh = new_test_user(cls.env, login="rrhh_perfil", groups="hr.group_hr_user")
        cls.interno = new_test_user(cls.env, login="interno_perfil", groups="base.group_user")

    def test_responsabilidades_y_tareas_por_separado(self):
        self.assertEqual(len(self.job.responsibility_ids), 1)
        self.assertEqual(self.job.task_ids.mapped("name"), ["Preparar la máquina", "Controlar la soldadura"])

    def test_perfiles_de_puestos_desde_empleados(self):
        """El catálogo conserva la acción, los permisos y la ficha de los puestos."""
        menu = self.env.ref("hr_crucianelli.hr_job_menu")
        action = self.env.ref("hr_crucianelli.hr_job_action")
        self.assertEqual(menu.name, "Perfiles de puestos")
        self.assertEqual(menu.parent_id, self.env.ref("hr.menu_hr_root"))
        self.assertEqual(menu.action, action)
        self.assertEqual(action.name, menu.name)
        self.assertEqual(action.res_model, "hr.job")

    def test_tarea_nueva_desde_la_ficha(self):
        """La lista de tareas de la ficha crea líneas de tipo tarea, aunque el tipo no se vea."""
        with Form(self.job.with_user(self.rrhh)) as form:
            with form.task_ids.new() as line:
                line.name = "Limpiar el puesto"
        self.assertIn("Limpiar el puesto", self.job.task_ids.mapped("name"))
        self.assertEqual(len(self.job.responsibility_ids), 1)

    def test_busca_por_codigo(self):
        self.assertEqual(self.env["hr.job"].name_search("PRD-07"), [(self.job.id, self.job.display_name)])

    def test_interno_lee_y_no_edita(self):
        self.assertTrue(self.job.with_user(self.interno).requirement_ids)
        with self.assertRaises(AccessError):
            self.job.requirement_ids[0].with_user(self.interno).name = "Otra"

    def test_lineas_de_un_puesto_de_otra_empresa(self):
        """Las líneas siguen al puesto: las de un puesto de otra empresa no se ven."""
        otra = self.env["res.company"].create({"name": "Empresa B"})
        ajeno = self.env["hr.job"].create({
            "name": "Vendedor", "company_id": otra.id, "duty_ids": [(0, 0, {"name": "Vender"})]})
        Duty = self.env["hr.job.duty"].with_user(self.rrhh)
        self.assertFalse(Duty.search([("job_id", "=", ajeno.id)]))
        self.assertTrue(Duty.search([("job_id", "=", self.job.id)]))
