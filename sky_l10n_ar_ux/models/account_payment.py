from odoo import api, models


class AccountPayment(models.Model):
    _inherit = "account.payment"

    @api.onchange("withholdings_amount")
    def _onchange_withholdings(self):
        result = super()._onchange_withholdings()
        for payment in self.filtered(
            lambda p: p.partner_type == "customer"
            and p.state == "draft"
            and not p.is_main_payment
            and p.payment_method_code not in (
                "in_third_party_checks",
                "out_third_party_checks",
                "return_third_party_checks",
                "new_third_party_checks",
            )
        ):
            payment.amount = max(
                0, payment.amount + payment._l10n_ar_destination_to_amount_currency(payment.payment_difference)
            )
            if payment.currency_id and not payment.currency_id.is_zero(payment.amount - payment.amount_exact):
                payment.amount_exact = payment.amount
        return result
