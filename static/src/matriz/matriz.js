/** @file Pantalla de la matriz de polivalencia F09-07: filtros, grilla y calificación por celda. */
import { Component, onWillStart, useState } from "@odoo/owl";
import { Dialog } from "@web/core/dialog/dialog";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { Layout } from "@web/search/layout";
import { standardActionServiceProps } from "@web/webclient/actions/action_service";

const MODEL = "hr.polyvalence.matrix";

/** Diálogo para elegir el nivel de una persona en una función. */
export class CalificarDialog extends Component {
    static template = "hr_crucianelli_skills.CalificarDialog";
    static components = { Dialog };
    static props = {
        close: Function,
        person: Object,
        fn: Object,
        cell: { type: Object, optional: true },
        levels: Array,
        onRate: Function,
    };

    setup() {
        this.state = useState({
            value: this.props.cell ? this.props.cell.value : null,
            note: "",
            saving: false,
        });
    }

    async save() {
        this.state.saving = true;
        try {
            await this.props.onRate(this.state.value, this.state.note);
            this.props.close();
        } finally {
            this.state.saving = false;
        }
    }
}

export class MatrizPolivalencia extends Component {
    static template = "hr_crucianelli_skills.MatrizPolivalencia";
    static components = { Layout };
    static props = { ...standardActionServiceProps };

    setup() {
        this.orm = useService("orm");
        this.dialog = useService("dialog");
        this.action = useService("action");
        this.display = { controlPanel: {} };
        const { department_id, team_id, job_id } = this.props.action.context || {};
        this.state = useState({
            options: { sectors: [], teams: [], jobs: [], levels: [] },
            department: department_id || false,
            team: team_id || false,
            job: job_id || false,
            matrix: null,
        });
        onWillStart(async () => {
            this.state.options = await this.orm.call(MODEL, "get_options", []);
            const { sectors, teams } = this.state.options;
            // Con una sola opción no hay nada que elegir
            if (!this.state.department && !this.state.team) {
                if (sectors.length === 1) {
                    this.state.department = sectors[0].id;
                } else if (!sectors.length && teams.length === 1) {
                    this.state.team = teams[0].id;
                }
            }
            await this.load();
        });
    }

    /** Equipos del sector elegido, o todos si no se eligió sector. */
    get teams() {
        const { teams } = this.state.options;
        return this.state.department
            ? teams.filter((team) => team.department_id === this.state.department)
            : teams;
    }

    /** Sector de lo que se está viendo: el elegido, o el del equipo. */
    get currentDepartment() {
        const team = this.state.options.teams.find((t) => t.id === this.state.team);
        return this.state.department || (team && team.department_id);
    }

    get jobs() {
        const department = this.currentDepartment;
        return this.state.options.jobs.filter((job) => job.department_ids.includes(department));
    }

    async load() {
        const { department, team, job } = this.state;
        this.state.matrix =
            department || team
                ? await this.orm.call(MODEL, "get_matrix", [department, team, job])
                : null;
    }

    async onChange(filter, ev) {
        this.state[filter] = Number(ev.target.value) || false;
        if (filter === "department") {
            this.state.team = false;
        }
        if (filter !== "job") {
            this.state.job = false;
        }
        await this.load();
    }

    cell(person, fn) {
        return this.state.matrix.cells[person.id][fn.id];
    }

    /** «N/A», el número, o vacío si está sin evaluar. */
    label(cell) {
        if (!cell) {
            return "";
        }
        return cell.value < 0 ? "N/A" : String(cell.value);
    }

    cellClass(cell) {
        return cell ? `o_matriz_nivel o_matriz_nivel_${cell.value < 0 ? "na" : cell.value}` : "o_matriz_nivel";
    }

    cellTitle(person, fn) {
        const cell = this.cell(person, fn);
        const detail = cell
            ? [this.levelName(cell.value), cell.evaluator, cell.date, cell.note].filter(Boolean).join(" · ")
            : "Sin evaluar";
        return `${person.name} · ${fn.name}\n${detail}`;
    }

    levelName(value) {
        const level = this.state.options.levels.find((l) => l.value === value);
        return level ? level.name : "";
    }

    rate(person, fn) {
        if (!person.can_rate) {
            return;
        }
        this.dialog.add(CalificarDialog, {
            person,
            fn,
            cell: this.cell(person, fn),
            levels: this.state.options.levels,
            onRate: async (value, note) => {
                await this.orm.call(MODEL, "rate", [person.id, fn.id, value, note]);
                await this.load();
            },
        });
    }

    openJob() {
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: "hr.job",
            res_id: this.state.matrix.job.id,
            views: [[false, "form"]],
        });
    }
}

registry.category("actions").add("hr_crucianelli_skills.matriz", MatrizPolivalencia);
