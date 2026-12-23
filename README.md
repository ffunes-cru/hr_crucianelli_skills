# Gestión de Personas Crucianelli: Desarrollo y polivalencia (Odoo 19)

Fase 5 del reemplazo de la app de Gestión de Personas: perfiles de puesto, polivalencia (matriz F09-07) y, más
adelante, evaluaciones de desempeño. Se apoya en las habilidades estándar de Odoo
([`hr_skills`](https://github.com/odoo/odoo/tree/19.0/addons/hr_skills)) y en `hr_crucianelli`.

Se construye por pasos. **Hecho: paso 1, perfil de puesto.**

| Paso | Qué trae | Estado |
|---|---|---|
| 1 | Perfil de puesto: misión, características, ergonomía, responsabilidades, tareas y requisitos | Hecho |
| 2 | Escala F09-07 y catálogo de funciones por sector, con nivel objetivo y cobertura mínima | Pendiente |
| 3 | Calificaciones con historial (quién evaluó, observación, origen) y su migración | Pendiente |
| 4 | Matriz F09-07 editable por sector, equipo y puesto | Espera: quién califica |
| 5 | Equipos | Espera: qué son los equipos ([hr_crucianelli#18](https://github.com/ffunes-cru/hr_crucianelli/issues/18)) |
| 6 | Indicadores: cobertura, riesgo crítico, sin instructor, % de polivalencia, recertificación | Pendiente |
| 7 | Competencias requeridas del puesto y brechas | Pendiente |
| 8 | Evaluaciones de desempeño (módulo aparte, datos sensibles) | Espera |
| 9 | Unión con capacitaciones (fase 4) | Espera |

## Perfil de puesto

En *Empleados › Perfiles de puestos*, la ficha de cada puesto suma:

- **Código** y **Área**, junto al sector. El puesto se busca también por código.
- **Descripción**: la descripción estándar del puesto, que sin Reclutamiento quedaba oculta.
- Pestaña **Perfil del puesto**: misión; características (dedicación, turnos, viajes, personal a cargo, si lo
  cubren externos); aspectos ergonómicos (carga física, cognitiva y emocional); responsabilidades y tareas
  principales; requisitos de formación, experiencia y conocimientos, cada uno obligatorio o deseable.

Lo edita RR. HH. (*Empleados: Oficial*); cualquier usuario interno lo lee. Las líneas del perfil siguen la regla
multiempresa del puesto: las de un puesto del grupo las ven todas las empresas.

Quedan para otros pasos: las competencias requeridas (paso 7, en las habilidades del puesto de `hr_skills`) y a
quién reporta cada puesto (organigramas, fase 6).

La migración desde la app la hace el importador de `hr_crucianelli` (`scripts/migracion/`): con este módulo
instalado, carga el perfil de los 184 puestos sin pisar lo que ya se haya cargado en Odoo.

## Instalación

Necesita `hr_crucianelli` y `hr_skills` (estándar).

```bash
./odoo-bin -d <base> -i hr_crucianelli_skills --stop-after-init
./odoo-bin -d <base_de_prueba> -i hr_crucianelli_skills --test-tags=/hr_crucianelli_skills --stop-after-init
```

## Licencia

AGPL-3.0 ([LICENSE](LICENSE)).
