from odoo import _, fields, models


class AccountMove(models.Model):
    _inherit = "account.move"

    payment_receipt_count = fields.Integer(compute="_compute_payment_receipts")

    def _get_receipt_payments(self):
        self.ensure_one()
        payments = self.env["account.payment"]
        if self.is_invoice(include_receipts=True) and self.state == "posted":
            payments |= self._get_reconciled_payments()
        if "matched_payment_ids" in self._fields:
            payments |= self.matched_payment_ids
        return payments

    def _get_payment_receipts(self):
        self.ensure_one()
        return self._get_receipt_payments().payment_receipt_ids.filtered(
            lambda r: r.state != "cancel"
        )

    def _compute_payment_receipts(self):
        for move in self:
            move.payment_receipt_count = len(move._get_payment_receipts()) if move.id else 0

    def action_view_payment_receipts(self):
        self.ensure_one()
        receipts = self._get_payment_receipts()
        if len(receipts) == 1:
            return receipts._get_form_action()
        return {
            "type": "ir.actions.act_window",
            "name": _("Recibos"),
            "res_model": "account.payment.receipt",
            "view_mode": "list,form",
            "domain": [("id", "in", receipts.ids)],
        }
