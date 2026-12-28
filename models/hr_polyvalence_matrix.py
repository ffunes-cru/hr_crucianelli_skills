"""@file
Matriz F09-07 (fase 5, paso 4): personas por funciones, con el nivel vigente de cada una.

No guarda nada propio: junta las funciones del sector (`hr.skill`), los integrantes de un equipo o la gente de un
sector o puesto, y las calificaciones vigentes (`hr.employee.skill`). Calificar desde acá usa el historial de
`hr_skills`: cierra la calificación anterior y abre otra.

Quién califica (RR. HH., hr_crucianelli#16): RR. HH. a cualquiera; el responsable de sector, a la gente de su sector;
el responsable de equipo, a los integrantes de su equipo. Nadie a sí mismo, salvo RR. HH.

Los datos se leen y escriben con `sudo()` después de controlar el acceso acá, porque quien califica no tiene
permisos sobre las fichas ni, a veces, sobre la empresa de la persona. Solo salen nombre, legajo, puesto y nivel.
"""
from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError
from odoo.fields import Domain

from .hr_skill_type import AUTONOMOUS_VALUE

## Cobertura que se espera de una función que no tiene una cargada, como en la app.
DEFAULT_COVERAGE = 2
INSTRUCTOR_VALUE = 3


class HrPolyvalenceMatrix(models.AbstractModel):
    """Datos y acciones de la pantalla de la matriz."""

    _name = "hr.polyvalence.matrix"
    _description = "Matriz de polivalencia F09-07"

    # ------------------------------------------------------------------
    # Acceso
    # ------------------------------------------------------------------
    @api.model
    def _is_hr(self):
        """@return True si el usuario es de RR. HH. (*Empleados: Oficial*)."""
        return self.env.su or self.env.user.has_group("hr.group_hr_user")

    @api.model
    def _managed_departments(self):
        """@return Sectores, con sus subsectores, que ve completos: todos para RR. HH.; los autorizados para el
        responsable de sector. Con sudo."""
        Department = self.env["hr.department"].sudo()
        if self._is_hr():
            return Department.search([("company_id", "in", [False, *self.env.companies.ids])])
        if self.env.user.has_group("hr_crucianelli.group_sector_manager"):
            return Department.search([("id", "child_of", self.env.user.sudo().hr_sector_ids.ids)])
        return Department

    @api.model
    def _visible_teams(self):
        """@return Equipos que el usuario puede ver, según las reglas de `hr.polyvalence.team`."""
        Team = self.env["hr.polyvalence.team"]
        return Team.search([]) if Team.has_access("read") else Team

    @api.model
    def _led_members(self, department):
        """@return Empleados (sudo) que hoy integran un equipo activo del que el usuario es responsable, para calificar
        funciones de un sector.
        @param department Sector de la función.
        """
        teams = self.env["hr.polyvalence.team"].sudo().search([
            "|", ("leader_id.user_id", "=", self.env.uid), ("parent_id.leader_id.user_id", "=", self.env.uid),
            ("department_id", "parent_of", department.ids)])
        return teams._current_members().employee_id

    @api.model
    def _in_departments_domain(self, departments):
        """@return Dominio de empleados de esos sectores: principal, adicional o puesto secundario vigente."""
        today = fields.Date.context_today(self)
        assigned = self.env["hr.employee.job.assignment"].sudo().search([
            ("department_id", "in", departments.ids), ("date_start", "<=", today),
            "|", ("date_end", "=", False), ("date_end", ">=", today)]).employee_id
        return (Domain("department_id", "in", departments.ids)
                | Domain("additional_department_ids", "in", departments.ids)
                | Domain("id", "in", assigned.ids))

    @api.model
    def _rateable(self, employees, department):
        """Personas a las que el usuario puede calificar en las funciones de un sector.

        @param employees Empleados a evaluar (sudo).
        @param department Sector de las funciones.
        @return El subconjunto de `employees`.
        """
        if self._is_hr():
            return employees
        allowed = employees.browse()
        managed = self._managed_departments()
        if department in managed:
            allowed |= employees.filtered_domain(self._in_departments_domain(managed))
        allowed |= employees & self._led_members(department)
        return allowed.filtered(lambda employee: employee.user_id != self.env.user)

    # ------------------------------------------------------------------
    # Lectura
    # ------------------------------------------------------------------
    @api.model
    def get_options(self):
        """Lo que se puede elegir en los filtros, según el rol.

        @return dict con `sectors`, `teams`, `jobs` y `levels`.
        """
        functions = self.env["hr.skill"].sudo().search([("is_polyvalence", "=", True)])
        with_functions = functions.department_id
        managed = self._managed_departments()
        # Solo sectores con funciones propias o en un subsector
        sectors = managed.filtered(lambda d: any(
            f"/{d.id}/" in f"/{other.parent_path}" for other in with_functions))
        teams = self._visible_teams()
        jobs = functions.job_id
        return {
            "sectors": [{"id": d.id, "name": d.display_name} for d in sectors.sorted("display_name")],
            "teams": [{"id": t.id, "name": t.display_name, "department_id": t.sudo().department_id.id}
                      for t in teams.sorted("display_name")],
            "jobs": [{"id": j.id, "name": j.display_name,
                      "department_ids": functions.filtered(lambda f, j=j: f.job_id == j).department_id.ids}
                     for j in jobs.sorted("display_name")],
            "levels": [{"value": level.polyvalence_value, "name": level.name}
                       for level in self._levels().sorted("polyvalence_value")],
        }

    @api.model
    def _levels(self):
        """@return Niveles de la escala F09-07 (sudo)."""
        return self.env.ref("hr_crucianelli_skills.skill_type_f0907").sudo().skill_level_ids

    @api.model
    def _resolve_scope(self, department_id, team_id):
        """Valida qué se quiere ver.

        @return (sector, equipo), con sudo.
        @throws UserError No se eligió sector ni equipo.
        @throws AccessError El usuario no ve ese sector o ese equipo.
        """
        if team_id:
            team = self.env["hr.polyvalence.team"].browse(team_id)
            team.check_access("read")
            return team.sudo().department_id, team.sudo()
        if not department_id:
            raise UserError("Elegí un sector o un equipo.")
        department = self.env["hr.department"].sudo().browse(department_id)
        if department not in self._managed_departments():
            raise AccessError("No tenés acceso a la matriz de ese sector.")
        return department, self.env["hr.polyvalence.team"].sudo()

    @api.model
    def _participants(self, department, team, job):
        """Personas de la matriz.

        De un equipo, sus integrantes vigentes de cualquier empresa. De un sector, su gente. Con un puesto, quienes lo
        tienen como principal o secundario vigente (o como puesto en el equipo).

        @return hr.employee activos, con sudo.
        """
        Employee = self.env["hr.employee"].sudo()
        members = team._current_members()
        if team:
            employees = members.employee_id.filtered("active")
        else:
            domain = Domain("company_id", "in", self.env.companies.ids)
            if not job:
                sectors = Employee.env["hr.department"].search([("id", "child_of", department.ids)])
                domain &= self._in_departments_domain(sectors)
            employees = Employee.search(domain & job._occupants_domain() if job else domain)
        if team and job:
            in_team = members.filtered(lambda member: member.job_id == job).employee_id
            employees &= in_team | employees.filtered_domain(job._occupants_domain())
        return employees.sorted(lambda e: (e.name or "").lower())

    @api.model
    def _functions(self, department, team, job):
        """@return Funciones F09-07 del sector (sudo); con un puesto, las suyas y las que son de todo el sector."""
        domain = Domain("is_polyvalence", "=", True) & Domain("department_id", "child_of", department.ids)
        if team.skill_category:
            domain &= Domain("category", "=ilike", team.skill_category)
        if job:
            domain &= Domain("job_id", "in", [job.id, False])
        return self.env["hr.skill"].sudo().search(domain).sorted(
            lambda f: (f.category or "", f.sequence, f.name or ""))

    @api.model
    def _current_ratings(self, employees, functions):
        """@return {(id empleado, id función): calificación vigente hoy}, con sudo."""
        today = fields.Date.context_today(self)
        ratings = self.env["hr.employee.skill"].sudo().search([
            ("employee_id", "in", employees.ids), ("skill_id", "in", functions.ids), ("valid_from", "<=", today),
            "|", ("valid_to", "=", False), ("valid_to", ">=", today)], order="valid_from, id")
        return {(r.employee_id.id, r.skill_id.id): r for r in ratings}

    @api.model
    def get_matrix(self, department_id=False, team_id=False, job_id=False):
        """Arma la matriz.

        @param department_id Sector (si no se elige un equipo).
        @param team_id Equipo; manda sobre el sector.
        @param job_id Puesto, opcional.
        @return dict con `functions`, `people`, `cells` ({persona: {función: nivel y detalle}}) y `summary`.
        """
        department, team = self._resolve_scope(department_id, team_id)
        job = self.env["hr.job"].sudo().browse(job_id or [])
        people = self._participants(department, team, job)
        functions = self._functions(department, team, job)
        ratings = self._current_ratings(people, functions)
        rateable = self._rateable(people, department)
        cells = {person.id: {} for person in people}
        for (person_id, function_id), rating in ratings.items():
            cells[person_id][function_id] = self._cell(rating)
        return {
            "title": team.display_name or department.display_name,
            "job": {"id": job.id, "name": job.display_name} if job else False,
            "functions": [self._function_data(function, people, ratings) for function in functions],
            "people": [{
                "id": person.id, "name": person.name, "legajo": person.legajo,
                "job": person.job_id.name or "", "external": person.employee_type in ("contractor", "freelance"),
                "can_rate": person in rateable, **self._person_data(person, functions, ratings),
            } for person in people],
            "cells": cells,
            "summary": self._summary(people, functions, ratings),
        }

    @api.model
    def _cell(self, rating):
        """@return Nivel y trazabilidad de una calificación."""
        return {
            "value": rating.polyvalence_value, "evaluator": rating.evaluator or "", "note": rating.note or "",
            "date": fields.Date.to_string(rating.valid_from),
        }

    @api.model
    def _values(self, people, function, ratings):
        """@return Valores vigentes de una función entre esas personas."""
        return [ratings[p.id, function.id].polyvalence_value for p in people if (p.id, function.id) in ratings]

    @api.model
    def _function_data(self, function, people, ratings):
        """@return Datos de la función y su cobertura: cuántos la hacen solos, cuántos enseñan y cuántos hacen falta."""
        values = self._values(people, function, ratings)
        autonomous = sum(value >= AUTONOMOUS_VALUE for value in values)
        required = function.min_coverage or DEFAULT_COVERAGE
        return {
            "id": function.id, "name": function.name, "category": function.category or "",
            "description": function.description or "", "job": function.job_id.name or "",
            "target": function.target_level_id.polyvalence_value if function.target_level_id else AUTONOMOUS_VALUE,
            "autonomous": autonomous, "instructors": sum(value == INSTRUCTOR_VALUE for value in values),
            "required": required,
            "status": "none" if not autonomous else "low" if autonomous < required else "ok",
        }

    @api.model
    def _person_data(self, person, functions, ratings):
        """@return Polivalencia de la persona: funciones que hace sola sobre las que le aplican."""
        values = [ratings[person.id, f.id].polyvalence_value for f in functions if (person.id, f.id) in ratings]
        applicable = len(functions) - sum(value < 0 for value in values)
        autonomous = sum(value >= AUTONOMOUS_VALUE for value in values)
        return {"polyvalence": round(100 * autonomous / applicable) if applicable else 0}

    @api.model
    def _summary(self, people, functions, ratings):
        """@return Indicadores de la matriz: funciones cubiertas, en riesgo (una sola persona) y sin instructor."""
        counts = []
        for function in functions:
            values = self._values(people, function, ratings)
            counts.append((sum(v >= AUTONOMOUS_VALUE for v in values), sum(v == INSTRUCTOR_VALUE for v in values)))
        covered = sum(autonomous > 0 for autonomous, _instructors in counts)
        return {
            "coverage": round(100 * covered / len(counts)) if counts else 0,
            "uncovered": len(counts) - covered,
            "critical": sum(autonomous == 1 for autonomous, _instructors in counts),
            "without_instructor": sum(not instructors for _autonomous, instructors in counts),
        }

    # ------------------------------------------------------------------
    # Calificar
    # ------------------------------------------------------------------
    @api.model
    def rate(self, employee_id, function_id, value, note=""):
        """Califica a una persona en una función.

        @param value Valor F09-07: -1 (no aplica) a 3.
        @param note Observación, opcional.
        @return La celda como queda.
        @throws AccessError El usuario no puede calificar a esa persona en esa función.
        @throws UserError La función o el nivel no son de la escala F09-07.
        """
        employee = self.env["hr.employee"].sudo().browse(employee_id).exists()
        function = self.env["hr.skill"].sudo().browse(function_id).exists()
        if not employee or not function.is_polyvalence:
            raise UserError("La persona o la función ya no existen.")
        if not self._rateable(employee, function.department_id):
            raise AccessError("No podés calificar a esta persona en esta función.")
        level = self._levels().filtered(lambda lvl: lvl.polyvalence_value == value)[:1]
        if not level:
            raise UserError("El nivel no es de la escala F09-07.")
        current = self._current_ratings(employee, function).get((employee.id, function.id))
        if current and current.skill_level_id == level:
            if note and note != current.note:
                current.note = note
        else:
            employee.write({"employee_skill_ids": [(0, 0, {
                "skill_type_id": function.skill_type_id.id, "skill_id": function.id, "skill_level_id": level.id,
                "evaluator": self.env.user.name, "origin": "manual", "note": note or False})]})
        return self._cell(self._current_ratings(employee, function)[employee.id, function.id])
