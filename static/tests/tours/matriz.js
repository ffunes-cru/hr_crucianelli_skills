/** @file El responsable de un equipo abre la matriz, califica una celda y ve la cobertura actualizada. */
import { registry } from "@web/core/registry";

registry.category("web_tour.tours").add("hr_crucianelli_matriz", {
    steps: () => [
        {
            content: "Con un solo equipo la matriz ya está abierta",
            trigger: ".o_matriz_persona:contains('De otra empresa')",
        },
        {
            content: "El pie con la cobertura queda a la vista, dentro de la ventana",
            trigger: "tfoot td:contains('0 / 1')",
            run() {
                if (this.anchor.getBoundingClientRect().bottom > window.innerHeight) {
                    throw new Error("La fila de cobertura quedó fuera de la ventana");
                }
            },
        },
        {
            content: "Calificar",
            trigger: "tr:has(.o_matriz_persona:contains('De otra empresa')) .o_matriz_nivel:first",
            run: "click",
        },
        { trigger: ".modal .o_matriz_opcion:contains('2 ·') input", run: "click" },
        { trigger: ".modal textarea", run: "edit Trabaja solo" },
        { trigger: ".modal-footer .btn-primary", run: "click" },
        { trigger: "body:not(:has(.modal))" },
        { trigger: "tr:has(.o_matriz_persona:contains('De otra empresa')) .o_matriz_nivel_2" },
        { trigger: "tfoot td.text-success:contains('1 / 1')" },
    ],
});
