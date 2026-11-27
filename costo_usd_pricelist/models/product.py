from odoo import fields, models


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    usd_currency_id = fields.Many2one(
        'res.currency',
        compute='_compute_usd_currency_id',
    )
    costo_usd = fields.Monetary(
        string='Costo dólar',
        currency_field='usd_currency_id',
        help='Costo del producto expresado en dólares (USD). '
             'Puede usarse como base en las reglas de listas de precios.',
    )

    proveedor_id = fields.Many2one(
        'res.partner',
        string='Proveedor',
        domain="[('category_id.name', 'ilike', 'proveedor')]",
        help='Proveedor del producto. Solo muestra contactos con la etiqueta "Proveedores".',
    )

    def _compute_usd_currency_id(self):
        usd = self.env.ref('base.USD')
        for rec in self:
            rec.usd_currency_id = usd


class ProductPricelistItem(models.Model):
    _inherit = 'product.pricelist.item'

    base = fields.Selection(
        selection_add=[('costo_usd', 'Costo dólar')],
        ondelete={'costo_usd': 'set default'},
    )

    def _compute_base_price(self, product, quantity, uom, date, currency, **kwargs):
        if self.base != 'costo_usd':
            return super()._compute_base_price(
                product, quantity, uom, date, currency, **kwargs)

        usd = self.env.ref('base.USD')
        price = product.costo_usd or 0.0

        # El costo está expresado en la unidad de medida del producto
        if uom and uom != product.uom_id:
            price = product.uom_id._compute_price(price, uom)

        # Conversión de USD a la moneda de la lista de precios
        if currency != usd:
            price = usd._convert(
                price, currency, self.env.company,
                date or fields.Date.context_today(self), round=False)
        return price

    def _get_price_label_base_str(self):
        if self.base == 'costo_usd':
            return 'costo en dólares'
        return super()._get_price_label_base_str()
