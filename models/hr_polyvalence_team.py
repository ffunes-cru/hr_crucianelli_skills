"""@file
Equipos de la polivalencia (fase 5, paso 5).

Un equipo es una agrupación aparte del sector: la persona sigue en su sector y además integra uno o más equipos,
con fechas. Junta gente de varias empresas del grupo y externos, así que el equipo no tiene empresa. Definido por
RR. HH. en ffunes-cru/hr_crucianelli#18.

Un equipo puede estar integrado en otro (se fusionaron, a veces para un proyecto puntual) y sigue existiendo. Puede
también ser parte de otro: Logística tiene Recepción, Almacén, Abastecimiento, Transporte y Gestión, cada uno con
su gente y su categoría de funciones.
"""
from odoo import api, fields, models
from odoo.exceptions import ValidationError
from odoo.fields import Domain


class HrPolyvalenceTeam(models.Model):
    """Equipo con su responsable y sus integrantes."""

    _name = "hr.polyvalence.team"
    _description = "Equipo de polivalencia"
    _inherit = ["mail.thread"]
    _order = "department_id, name, id"
    _parent_store = True

    name = fields.Char(string="Equipo", required=True, tracking=True)
    display_name = fields.Char(recursive=True)
    active = fields.Boolean(string="Activo", default=True, tracking=True)
    department_id = fields.Many2one(
        "hr.department", string="Sector", required=True, index=True, tracking=True, ondelete="restrict",
        help="Sector de las funciones que se califican en el equipo. Los integrantes pueden ser de otros sectores.")
    leader_id = fields.Many2one(
        "hr.employee", string="Responsable", tracking=True, index=True,
        help="Ve a los integrantes de su equipo y los califica.")
    leader_name = fields.Char(related="leader_id.name", string="Nombre del responsable")
    parent_id = fields.Many2one(
        "hr.polyvalence.team", string="Parte de", index=True, ondelete="restrict",
        help="Equipo del que es una parte. Por ejemplo, Almacén es parte de Logística.")
    parent_path = fields.Char(index=True)
    child_ids = fields.One2many("hr.polyvalence.team", "parent_id", string="Partes")
    merged_into_id = fields.Many2one(
        "hr.polyvalence.team", string="Integrado en", index=True, tracking=True, ondelete="restrict",
        help="Equipo con el que se fusionó. El equipo sigue existiendo, con su historial.")
    skill_category = fields.Char(
        string="Categoría de funciones",
        help="Si se completa, la matriz del equipo muestra solo las funciones del sector con esta categoría.")
    member_ids = fields.One2many("hr.polyvalence.team.member", "team_id", string="Integrantes")
    member_count = fields.Integer(string="Integrantes hoy", compute="_compute_member_count", recursive=True)
    note = fields.Text(string="Observaciones")

    @api.depends("name", "parent_id.display_name")
    def _compute_display_name(self):
        """«Logística / Almacén» para una parte."""
        for team in self:
            parent = team.parent_id.sudo().display_name
            team.display_name = f"{parent} / {team.name}" if parent else team.name

    @api.depends("member_ids.date_start", "member_ids.date_end", "member_ids.employee_id.active",
                 "child_ids.member_count")
    @api.depends_context("date")
    def _compute_member_count(self):
        """Personas distintas vigentes hoy, contando las partes."""
        for team in self:
            team.member_count = len(team._current_members().employee_id)

    @api.constrains("parent_id", "merged_into_id")
    def _check_hierarchy(self):
        """@throws ValidationError Un equipo es parte de sí mismo, o la cadena de integraciones se cierra."""
        if self._has_cycle():
            raise ValidationError("Un equipo no puede ser parte de sí mismo.")
        if self._has_cycle("merged_into_id"):
            raise ValidationError("Un equipo no puede estar integrado en sí mismo.")

    def _current_members(self, date=None):
        """Integrantes vigentes del equipo y de sus partes. Quien egresó no cuenta, aunque siga anotado.

        Con `sudo()`: el responsable ve a toda su gente aunque sea de otra empresa. El acceso se controla sobre el
        equipo, que es lo que hay que verificar antes de llamar.

        @param date Fecha (por defecto, hoy).
        @return hr.polyvalence.team.member, con sudo.
        """
        Member = self.env["hr.polyvalence.team.member"].sudo()
        if not self.ids:
            return Member
        return Member.search(
            Domain("team_id", "child_of", self.ids) & Member._current_domain(date)
            & Domain("employee_id.active", "=", True))

    def action_open_matrix(self):
        """Abre la matriz F09-07 del equipo."""
        self.ensure_one()
        action = self.env["ir.actions.client"]._for_xml_id("hr_crucianelli_skills.polyvalence_matrix_action")
        return {**action, "context": {"team_id": self.id}}

    @api.model_create_multi
    def create(self, vals_list):
        teams = super().create(vals_list)
        teams._grant_leader_role()
        return teams

    def write(self, vals):
        result = super().write(vals)
        if "leader_id" in vals:
            self._grant_leader_role()
        return result

    def _grant_leader_role(self):
        """Da el rol *Responsable de equipo* al usuario del responsable.

        El rol solo muestra el menú: qué ve y a quién califica sale de ser hoy el responsable. Por eso no hace falta
        quitarlo cuando cambia. Con `sudo()` porque RR. HH. no administra usuarios.
        """
        group = self.env.ref("hr_crucianelli_skills.group_team_leader")
        users = self.sudo().leader_id.user_id.filtered(
            lambda user: user._is_internal() and group not in user.all_group_ids)
        if users:
            users.write({"group_ids": [(4, group.id)]})


