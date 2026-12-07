from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools import float_is_zero

RECEIVABLE_PAYABLE = ("asset_receivable", "liability_payable")


class AccountPayment(models.Model):
    _inherit = "account.payment"

    payment_receipt_ids = fields.Many2many(
        "account.payment.receipt",
        "account_payment_receipt_rel",
        "payment_id",
        "receipt_id",
        string="Recibos",
        copy=False,
        readonly=True,
    )
    payment_receipt_id = fields.Many2one(
        "account.payment.receipt",
        string="Recibo",
        compute="_compute_payment_receipt_id",
        search="_search_payment_receipt_id",
    )

    def _search_payment_receipt_id(self, operator, value):
        """Permite filtrar por recibo activo (no cancelado), p. ej. 'sin recibo'."""
        if operator in ("=", "!="):
            values = [value]
            negate = operator == "!="
        elif operator in ("in", "not in"):
            values = list(value)
            negate = operator == "not in"
        else:
            return NotImplemented
        active = self.env["account.payment.receipt"].search([("state", "!=", "cancel")])
        domains = []
        if any(not v for v in values):
            domains.append([("id", "not in", active.payment_ids.ids)])
        receipt_ids = [v for v in values if v]
        if receipt_ids:
            domains.append([("id", "in", active.filtered(lambda r: r.id in receipt_ids).payment_ids.ids)])
        if not domains:
            domains = [[("id", "in", [])]]
        domain = domains[0] if len(domains) == 1 else ["|"] + domains[0] + domains[1]
        return ["!"] + domain if negate else domain

    receipt_invoice_ref = fields.Char(
        string="Factura",
        compute="_compute_receipt_invoice_ref",
        store=True,
        index="trigram",
    )

    @api.depends(
        "invoice_ids.name",
        "move_id.line_ids.matched_debit_ids",
        "move_id.line_ids.matched_credit_ids",
    )
    def _compute_receipt_invoice_ref(self):
        for pay in self:
            moves = pay.invoice_ids | pay.reconciled_invoice_ids | pay.reconciled_bill_ids
            pay.receipt_invoice_ref = ", ".join(
                sorted(n for n in moves.mapped("name") if n and n != "/")
            )

    @api.depends("payment_receipt_ids.state")
    def _compute_payment_receipt_id(self):
        for pay in self:
            pay.payment_receipt_id = pay.payment_receipt_ids.filtered(
                lambda r: r.state != "cancel"
            )[:1]

    # ------------------------------------------------------------------
    # Acciones
    # ------------------------------------------------------------------
    def action_create_payment_receipt(self):
        if not self:
            raise UserError(_("Seleccioná al menos un pago."))
        receipt = self.env["account.payment.receipt"]._create_from_payments(self)
        return receipt._get_form_action()

    def action_open_payment_receipt(self):
        self.ensure_one()
        return self.payment_receipt_id._get_form_action()

    # ------------------------------------------------------------------
    # Desglose del pago para el recibo
    # ------------------------------------------------------------------
    def _receipt_split_lines(self):
        """Devuelve (liquidez, contrapartida, otras) del asiento del pago."""
        self.ensure_one()
        lines = self.move_id.line_ids
        if not lines:
            empty = self.env["account.move.line"]
            return empty, empty, empty
        try:
            liquidity, counterpart, writeoff = self._seek_for_lines()
            if liquidity or counterpart:
                return liquidity, counterpart, writeoff
        except Exception:  # noqa: BLE001 - fallback si cambia la API interna
            pass
        counterpart = lines.filtered(
            lambda l: l.account_id.account_type in RECEIVABLE_PAYABLE
        )
        liquidity_accounts = (
            self.outstanding_account_id | self.journal_id.default_account_id
        )
        liquidity = (lines - counterpart).filtered(
            lambda l: l.account_id in liquidity_accounts
        )
        return liquidity, counterpart, lines - counterpart - liquidity

    def _receipt_withholding_lines(self):
        """Líneas de retención (con impuesto) del asiento del pago."""
        self.ensure_one()
        if not self.move_id:
            return self.env["account.move.line"]
        _liq, _cp, writeoff = self._receipt_split_lines()
        return writeoff.filtered(lambda l: l.tax_line_id)

    def _receipt_breakdown(self):
        """Importes del pago en la moneda del pago.

        - net: lo que efectivamente ingresa por el medio de pago
        - total: deuda cancelada (cuenta a cobrar / pagar)
        - withholdings: retenciones (líneas con impuesto)
        - others: otros ajustes (diferencias, descuentos, etc.)
        """
        self.ensure_one()
        res = {"net": self.amount, "total": self.amount, "withholdings": [], "others": []}
        if not self.move_id:
            return res
        liquidity, counterpart, writeoff = self._receipt_split_lines()
        if liquidity:
            res["net"] = abs(sum(liquidity.mapped("amount_currency")))
        if counterpart:
            res["total"] = abs(sum(counterpart.mapped("amount_currency")))
        # Para un cobro, una línea al debe aumenta lo cancelado; para un pago, al haber.
        sign = 1 if self.payment_type == "inbound" else -1
        base_account = (
            self.company_id.l10n_ar_tax_base_account_id
            if "l10n_ar_tax_base_account_id" in self.company_id._fields
            else self.env["account.account"]
        )
        for line in writeoff:
            if base_account and line.account_id == base_account:
                continue  # líneas técnicas de base imponible (suman cero)
            amount = abs(line.amount_currency)
            if float_is_zero(amount, precision_rounding=self.currency_id.rounding):
                continue
            if line.tax_line_id:
                base = abs(line.tax_base_amount)
                res["withholdings"].append({
                    "tax": line.tax_line_id.name,
                    "tax_description": line.tax_line_id.description or "",
                    "number": line.name if line.name != line.tax_line_id.name else "",
                    "base": base,
                    "rate": (abs(line.balance) / base * 100.0) if base else 0.0,
                    "amount": amount,
                    "date": line.date,
                    "payment": self,
                    "payment_name": self.name,
                })
            else:
                res["others"].append({
                    "name": line.name or line.account_id.display_name,
                    "amount": sign * line.amount_currency,
                    "payment": self,
                })
        return res

    def _receipt_check_details(self):
        """Detalle de cheques / e-cheqs si está instalado l10n_latam_check."""
        self.ensure_one()
        if "l10n_latam.check" not in self.env:
            return []
        checks = self.env["l10n_latam.check"]
        for fname in ("l10n_latam_new_check_ids", "l10n_latam_move_check_ids"):
            if fname in self._fields:
                checks |= self[fname]
        details = []
        for check in checks:
            data = {"number": check.name or "", "bank": "", "date": False, "amount": 0.0}
            if "bank_id" in check._fields:
                data["bank"] = check.bank_id.name or ""
            if "payment_date" in check._fields:
                data["date"] = check.payment_date
            if "amount" in check._fields:
                data["amount"] = check.amount
            details.append(data)
        return details

    def _receipt_memo(self):
        self.ensure_one()
        for fname in ("memo", "ref"):
            if fname in self._fields and self[fname]:
                return self[fname]
        return ""
