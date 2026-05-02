from odoo import api, fields, models
from odoo.exceptions import ValidationError


class ProjectManagementActividad(models.Model):
    _name = 'project.management.actividad'
    _description = 'Actividad'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    # Datos de seguimiento de actividad
    name = fields.Char(required=True, tracking=True)
    detalle = fields.Text()
    trabajo_id = fields.Many2one(
        'project.management.trabajo',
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
            ('curso', 'Curso'),
            ('revision', 'Revision'),
            ('finalizada', 'Finalizada'),
            ('cancelada', 'Cancelada'),
        ],
        default='pendiente',
        tracking=True,
    )
    avance = fields.Float(default=0.0)

    @api.onchange('estado')
    def _onchange_estado_set_avance(self):
        # Si se marca como finalizada, el avance pasa a 100.
        if self.estado == 'finalizada':
            self.avance = 100.0
            if not self.fecha_fin:
                self.fecha_fin = fields.Date.context_today(self)

    @api.onchange('fecha_inicio', 'fecha_fin', 'trabajo_id')
    def _onchange_validar_fechas(self):
        for actividad in self:
            trabajo = actividad.trabajo_id

            # Valida rango interno de la actividad.
            if actividad.fecha_inicio and actividad.fecha_fin and actividad.fecha_fin < actividad.fecha_inicio:
                actividad.fecha_fin = False
                return {
                    'warning': {
                        'title': 'Fecha no valida',
                        'message': 'La fecha fin no puede ser anterior a la fecha inicio de la actividad.',
                    }
                }

            if not trabajo:
                continue

            # fecha_inicio no puede ser anterior al inicio del trabajo.
            if trabajo.fecha_inicio and actividad.fecha_inicio and actividad.fecha_inicio < trabajo.fecha_inicio:
                actividad.fecha_inicio = False
                return {
                    'warning': {
                        'title': 'Fecha fuera de rango',
                        'message': 'La fecha inicio de la actividad no puede ser anterior a la fecha inicio del trabajo.',
                    }
                }

            # fecha_inicio no puede ser posterior al fin del trabajo.
            if trabajo.fecha_fin and actividad.fecha_inicio and actividad.fecha_inicio > trabajo.fecha_fin:
                actividad.fecha_inicio = False
                return {
                    'warning': {
                        'title': 'Fecha fuera de rango',
                        'message': 'La fecha inicio de la actividad no puede ser posterior a la fecha fin del trabajo.',
                    }
                }

            # fecha_fin no puede ser anterior al inicio del trabajo.
            if trabajo.fecha_inicio and actividad.fecha_fin and actividad.fecha_fin < trabajo.fecha_inicio:
                actividad.fecha_fin = False
                return {
                    'warning': {
                        'title': 'Fecha fuera de rango',
                        'message': 'La fecha fin de la actividad no puede ser anterior a la fecha inicio del trabajo.',
                    }
                }

            # fecha_fin no puede ser posterior al fin del trabajo.
            if trabajo.fecha_fin and actividad.fecha_fin and actividad.fecha_fin > trabajo.fecha_fin:
                actividad.fecha_fin = False
                return {
                    'warning': {
                        'title': 'Fecha fuera de rango',
                        'message': 'La fecha fin de la actividad no puede ser posterior a la fecha fin del trabajo.',
                    }
                }

    @api.model_create_multi
    def create(self, vals_list):
        today = fields.Date.context_today(self)
        for vals in vals_list:
            if vals.get('estado') == 'finalizada':
                vals['avance'] = 100.0
                if not vals.get('fecha_fin'):
                    vals['fecha_fin'] = today
        actividades = super().create(vals_list)
        actividades._validar_fechas()
        return actividades

    def action_finalizar(self):
        self.write({'estado': 'finalizada'})
        return True

    def write(self, vals):
        # Al marcar estado finalizada, forzamos avance al 100.
        if vals.get('estado') == 'finalizada':
            vals = dict(vals)
            vals['avance'] = 100.0
            if not vals.get('fecha_fin'):
                today = fields.Date.context_today(self)
                with_fecha = self.filtered('fecha_fin')
                sin_fecha = self - with_fecha
                if with_fecha:
                    super(ProjectManagementActividad, with_fecha).write(vals)
                if sin_fecha:
                    vals_with_date = dict(vals)
                    vals_with_date['fecha_fin'] = today
                    super(ProjectManagementActividad, sin_fecha).write(vals_with_date)
                self._validar_fechas()
                return True
        res = super().write(vals)
        self._validar_fechas()
        return res

    def _validar_fechas(self):
        for actividad in self:
            trabajo = actividad.trabajo_id

            # La fecha fin no puede ser anterior a la fecha inicio de la actividad.
            if (
                actividad.fecha_inicio
                and actividad.fecha_fin
                and actividad.fecha_fin < actividad.fecha_inicio
            ):
                raise ValidationError(
                    'La fecha fin de la actividad no puede ser anterior a la fecha inicio.'
                )

            if not trabajo:
                continue

            # La actividad no puede arrancar antes del inicio del trabajo.
            if trabajo.fecha_inicio and actividad.fecha_inicio:
                if actividad.fecha_inicio < trabajo.fecha_inicio:
                    raise ValidationError(
                        'La fecha inicio de la actividad no puede ser anterior a la fecha inicio del trabajo.'
                    )

            # La actividad no puede terminar despues del fin del trabajo.
            if trabajo.fecha_fin and actividad.fecha_fin:
                if actividad.fecha_fin > trabajo.fecha_fin:
                    raise ValidationError(
                        'La fecha fin de la actividad no puede ser posterior a la fecha fin del trabajo.'
                    )

            # El inicio de la actividad no puede estar despues del fin del trabajo.
            if trabajo.fecha_fin and actividad.fecha_inicio:
                if actividad.fecha_inicio > trabajo.fecha_fin:
                    raise ValidationError(
                        'La fecha inicio de la actividad no puede ser posterior a la fecha fin del trabajo.'
                    )

            # El fin de la actividad no puede estar antes del inicio del trabajo.
            if trabajo.fecha_inicio and actividad.fecha_fin:
                if actividad.fecha_fin < trabajo.fecha_inicio:
                    raise ValidationError(
                        'La fecha fin de la actividad no puede ser anterior a la fecha inicio del trabajo.'
                    )

    @api.constrains('fecha_inicio', 'fecha_fin', 'trabajo_id')
    def _check_fechas(self):
        self._validar_fechas()
