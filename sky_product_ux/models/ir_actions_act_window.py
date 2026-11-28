from odoo import api, models


class IrActionsActWindow(models.Model):
    _inherit = "ir.actions.act_window"

    @api.model
    def _sky_apply_catalog_views(self):
        """Restore the requested default on every install/update, preserving upstream views."""
        order = {"list": 10, "kanban": 20, "form": 30, "activity": 40}
        for xmlid in ("sale.product_template_action", "purchase.product_normal_action_puchased"):
            action = self.env.ref(xmlid)
            for view in action.view_ids:
                view.sequence = order.get(view.view_mode, 50)
            action.view_mode = "list,kanban,form,activity"
            action.invalidate_recordset(["view_ids", "views"])
