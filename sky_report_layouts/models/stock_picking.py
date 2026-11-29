from odoo import _, models
from odoo.exceptions import UserError


class StockPicking(models.Model):
    _inherit = "stock.picking"

    def _sky_report_line_pages(self, page_size=10):
        self.ensure_one()
        lines = self.move_line_ids
        return [lines[i:i + page_size] for i in range(0, len(lines), page_size)] or [lines]

    def _sky_check_receipt_report(self):
        if any(p.picking_type_code != "incoming" for p in self):
            raise UserError(_("El remito de recepción solo se imprime para recepciones."))
        return True
