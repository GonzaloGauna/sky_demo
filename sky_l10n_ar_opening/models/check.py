from odoo import Command, _, api, fields, models
from odoo.exceptions import UserError, ValidationError


class Check(models.Model):
    _inherit = "l10n_latam.check"

    sky_debit_journal_id = fields.Many2one(
        "account.journal", string="Debitar a banco", check_company=True,
        domain="[('type', '=', 'bank'), ('company_id', '=', company_id)]",
    )

    @api.constrains("sky_debit_journal_id", "company_id")
    def _sky_check_debit_bank(self):
        for check in self:
            journal = check.sky_debit_journal_id
            if journal and (journal.type != "bank" or journal.company_id != check.company_id):
                raise ValidationError(_("El banco de débito debe pertenecer a la empresa del cheque."))


class DebitWizard(models.TransientModel):
    _inherit = "account.check.action.wizard"

    sky_debit_journal_id = fields.Many2one("account.journal", string="Debitar a banco", domain="[('type', '=', 'bank')]")

    @api.model
    def default_get(self, names):
        values = super().default_get(names)
        checks = self.env["l10n_latam.check"].browse(self.env.context.get("active_ids", []))
        banks = checks.mapped("sky_debit_journal_id")
        if "sky_debit_journal_id" in names and len(banks) == 1 and all(check.sky_debit_journal_id for check in checks):
            values["sky_debit_journal_id"] = banks.id
        return values

    def action_confirm(self):
        self.ensure_one()
        if not self.sky_debit_journal_id:
            return super().action_confirm()
        checks = self.env["l10n_latam.check"].browse(self.env.context.get("active_ids", []))
        journal = self.sky_debit_journal_id
        if not checks or journal.type != "bank" or not journal.default_account_id:
            raise UserError(_("Seleccione un banco con cuenta bancaria configurada."))
        for check in checks:
            if (check.company_id != journal.company_id or check.payment_method_code != "own_checks"
                    or check.issue_state != "handed" or not check.check_add_debit_button
                    or self.date < check.payment_id.date):
                raise UserError(_("El cheque no está pendiente, la fecha es anterior a la emisión o el banco pertenece a otra empresa."))
            if journal.default_account_id == check.outstanding_line_id.account_id:
                raise UserError(_("La cuenta bancaria debe ser distinta de la cuenta pendiente del cheque."))
            if journal.currency_id and journal.currency_id != check.currency_id:
                raise UserError(_("La moneda del banco no coincide con la del cheque."))
        for check in checks:
            line = check.outstanding_line_id
            amount = abs(line.amount_residual)
            foreign = abs(line.amount_residual_currency)
            label = _("Débito cheque nro %s", check.name)
            move = self.env["account.move"].create({
                "journal_id": journal.id, "date": self.date, "ref": label,
                "line_ids": [Command.create({
                    "name": label, "partner_id": check.partner_id.id,
                    "account_id": line.account_id.id, "debit": amount,
                    "currency_id": line.currency_id.id, "amount_currency": foreign,
                }), Command.create({
                    "name": label, "partner_id": check.partner_id.id,
                    "account_id": journal.default_account_id.id, "credit": amount,
                    "currency_id": line.currency_id.id, "amount_currency": -foreign,
                })],
            })
            move.action_post()
            (line | move.line_ids.filtered(lambda item, line=line: item.account_id == line.account_id)).reconcile()
            check.message_post(body=_("Cheque debitado. %s", move._get_html_link()))
        return {"type": "ir.actions.act_window_close"}
