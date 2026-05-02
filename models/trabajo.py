from odoo import api, fields, models
from odoo.exceptions import ValidationError


class ProjectManagementTrabajo(models.Model):
    _name = 'project.management.trabajo'
    _description = 'Trabajo'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    # Datos del trabajo dentro del proyecto
    name = fields.Char(required=True, tracking=True)
    descripcion = fields.Text()
    proyecto_id = fields.Many2one(
        'project.management.proyecto',
        required=True,
        ondelete='cascade',
        tracking=True,
    )
    responsable_id = fields.Many2one(
        'res.users',
        string='Responsable',
        default=lambda self: self.env.user,
        tracking=True,
    )
    fecha_inicio = fields.Date(default=fields.Date.context_today, tracking=True)
    fecha_fin = fields.Date(tracking=True)
    estado = fields.Selection(
        selection=[
            ('pendiente', 'Pendiente'),
            ('progreso', 'Progreso'),
            ('revision', 'Revision'),
            ('finalizado', 'Finalizado'),
        ],
        default='pendiente',
        tracking=True,
    )
    # Campo tecnico para recalcular el estado cuando cambian actividades
    auto_estado_finalizado = fields.Boolean(
        compute='_compute_auto_estado_finalizado',
        store=True,
    )
    importancia = fields.Selection(
        selection=[
            ('baja', 'Baja'),
            ('media', 'Media'),
            ('alta', 'Alta'),
            ('urgente', 'Urgente'),
        ],
        default='media',
        tracking=True,
    )
    actividad_ids = fields.One2many(
        'project.management.actividad',
        'trabajo_id',
        string='Actividades',
    )
    # Se calcula en funcion del avance de las actividades
    avance = fields.Float(compute='_compute_avance', store=True)

    @api.depends('estado', 'actividad_ids.avance')
    def _compute_avance(self):
        for trabajo in self:
            # Si esta finalizado, el avance debe ser 100.
            if trabajo.estado == 'finalizado':
                trabajo.avance = 100.0
            elif trabajo.actividad_ids:
                total = sum(trabajo.actividad_ids.mapped('avance'))
                trabajo.avance = total / len(trabajo.actividad_ids)
            else:
                trabajo.avance = 0.0

    @api.depends('actividad_ids.estado')
    def _compute_auto_estado_finalizado(self):
        for trabajo in self:
            # Si todas las actividades estan finalizadas, cerramos el trabajo.
            all_done = bool(trabajo.actividad_ids) and all(
                actividad.estado == 'finalizada' for actividad in trabajo.actividad_ids
            )
            trabajo.auto_estado_finalizado = all_done
            if all_done and trabajo.estado != 'finalizado':
                trabajo.estado = 'finalizado'

    @api.onchange('fecha_inicio', 'fecha_fin', 'proyecto_id')
    def _onchange_validar_fechas(self):
        for trabajo in self:
            proyecto = trabajo.proyecto_id

            # Valida rango interno del trabajo.
            if trabajo.fecha_inicio and trabajo.fecha_fin and trabajo.fecha_fin < trabajo.fecha_inicio:
                trabajo.fecha_fin = False
                return {
                    'warning': {
                        'title': 'Fecha no valida',
                        'message': 'La fecha fin no puede ser anterior a la fecha inicio del trabajo.',
                    }
                }

            if not proyecto:
                continue

            # fecha_inicio no puede ser anterior al inicio del proyecto.
            if proyecto.fecha_inicio and trabajo.fecha_inicio and trabajo.fecha_inicio < proyecto.fecha_inicio:
                trabajo.fecha_inicio = False
                return {
                    'warning': {
                        'title': 'Fecha fuera de rango',
                        'message': 'La fecha inicio del trabajo no puede ser anterior a la fecha inicio del proyecto.',
                    }
                }

            # fecha_inicio no puede ser posterior al fin del proyecto.
            if proyecto.fecha_fin and trabajo.fecha_inicio and trabajo.fecha_inicio > proyecto.fecha_fin:
                trabajo.fecha_inicio = False
                return {
                    'warning': {
                        'title': 'Fecha fuera de rango',
                        'message': 'La fecha inicio del trabajo no puede ser posterior a la fecha fin del proyecto.',
                    }
                }

            # fecha_fin no puede ser anterior al inicio del proyecto.
            if proyecto.fecha_inicio and trabajo.fecha_fin and trabajo.fecha_fin < proyecto.fecha_inicio:
                trabajo.fecha_fin = False
                return {
                    'warning': {
                        'title': 'Fecha fuera de rango',
                        'message': 'La fecha fin del trabajo no puede ser anterior a la fecha inicio del proyecto.',
                    }
                }

            # fecha_fin no puede ser posterior al fin del proyecto.
            if proyecto.fecha_fin and trabajo.fecha_fin and trabajo.fecha_fin > proyecto.fecha_fin:
                trabajo.fecha_fin = False
                return {
                    'warning': {
                        'title': 'Fecha fuera de rango',
                        'message': 'La fecha fin del trabajo no puede ser posterior a la fecha fin del proyecto.',
                    }
                }

    @api.model_create_multi
    def create(self, vals_list):
        today = fields.Date.context_today(self)
        for vals in vals_list:
            # Al finalizar, completa fecha_fin si viene vacia.
            if vals.get('estado') == 'finalizado' and not vals.get('fecha_fin'):
                vals['fecha_fin'] = today
        trabajos = super().create(vals_list)
        trabajos._validar_fechas()
        return trabajos

    def action_finalizar(self):
        self.write({'estado': 'finalizado'})
        return True

    def write(self, vals):
        # Si no se finaliza, mantenemos el comportamiento normal.
        if vals.get('estado') != 'finalizado' or vals.get('fecha_fin'):
            res = super().write(vals)
            self._validar_fechas()
            return res

        # Solo asignamos fecha_fin a registros que aun no la tienen.
        today = fields.Date.context_today(self)
        with_fecha = self.filtered('fecha_fin')
        sin_fecha = self - with_fecha

        if with_fecha:
            super(ProjectManagementTrabajo, with_fecha).write(vals)
        if sin_fecha:
            vals_with_date = dict(vals)
            vals_with_date['fecha_fin'] = today
            super(ProjectManagementTrabajo, sin_fecha).write(vals_with_date)

        self._validar_fechas()
        return True

    def _validar_fechas(self):
        for trabajo in self:
            proyecto = trabajo.proyecto_id

            # La fecha fin no puede ser anterior a la fecha inicio del trabajo.
            if (
                trabajo.fecha_inicio
                and trabajo.fecha_fin
                and trabajo.fecha_fin < trabajo.fecha_inicio
            ):
                raise ValidationError(
                    'La fecha fin del trabajo no puede ser anterior a la fecha inicio.'
                )

            if not proyecto:
                continue

            # El trabajo no puede arrancar antes del inicio del proyecto.
            if proyecto.fecha_inicio and trabajo.fecha_inicio:
                if trabajo.fecha_inicio < proyecto.fecha_inicio:
                    raise ValidationError(
                        'La fecha inicio del trabajo no puede ser anterior a la fecha inicio del proyecto.'
                    )

            # El trabajo no puede terminar despues del fin del proyecto.
            if proyecto.fecha_fin and trabajo.fecha_fin:
                if trabajo.fecha_fin > proyecto.fecha_fin:
                    raise ValidationError(
                        'La fecha fin del trabajo no puede ser posterior a la fecha fin del proyecto.'
                    )

            # El inicio del trabajo no puede estar despues del fin del proyecto.
            if proyecto.fecha_fin and trabajo.fecha_inicio:
                if trabajo.fecha_inicio > proyecto.fecha_fin:
                    raise ValidationError(
                        'La fecha inicio del trabajo no puede ser posterior a la fecha fin del proyecto.'
                    )

            # El fin del trabajo no puede estar antes del inicio del proyecto.
            if proyecto.fecha_inicio and trabajo.fecha_fin:
                if trabajo.fecha_fin < proyecto.fecha_inicio:
                    raise ValidationError(
                        'La fecha fin del trabajo no puede ser anterior a la fecha inicio del proyecto.'
                    )

    @api.constrains('fecha_inicio', 'fecha_fin', 'proyecto_id')
    def _check_fechas(self):
        self._validar_fechas()
