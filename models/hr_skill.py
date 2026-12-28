"""@file
Función de la matriz de polivalencia (fase 5, paso 2): una habilidad F09-07 de un sector, opcionalmente atada a
un puesto, con su nivel objetivo y su cobertura mínima, como el catálogo de funciones de la app.
"""
from odoo import api, fields, models
from odoo.exceptions import ValidationError

from .hr_skill_type import AUTONOMOUS_VALUE


class HrSkill(models.Model):
    """Habilidad; si es de la escala F09-07, es una función de un sector."""

    _inherit = "hr.skill"

    active = fields.Boolean(default=True)
    is_polyvalence = fields.Boolean(related="skill_type_id.is_polyvalence", store=True)
    department_id = fields.Many2one("hr.department", string="Sector", index=True)
    job_id = fields.Many2one(
        "hr.job", string="Puesto", index="btree_not_null",
        help="Vacío: la función es de todo el sector, no de un puesto.")
    category = fields.Char(string="Categoría")
    description = fields.Text(string="Descripción")
    target_level_id = fields.Many2one(
        "hr.skill.level", string="Nivel objetivo", domain="[('skill_type_id', '=', skill_type_id)]",
        compute="_compute_target_level_id", store=True, readonly=False,
        help="Nivel que se espera de quien cumple la función. Por defecto, 2 (autónomo).")
    min_coverage = fields.Integer(
        string="Cobertura mínima", help="Cuántas personas tienen que poder hacer la función de forma autónoma "
        "(nivel 2 o más).")

    @api.depends("skill_type_id")
    def _compute_target_level_id(self):
        for skill in self:
            if skill.target_level_id.skill_type_id == skill.skill_type_id:
                continue
            levels = skill.skill_type_id.skill_level_ids if skill.is_polyvalence else self.env["hr.skill.level"]
            skill.target_level_id = levels.filtered(lambda level: level.polyvalence_value == AUTONOMOUS_VALUE)[:1]

    @api.constrains("skill_type_id", "department_id", "min_coverage")
    def _check_polyvalence(self):
        """Una función F09-07 es siempre de un sector, y su cobertura no es negativa.

        @throws ValidationError Función sin sector o con cobertura negativa.
        """
        for skill in self.filtered("is_polyvalence"):
            if not skill.department_id:
                raise ValidationError(f"La función '{skill.name}' tiene que tener un sector.")
            if skill.min_coverage < 0:
                raise ValidationError(f"La cobertura mínima de '{skill.name}' no puede ser negativa.")
