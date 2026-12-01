from odoo import api, models

from ..tools import strip_rental_period


class AccountMoveLine(models.Model):
    _inherit = "account.move.line"

    @api.model_create_multi
    def create(self, vals_list):
        # Solo líneas de factura que vienen de una orden de venta/alquiler/suscripción
        for vals in vals_list:
            if vals.get("sale_line_ids") and vals.get("name"):
                vals["name"] = strip_rental_period(vals["name"])
        return super().create(vals_list)
