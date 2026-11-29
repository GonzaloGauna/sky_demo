from odoo import models


class AccountMove(models.Model):
    _inherit = "account.move"

    def _get_name_invoice_report(self):
        report = super()._get_name_invoice_report()
        if report == "account.report_invoice_document":
            return "sky_report_layouts.invoice_document_generic"
        return report
