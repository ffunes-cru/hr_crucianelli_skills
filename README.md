# Gestión de Personas Crucianelli: Desarrollo y polivalencia (Odoo 19)

Fase 5 del reemplazo de la app de Gestión de Personas: perfiles de puesto, polivalencia (matriz F09-07) y, más
adelante, evaluaciones de desempeño. Se apoya en las habilidades estándar de Odoo
([`hr_skills`](https://github.com/odoo/odoo/tree/19.0/addons/hr_skills)) y en `hr_crucianelli`.

Se construye por pasos. **Hechos: pasos 1 a 5** (perfil de puesto, escala y funciones, calificaciones, matriz, equipos).

| Paso | Qué trae | Estado |
|---|---|---|
| 1 | Perfil de puesto: misión, características, ergonomía, responsabilidades, tareas y requisitos | Hecho |
| 2 | Escala F09-07 y catálogo de funciones por sector, con nivel objetivo y cobertura mínima | Hecho |
| 3 | Calificaciones con historial (quién evaluó, observación, origen) y su migración | Hecho |
| 4 | Matriz F09-07 editable por sector, equipo y puesto, con su cobertura | Hecho |
| 5 | Equipos | Hecho |
| 6 | Indicadores: cobertura, riesgo crítico, sin instructor, % de polivalencia, recertificación | Pendiente |
| 7 | Competencias requeridas del puesto y brechas | Pendiente |
| 8 | Evaluaciones de desempeño (módulo aparte, datos sensibles) | Espera |
| 9 | Unión con capacitaciones (fase 4) | Espera |

## Perfil de puesto

En *Empleados › Puestos*, la ficha de cada puesto suma:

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
instalado, carga el perfil de los 184 puestos sin pisar lo que ya se haya cargado en Odoo, las 351 funciones y las
calificaciones con su historial.

## Escala F09-07 y funciones

El tipo de habilidad **Polivalencia F09-07** trae los cinco niveles de la app: N/A (no aplica), 0 (en entrenamiento
con supervisión), 1 (puede realizar con supervisión), 2 (autónomo) y 3 (puede entrenar a otros). "Sin evaluar" no es
un nivel: es no tener calificación. Cada nivel guarda su valor (-1 a 3), así la cobertura se cuenta por valor y no
por nombre.

En *Empleados › Polivalencia › Funciones* cada sector tiene su catálogo. Una función tiene sector (obligatorio),
categoría, puesto (vacío: es de todo el sector), **nivel objetivo** (por defecto 2) y **cobertura mínima**: cuántas
personas tienen que poder hacerla de forma autónoma. Una función que ya no se usa se archiva.

## Calificaciones

*Empleados › Polivalencia › Calificaciones* muestra cada calificación con su sector, función, nivel, desde, hasta,
quién evaluó, origen y observaciones. Abre con las **vigentes**; el filtro **Historial** muestra las cerradas. Se
agrupa por sector, función, persona o nivel, y tiene vista de tabla dinámica.

El historial es el de `hr_skills`: cuando cambia el nivel, la calificación anterior se cierra (fecha de fin: ayer) y
se abre otra. Si se corrige el mismo día, se reemplaza.

En esta pantalla las F09-07 solo las carga RR. HH. (*Empleados: Oficial*); los responsables califican desde la matriz. `hr_skills` deja que cada persona edite
sus propias habilidades; las F09-07 no, para que nadie se califique a sí mismo. Las demás habilidades (idiomas,
por ejemplo) siguen como en el estándar.

## Matriz F09-07

*Empleados › Polivalencia › Matriz F09-07*: personas por funciones, con el nivel vigente. Se elige un sector o un
equipo y, si hace falta, un puesto. Al hacer clic en una celda se elige el nivel; el anterior queda en el historial.

- **Participantes:** de un equipo, sus integrantes vigentes de cualquier empresa. De un sector, su gente (principal,
  adicional o por puesto secundario). Con un puesto, quienes lo tienen como principal o secundario.
- **No aplica:** la función queda fuera de lo que esa persona necesita dominar, y no le baja el porcentaje.
- **Cobertura:** al pie, cuántos la hacen solos (nivel 2 o más) sobre los necesarios. Sin cobertura mínima cargada
  se piden 2, como en la app.

| Rol | A quién califica |
|---|---|
| RR. HH. (*Empleados: Oficial*) | A cualquiera |
| Responsable de sector | A la gente de sus sectores, en las funciones de esos sectores |
| Responsable de equipo | A los integrantes vigentes de su equipo, en las funciones del sector del equipo |

Nadie se califica a sí mismo, salvo RR. HH. El control está en el servidor (`hr.polyvalence.matrix.rate`).

## Equipos

*Empleados › Polivalencia › Equipos*. Los definió RR. HH. en
[hr_crucianelli#18](https://github.com/ffunes-cru/hr_crucianelli/issues/18):

- Un equipo es una agrupación aparte: la persona **sigue en su sector** y puede integrar **varios equipos**, cada
  participación con sus fechas.
- Junta gente de **varias empresas** y **externos** (fichas de contratista). El equipo no tiene empresa.
- **Integrado en:** el equipo con el que se fusionó. Sigue existiendo, con sus integrantes.
- **Parte de:** divide un equipo. Logística tiene Recepción, Almacén, Abastecimiento, Transporte y Gestión, cada
  una con su gente y su **categoría de funciones**.

| Rol | Qué ve |
|---|---|
| Empleados: Oficial | Todos los equipos, y los edita |
| Gestión de Personas: Responsable de sector | Los equipos de sus sectores autorizados |
| Gestión de Personas: Responsable de equipo | Los equipos de los que es responsable, y sus partes |

El rol *Responsable de equipo* se da solo cuando RR. HH. nombra al responsable, si su ficha tiene usuario. De los
integrantes ve nombre, legajo y puesto, también los de otra empresa; no la ficha.

## Instalación

Necesita `hr_crucianelli` y `hr_skills` (estándar).

```bash
./odoo-bin -d <base> -i hr_crucianelli_skills --stop-after-init
./odoo-bin -d <base_de_prueba> -i hr_crucianelli_skills --test-tags=/hr_crucianelli_skills --stop-after-init
```

## Licencia

AGPL-3.0 ([LICENSE](LICENSE)).
