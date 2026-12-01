from odoo import api, models

from ..tools import strip_invoice_periods


class AccountMoveLine(models.Model):
    _inherit = "account.move.line"

    # Solo líneas de factura que vienen de una orden de venta/alquiler/suscripción

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("sale_line_ids") and vals.get("name"):
                vals["name"] = strip_invoice_periods(vals["name"])
        return super().create(vals_list)

    def write(self, vals):
        if vals.get("name") and any(line.sale_line_ids for line in self):
            vals = dict(vals, name=strip_invoice_periods(vals["name"]))
        return super().write(vals)
