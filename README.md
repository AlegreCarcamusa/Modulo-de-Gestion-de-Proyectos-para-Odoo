# 📋 Gestión de Proyectos — Odoo Module

> Módulo para planificar, organizar y hacer seguimiento de proyectos, trabajos y actividades en Odoo.

---

## ✨ Características

- **Jerarquía de 3 niveles**: Proyectos → Trabajos → Actividades
- **Avance automático**: El progreso se propaga hacia arriba en tiempo real (actividades → trabajos → proyectos)
- **Transición de estados automática**: Cuando todos los trabajos/actividades están finalizados, el estado sube automáticamente
- **Seguimiento completo** con `mail.thread` y `mail.activity.mixin` en todos los modelos
- **Prioridad e importancia** configurables (Baja / Media / Alta / Urgente)
- **Validación de fechas**: Se verifica que las fechas de los elementos hijos estén dentro del rango del padre
- **Datos de demo** incluidos para pruebas rápidas

---

## 🗂️ Estructura de modelos

```
Proyecto
├── name, descripcion, fecha_inicio, fecha_fin
├── prioridad: Baja | Media | Alta | Urgente
├── estado: Borrador → Planificacion → Ejecucion → Finalizado | Cancelado
├── responsable_id (res.users)
├── avance (%) — calculado desde trabajos
└── Trabajos (One2many)
    ├── name, descripcion, fecha_inicio, fecha_fin
    ├── importancia: Baja | Media | Alta | Urgente
    ├── estado: Pendiente → Progreso → Revision → Finalizado
    ├── responsable_id (res.users)
    ├── avance (%) — calculado desde actividades
    └── Actividades (One2many)
        ├── name, detalle, fecha_inicio, fecha_fin
        ├── estado: Pendiente → Curso → Revision → Finalizada | Cancelada
        ├── responsable_id (res.users)
        └── avance (%)
```

---

## ⚙️ Requisitos técnicos

| Requisito | Versión |
|-----------|---------|
| Odoo      | 16 / 17 |
| Python    | 3.10+   |
| Módulos dependientes | `base`, `mail` |

---

## 🚀 Instalación

1. Copia la carpeta `project_management` dentro de tu directorio de addons:
   ```
   /odoo/addons/project_management/
   ```

2. Actualiza la lista de aplicaciones en Odoo:
   - *Ajustes → Activar modo desarrollador → Actualizar lista de aplicaciones*

3. Busca **"Gestión de Proyectos"** e instala.

---

## 📁 Estructura del módulo

```
project_management/
├── __init__.py
├── __manifest__.py
├── data/
│   └── demo_project_management.xml    # Datos de demostración
├── models/
│   ├── __init__.py
│   ├── proyecto.py                    # Modelo principal
│   ├── trabajo.py                     # Trabajos del proyecto
│   └── actividad.py                   # Actividades del trabajo
├── security/
│   └── ir.model.access.csv            # Control de acceso
├── static/
│   └── description/
│       └── icon.png
└── views/
    ├── proyecto_views.xml
    ├── trabajo_views.xml
    ├── actividad_views.xml
    └── menus.xml
```

---

## 🔄 Flujo de estados

```
Proyecto:   Borrador ──► Planificación ──► Ejecución ──► Finalizado
                                                    └──► Cancelado

Trabajo:    Pendiente ──► Progreso ──► Revisión ──► Finalizado

Actividad:  Pendiente ──► En Curso ──► Revisión ──► Finalizada
                                               └──► Cancelada
```

---

## 👤 Autor

**Ricardo de Toro Fresno**  
Licencia: [LGPL-3](https://www.gnu.org/licenses/lgpl-3.0.html)
