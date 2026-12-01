from odoo import api, fields, models


class SaleOrder(models.Model):
    _inherit = "sale.order"

    hidden_line_count = fields.Integer(
        string="Líneas ocultas",
        compute="_compute_hidden_line_count",
    )

    @api.depends("order_line.hidden_in_form")
    def _compute_hidden_line_count(self):
        for order in self:
            order.hidden_line_count = len(order.order_line.filtered("hidden_in_form"))
