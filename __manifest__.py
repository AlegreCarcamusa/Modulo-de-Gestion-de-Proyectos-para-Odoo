{
    'name': 'Gestión de Proyectos',
    'version': '1.0',
    'summary': 'Gestión de proyectos, trabajos y actividades',
    'description': """Módulo para planificar, organizar y hacer seguimiento de proyectos,
    trabajos y actividades, con responsables, estados, fechas, prioridad,
    avance automático y adjuntos.""",
    'author': 'Ricardo de Toro Fresno',
    'category': 'Project',
    'depends': ['base', 'mail'],
    'data': [
        'security/ir.model.access.csv',
        'views/proyecto_views.xml',
        'views/trabajo_views.xml',
        'views/actividad_views.xml',
        'views/menus.xml',
    ],
    'demo': [
        'data/demo_project_management.xml',
    ],
    'images': ['static/description/icon.png'],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}

