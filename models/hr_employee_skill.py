"""@file
Calificación F09-07 de una persona en una función (fase 5, paso 3).

`hr_skills` ya guarda el historial: cuando cambia el nivel, cierra la calificación anterior (le pone fecha de fin)
y abre otra. Acá se suma lo que guardaba la app en cada cambio: quién evaluó, la observación y el origen.

En `hr_skills` cada persona puede editar sus propias habilidades. Una calificación F09-07 no: la carga RR. HH.
"""
from odoo import _, api, fields, models
from odoo.exceptions import AccessError

ORIGINS = [
    ("manual", "Manual"),
    ("excel", "Excel"),
    ("migration", "Migración"),
    ("bulk", "Edición masiva"),
    ("training", "Capacitación"),
]


class HrEmployeeSkill(models.Model):
    """Habilidad de una persona; si es F09-07, una calificación con su trazabilidad."""

    _inherit = "hr.employee.skill"

    is_polyvalence = fields.Boolean(related="skill_type_id.is_polyvalence", store=True)
    department_id = fields.Many2one(related="skill_id.department_id", string="Sector", store=True)
    polyvalence_value = fields.Integer(related="skill_level_id.polyvalence_value", string="Valor F09-07")
    evaluator = fields.Char(string="Evaluó", default=lambda self: self.env.user.name)
    note = fields.Text(string="Observaciones")
    origin = fields.Selection(ORIGINS, string="Origen", default="manual")

    def _check_polyvalence_access(self):
        """Solo RR. HH. carga, cambia o borra calificaciones F09-07.

        @throws AccessError Un usuario sin *Empleados: Oficial* toca una calificación F09-07.
        """
        if self.env.su or self.env.user.has_group("hr.group_hr_user"):
            return
        if any(self.mapped("is_polyvalence")):
            raise AccessError(_("Las calificaciones de polivalencia (F09-07) las carga RR. HH."))

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        records._check_polyvalence_access()
        return records

    def write(self, vals):
        self._check_polyvalence_access()
        result = super().write(vals)
        self._check_polyvalence_access()
        return result

    def unlink(self):
        self._check_polyvalence_access()
        return super().unlink()
