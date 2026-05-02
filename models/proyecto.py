from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


class ProjectManagementProyecto(models.Model):
    _name = 'project.management.proyecto'
    _description = 'Proyecto'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    # Datos basicos del proyecto
    name = fields.Char(required=True, tracking=True)
    descripcion = fields.Text()
    fecha_inicio = fields.Date(default=fields.Date.context_today, tracking=True)
    fecha_fin = fields.Date(tracking=True)
    prioridad = fields.Selection(
        selection=[
            ('baja', 'Baja'),
            ('media', 'Media'),
            ('alta', 'Alta'),
            ('urgente', 'Urgente'),
        ],
        string='Prioridad',
        default='media',
        tracking=True,
    )
    estado = fields.Selection(
        selection=[
            ('borrador', 'Borrador'),
            ('planificacion', 'Planificacion'),
            ('ejecucion', 'Ejecucion'),
            ('finalizado', 'Finalizado'),
            ('cancelado', 'Cancelado'),
        ],
        default='borrador',
        tracking=True,
    )
    # Campo tecnico para recalcular el estado cuando cambian trabajos
    auto_estado_finalizado = fields.Boolean(
        compute='_compute_auto_estado_finalizado',
        store=True,
    )
    responsable_id = fields.Many2one(
        'res.users',
        string='Responsable',
        default=lambda self: self.env.user,
        tracking=True,
    )
    trabajo_ids = fields.One2many(
        'project.management.trabajo',
        'proyecto_id',
        string='Trabajos',
    )
    # Se calcula en funcion del avance de los trabajos
    avance = fields.Float(compute='_compute_avance', store=True)

    @api.depends('estado', 'trabajo_ids.avance')
    def _compute_avance(self):
        for proyecto in self:
            # Si esta finalizado, el avance debe ser 100.
            if proyecto.estado == 'finalizado':
                proyecto.avance = 100.0
            elif proyecto.trabajo_ids:
                total = sum(proyecto.trabajo_ids.mapped('avance'))
                proyecto.avance = total / len(proyecto.trabajo_ids)
            else:
                proyecto.avance = 0.0

    @api.depends('trabajo_ids.estado')
    def _compute_auto_estado_finalizado(self):
        for proyecto in self:
            # Si todos los trabajos estan finalizados, cerramos el proyecto.
            all_done = bool(proyecto.trabajo_ids) and all(
                trabajo.estado == 'finalizado' for trabajo in proyecto.trabajo_ids
            )
            proyecto.auto_estado_finalizado = all_done
            if all_done and proyecto.estado != 'finalizado':
                proyecto.estado = 'finalizado'

    @api.model_create_multi
    def create(self, vals_list):
        today = fields.Date.context_today(self)
        for vals in vals_list:
            # Al finalizar, completa fecha_fin si viene vacia.
            if vals.get('estado') == 'finalizado' and not vals.get('fecha_fin'):
                vals['fecha_fin'] = today
        return super().create(vals_list)

    def action_finalizar(self):
        self.write({'estado': 'finalizado'})
        return True

    def write(self, vals):
        # Si no se finaliza, mantenemos el comportamiento normal.
        if vals.get('estado') != 'finalizado' or vals.get('fecha_fin'):
            return super().write(vals)

        # Solo asignamos fecha_fin a registros que aun no la tienen.
        today = fields.Date.context_today(self)
        with_fecha = self.filtered('fecha_fin')
        sin_fecha = self - with_fecha

        if with_fecha:
            super(ProjectManagementProyecto, with_fecha).write(vals)
        if sin_fecha:
            vals_with_date = dict(vals)
            vals_with_date['fecha_fin'] = today
            super(ProjectManagementProyecto, sin_fecha).write(vals_with_date)

        return True

    @api.constrains('fecha_inicio', 'fecha_fin')
    def _check_fechas(self):
        for proyecto in self:
            # La fecha fin no puede ser anterior al inicio.
            if (
                proyecto.fecha_inicio
                and proyecto.fecha_fin
                and proyecto.fecha_fin < proyecto.fecha_inicio
            ):
                raise ValidationError(
                    'La fecha fin del proyecto no puede ser anterior a la fecha inicio.'
                )

    @api.constrains('estado', 'trabajo_ids.estado')
    def _check_estado_finalizado(self):
        for proyecto in self:
            # Solo puede finalizarse si todos los trabajos estan finalizados.
            if proyecto.estado == 'finalizado':
                not_done = proyecto.trabajo_ids.filtered(
                    lambda t: t.estado != 'finalizado'
                )
                if not_done:
                    raise ValidationError(
                        'No se puede finalizar el proyecto con trabajos no finalizados.'
                    )

    def unlink(self):
        for proyecto in self:
            # No se permite borrar proyectos con trabajos, salvo en borrador.
            if proyecto.trabajo_ids and proyecto.estado != 'borrador':
                raise UserError(
                    'No se puede eliminar un proyecto con trabajos asociados '
                    'si no esta en estado borrador.'
                )
        return super().unlink()
