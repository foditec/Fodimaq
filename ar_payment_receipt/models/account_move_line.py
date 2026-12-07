from odoo import api, fields, models


class AccountMoveLine(models.Model):
    _inherit = "account.move.line"

    receipt_withholding_rate = fields.Float(
        string="Alícuota %", compute="_compute_receipt_withholding", digits=(16, 4)
    )
    receipt_withholding_amount = fields.Monetary(
        string="Importe retenido",
        compute="_compute_receipt_withholding",
        currency_field="company_currency_id",
    )

    @api.depends("balance", "tax_base_amount")
    def _compute_receipt_withholding(self):
        for line in self:
            base = abs(line.tax_base_amount)
            line.receipt_withholding_amount = abs(line.balance)
            line.receipt_withholding_rate = (abs(line.balance) / base * 100.0) if base else 0.0