class HrPolyvalenceTeamMember(models.Model):
    """Participación de una persona en un equipo, con fechas."""

    _name = "hr.polyvalence.team.member"
    _description = "Integrante de un equipo de polivalencia"
    _order = "team_id, date_end desc nulls first, id"

    team_id = fields.Many2one(
        "hr.polyvalence.team", string="Equipo", required=True, index=True, ondelete="cascade")
    employee_id = fields.Many2one(
        "hr.employee", string="Persona", required=True, index=True, ondelete="cascade",
        context={"active_test": False})
    # El responsable puede no tener acceso a la empresa de la persona: ve el nombre y el legajo, no la ficha
    employee_name = fields.Char(related="employee_id.name", string="Nombre")
    legajo = fields.Integer(related="employee_id.legajo", string="Legajo", aggregator=None)
    job_id = fields.Many2one("hr.job", string="Puesto en el equipo", help="Vacío: el puesto de su ficha.")
    date_start = fields.Date(string="Desde", required=True, default=fields.Date.context_today)
    date_end = fields.Date(string="Hasta", help="Vacío: sigue en el equipo.")
    is_current = fields.Boolean(string="Vigente", compute="_compute_is_current")

    @api.depends("date_start", "date_end")
    @api.depends_context("date")
    def _compute_is_current(self):
        """Vigente hoy: empezó y no terminó."""
        today = fields.Date.context_today(self)
        for member in self:
            member.is_current = bool(member.date_start) and member.date_start <= today and (
                not member.date_end or member.date_end >= today)

    @api.model
    def _current_domain(self, date=None):
        """@return Dominio de las participaciones vigentes en una fecha (por defecto, hoy)."""
        date = date or fields.Date.context_today(self)
        return Domain("date_start", "<=", date) & (Domain("date_end", "=", False) | Domain("date_end", ">=", date))

    @api.constrains("team_id", "employee_id", "date_start", "date_end")
    def _check_dates(self):
        """@throws ValidationError Fin antes del inicio, o dos participaciones superpuestas en el mismo equipo."""
        for member in self:
            if member.date_end and member.date_end < member.date_start:
                raise ValidationError("La fecha «Hasta» del integrante es anterior a «Desde».")
            domain = [
                ("id", "!=", member.id), ("team_id", "=", member.team_id.id),
                ("employee_id", "=", member.employee_id.id),
                "|", ("date_end", "=", False), ("date_end", ">=", member.date_start),
            ]
            if member.date_end:
                domain.append(("date_start", "<=", member.date_end))
            if self.sudo().search_count(domain, limit=1):
                raise ValidationError(
                    f"{member.employee_id.sudo().name} ya integra el equipo {member.team_id.name} en esas fechas.")
