from odoo import fields, models


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    hidden_in_form = fields.Boolean(
        string="Ocultar",
        help="Oculta la línea en el formulario. No afecta facturas, reportes ni totales.",
    )
