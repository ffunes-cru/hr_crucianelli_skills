{
    "name": "Gestión de Personas Crucianelli: Desarrollo y polivalencia",
    "version": "19.0.1.3.0",
    "category": "Human Resources",
    "summary": "Perfil de puesto (misión, responsabilidades, tareas, requisitos) y, en los pasos siguientes, la "
    "polivalencia F09-07",
    "author": "Franco Funes",
    "license": "AGPL-3",
    "depends": [
        "hr_skills",
        "hr_crucianelli",
    ],
    "data": [
        "security/hr_crucianelli_skills_security.xml",
        "security/ir.model.access.csv",
        "data/hr_skill_f0907_data.xml",
        "views/hr_job_views.xml",
        "views/polyvalence_views.xml",
        "views/hr_polyvalence_team_views.xml",
    ],
    "assets": {
        "web.assets_backend": ["hr_crucianelli_skills/static/src/**/*"],
        "web.assets_tests": ["hr_crucianelli_skills/static/tests/tours/**/*"],
    },
    "application": False,
    "installable": True,
}
