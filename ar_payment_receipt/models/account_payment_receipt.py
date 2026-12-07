from collections import OrderedDict

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

INVALID_PAYMENT_STATES = ("draft", "cancel", "canceled", "rejected")


class AccountPaymentReceipt(models.Model):
    _name = "account.payment.receipt"
    _description = "Recibo de cobro / Orden de pago"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "date desc, id desc"
    _check_company_auto = True

    name = fields.Char(
        string="Número", default="/", copy=False, readonly=True, tracking=True
    )
    state = fields.Selection(
        [("draft", "Borrador"), ("posted", "Confirmado"), ("cancel", "Cancelado")],
        default="draft",
        required=True,
        copy=False,
        tracking=True,
    )
    payment_type = fields.Selection(
        [("inbound", "Recibo (cobro a cliente)"), ("outbound", "Orden de pago (pago a proveedor)")],
        string="Tipo",
        default="inbound",
        required=True,
    )
    date = fields.Date(
        string="Fecha", default=fields.Date.context_today, required=True, tracking=True
    )
    company_id = fields.Many2one(
        "res.company", required=True, default=lambda self: self.env.company
    )
    partner_id = fields.Many2one(
        "res.partner", string="Cliente / Proveedor", required=True, tracking=True,
        check_company=True,
    )
    currency_id = fields.Many2one(
        "res.currency", string="Moneda", required=True,
        default=lambda self: self.env.company.currency_id,
    )
    payment_ids = fields.Many2many(
        "account.payment",
        "account_payment_receipt_rel",
        "receipt_id",
        "payment_id",
        string="Pagos",
        copy=False,
        check_company=True,
        domain="[('company_id', '=', company_id),"
        " ('payment_type', '=', payment_type),"
        " ('partner_id', 'child_of', partner_id),"
        " ('currency_id', '=', currency_id),"
        " ('state', 'not in', ('draft', 'canceled', 'rejected')),"
        " ('payment_receipt_id', '=', False)]",
    )
    payment_count = fields.Integer(compute="_compute_amounts", store=True)
    amount_net = fields.Monetary(
        string="Total medios de pago", compute="_compute_amounts", store=True
    )
    amount_withholding = fields.Monetary(
        string="Total retenciones", compute="_compute_amounts", store=True
    )
    amount_other = fields.Monetary(
        string="Otros ajustes", compute="_compute_amounts", store=True
    )
    amount_total = fields.Monetary(
        string="Total cancelado", compute="_compute_amounts", store=True
    )
    narration = fields.Text(string="Observaciones")
    withholding_line_ids = fields.Many2many(
        "account.move.line",
        string="Detalle de retenciones",
        compute="_compute_withholding_line_ids",
    )

    @api.depends("payment_ids", "payment_ids.move_id.line_ids")
    def _compute_withholding_line_ids(self):
        for rec in self:
            lines = self.env["account.move.line"]
            for pay in rec.payment_ids:
                lines |= pay._receipt_withholding_lines()
            rec.withholding_line_ids = lines

    # ------------------------------------------------------------------
    # Cálculos
    # ------------------------------------------------------------------
    @api.depends(
        "payment_ids", "payment_ids.amount", "payment_ids.state",
        "payment_ids.move_id.line_ids.amount_currency",
    )
    def _compute_amounts(self):
        for rec in self:
            net = wh = other = 0.0
            for pay in rec.payment_ids:
                data = pay._receipt_breakdown()
                net += data["net"]
                wh += sum(w["amount"] for w in data["withholdings"])
                other += sum(o["amount"] for o in data["others"])
            rec.payment_count = len(rec.payment_ids)
            rec.amount_net = net
            rec.amount_withholding = wh
            rec.amount_other = other
            rec.amount_total = net + wh + other

    # ------------------------------------------------------------------
    # Validaciones
    # ------------------------------------------------------------------
    @api.constrains("payment_ids", "partner_id", "currency_id", "company_id", "payment_type", "state")
    def _check_payments(self):
        for rec in self:
            commercial = rec.partner_id.commercial_partner_id
            for pay in rec.payment_ids:
                if pay.partner_id.commercial_partner_id != commercial:
                    raise ValidationError(_(
                        "El pago %(pay)s es de %(p1)s y el recibo es de %(p2)s.",
                        pay=pay.display_name, p1=pay.partner_id.display_name,
                        p2=rec.partner_id.display_name))
                if pay.company_id != rec.company_id:
                    raise ValidationError(_("El pago %s es de otra compañía.", pay.display_name))
                if pay.currency_id != rec.currency_id:
                    raise ValidationError(_(
                        "El pago %s está en otra moneda. Un recibo debe tener una sola moneda.",
                        pay.display_name))
                if pay.payment_type != rec.payment_type:
                    raise ValidationError(_(
                        "No se pueden mezclar cobros y pagos en el mismo comprobante (%s).",
                        pay.display_name))
                if rec.state != "cancel":
                    others = pay.payment_receipt_ids.filtered(
                        lambda r: r != rec and r.state != "cancel")
                    if others:
                        raise ValidationError(_(
                            "El pago %(pay)s ya está en el recibo %(rec)s.",
                            pay=pay.display_name, rec=others[0].display_name))

    # ------------------------------------------------------------------
    # Creación desde pagos
    # ------------------------------------------------------------------
    @api.model
    def _create_from_payments(self, payments):
        invalid = payments.filtered(lambda p: p.state in INVALID_PAYMENT_STATES)
        if invalid:
            raise UserError(_(
                "Solo se pueden agrupar pagos confirmados. Revisá: %s",
                ", ".join(invalid.mapped("display_name"))))
        partners = payments.partner_id.commercial_partner_id
        if len(partners) != 1:
            raise UserError(_("Todos los pagos tienen que ser del mismo cliente/proveedor."))
        if len(payments.company_id) != 1 or len(payments.currency_id) != 1:
            raise UserError(_("Todos los pagos tienen que ser de la misma compañía y moneda."))
        if len(set(payments.mapped("payment_type"))) != 1:
            raise UserError(_("No se pueden mezclar cobros y pagos en el mismo comprobante."))
        return self.create({
            "partner_id": partners.id,
            "company_id": payments.company_id.id,
            "currency_id": payments.currency_id.id,
            "payment_type": payments[0].payment_type,
            "date": max(payments.mapped("date")),
            "payment_ids": [fields.Command.set(payments.ids)],
        })

    def _get_form_action(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "res_model": self._name,
            "res_id": self.id,
            "view_mode": "form",
            "target": "current",
        }

    # ------------------------------------------------------------------
    # Estados
    # ------------------------------------------------------------------
    def _get_sequence_code(self):
        self.ensure_one()
        return "account.payment.receipt.%s" % self.payment_type

    def action_post(self):
        for rec in self:
            if rec.state != "draft":
                continue
            if not rec.payment_ids:
                raise UserError(_("Agregá al menos un pago antes de confirmar."))
            invalid = rec.payment_ids.filtered(lambda p: p.state in INVALID_PAYMENT_STATES)
            if invalid:
                raise UserError(_(
                    "Hay pagos sin confirmar o cancelados: %s",
                    ", ".join(invalid.mapped("display_name"))))
            vals = {"state": "posted"}
            if not rec.name or rec.name == "/":
                vals["name"] = self.env["ir.sequence"].with_company(rec.company_id).next_by_code(
                    rec._get_sequence_code(), sequence_date=rec.date) or "/"
            rec.write(vals)

    def action_cancel(self):
        self.write({"state": "cancel"})

    def action_draft(self):
        for rec in self.filtered(lambda r: r.state == "cancel"):
            rec.state = "draft"
            rec._check_payments()

    @api.ondelete(at_uninstall=False)
    def _unlink_only_draft(self):
        if any(rec.state == "posted" for rec in self):
            raise UserError(_("No se puede borrar un recibo confirmado. Cancelalo primero."))
        if any(rec.name and rec.name != "/" for rec in self):
            raise UserError(_("No se puede borrar un recibo que ya tiene número. Dejalo cancelado."))

    def action_view_payments(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Pagos"),
            "res_model": "account.payment",
            "view_mode": "list,form",
            "domain": [("id", "in", self.payment_ids.ids)],
        }

    # ------------------------------------------------------------------
    # Datos para el reporte
    # ------------------------------------------------------------------
    def _get_report_title(self):
        self.ensure_one()
        return _("RECIBO") if self.payment_type == "inbound" else _("ORDEN DE PAGO")

    def _get_report_partner_data(self):
        self.ensure_one()
        partner = self.partner_id
        data = {
            "name": partner.name,
            "vat": partner.vat or "",
            "id_type": "",
            "responsibility": "",
            "address": ", ".join(filter(None, [
                partner.street, partner.street2, partner.city,
                partner.state_id.name, partner.zip,
            ])),
        }
        if "l10n_latam_identification_type_id" in partner._fields:
            data["id_type"] = partner.l10n_latam_identification_type_id.name or ""
        if "l10n_ar_afip_responsibility_type_id" in partner._fields:
            data["responsibility"] = partner.l10n_ar_afip_responsibility_type_id.name or ""
        return data

    def _get_report_payment_lines(self):
        self.ensure_one()
        res = []
        for pay in self.payment_ids.sorted(lambda p: (p.date, p.id)):
            data = pay._receipt_breakdown()
            method = pay.payment_method_line_id.name or ""
            label = pay.journal_id.name
            if (method and pay.payment_method_code != "manual"
                    and method.lower() not in label.lower()):
                label = "%s - %s" % (label, method)
            res.append({
                "payment": pay,
                "label": label,
                "reference": pay.name,
                "memo": pay._receipt_memo(),
                "date": pay.date,
                "checks": pay._receipt_check_details(),
                "amount": data["net"],
            })
        return res

    def _get_report_withholding_lines(self):
        self.ensure_one()
        res = []
        for pay in self.payment_ids:
            res.extend(pay._receipt_breakdown()["withholdings"])
        return res

    def _get_report_other_lines(self):
        self.ensure_one()
        res = []
        for pay in self.payment_ids:
            res.extend(pay._receipt_breakdown()["others"])
        return res

    def _get_report_invoice_lines(self):
        """Comprobantes cancelados por los pagos del recibo y monto imputado.

        Los importes imputados se informan en moneda de la compañía.
        """
        self.ensure_one()
        applied = OrderedDict()
        for pay in self.payment_ids:
            _liq, counterpart, _wo = pay._receipt_split_lines()
            for line in counterpart:
                partials = [(p, p.debit_move_id) for p in line.matched_debit_ids]
                partials += [(p, p.credit_move_id) for p in line.matched_credit_ids]
                for partial, other in partials:
                    move = other.move_id
                    if not move.is_invoice(include_receipts=True):
                        continue
                    applied.setdefault(move, 0.0)
                    applied[move] += partial.amount
            if not counterpart:
                # Pagos sin asiento (sin cuenta de pagos pendientes): solo listamos
                moves = self.env["account.move"]
                for fname in ("invoice_ids", "reconciled_invoice_ids", "reconciled_bill_ids"):
                    if fname in pay._fields:
                        moves |= pay[fname]
                for move in moves:
                    applied.setdefault(move, None)
        res = []
        for move, amount in applied.items():
            sign = -1 if move.move_type in ("out_refund", "in_refund") else 1
            res.append({
                "move": move,
                "name": move.name,
                "date": move.invoice_date or move.date,
                "amount_total": move.amount_total_signed * (1 if move.move_type.startswith("out") else -1),
                "residual": abs(move.amount_residual_signed),
                "applied": amount * sign if amount is not None else None,
            })
        return sorted(res, key=lambda r: (r["date"] or fields.Date.today(), r["name"]))

    def _get_amount_in_words(self):
        self.ensure_one()
        lang = self.partner_id.lang or self.env.lang
        try:
            return self.currency_id.with_context(lang=lang).amount_to_text(self.amount_total)
        except Exception:  # noqa: BLE001 - num2words no disponible
            return ""
