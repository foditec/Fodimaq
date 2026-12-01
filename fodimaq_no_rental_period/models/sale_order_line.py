from odoo import api, models

from ..tools import strip_rental_period


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    def _get_rental_order_line_description(self):
        # Odoo agrega aquí el texto "del <inicio> al <fin>". Devolvemos vacío.
        return ""

    def _compute_name(self):
        super()._compute_name()
        for line in self:
            cleaned = strip_rental_period(line.name)
            if cleaned != line.name:
                line.name = cleaned

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name"):
                vals["name"] = strip_rental_period(vals["name"])
        return super().create(vals_list)

    def write(self, vals):
        if vals.get("name"):
            vals = dict(vals, name=strip_rental_period(vals["name"]))
        return super().write(vals)
