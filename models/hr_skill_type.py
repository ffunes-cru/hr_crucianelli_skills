"""@file
Escala F09-07 de polivalencia sobre los tipos y niveles de habilidad de `hr_skills` (fase 5, paso 2).

La app usaba cinco valores: -1 no aplica, 0 en entrenamiento con supervisión, 1 puede realizar con supervisión,
2 autónomo y 3 puede entrenar a otros. "Sin evaluar" no es un nivel: es no tener calificación. Cada nivel guarda su
valor para poder contar la cobertura (personas con nivel 2 o más) sin depender del nombre.
"""
from odoo import fields, models

## Valor desde el que una persona cuenta para la cobertura de una función: 2, autónomo.
AUTONOMOUS_VALUE = 2


class HrSkillType(models.Model):
    """Tipo de habilidad: la F09-07 se marca para separarla del resto (idiomas, certificaciones...)."""

    _inherit = "hr.skill.type"

    is_polyvalence = fields.Boolean(
        string="Escala F09-07", help="Las habilidades de este tipo son funciones de la matriz de polivalencia.")


class HrSkillLevel(models.Model):
    """Nivel con su valor en la escala F09-07."""

    _inherit = "hr.skill.level"

    polyvalence_value = fields.Integer(
        string="Valor F09-07", help="-1 no aplica; 0 a 3 según la escala. Solo cuenta en tipos con escala F09-07.")
