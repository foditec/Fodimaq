from odoo import models


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    def _get_rental_order_line_description(self):
        # Odoo agrega aquí el texto "del <inicio> al <fin>" a la descripción.
        # Devolvemos vacío para que la línea quede solo con el nombre del producto.
        return ""
