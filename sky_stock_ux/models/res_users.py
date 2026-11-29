from odoo import Command, api, models


class ResUsers(models.Model):
    _inherit = "res.users"

    @api.model
    def _sky_grant_picking_cancel(self):
        """Grant on install/update, including implied stock access; never revoke."""
        stock = self.env.ref("stock.group_stock_user")
        internal = self.env.ref("base.group_user")
        cancel = self.env.ref("stock_ux.allow_picking_cancellation")
        users = self.sudo().with_context(active_test=False).search([
            ("all_group_ids", "in", stock.ids),
            ("all_group_ids", "in", internal.ids),
            ("all_group_ids", "not in", cancel.ids),
        ])
        users.write({"group_ids": [Command.link(cancel.id)]})
