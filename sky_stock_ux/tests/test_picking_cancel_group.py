from odoo import Command
from odoo.tests import TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestPickingCancelGroup(TransactionCase):
    def test_inventory_users_receive_cancel_permission(self):
        users = self.env["res.users"]
        cancel = self.env.ref("stock_ux.allow_picking_cancellation")
        worker = new_test_user(self.env, login="sky_stock_worker", groups="stock.group_stock_user")
        manager = new_test_user(self.env, login="sky_stock_manager", groups="stock.group_stock_manager")
        inactive = new_test_user(self.env, login="sky_stock_inactive", groups="stock.group_stock_user")
        inactive.active = False
        other = new_test_user(self.env, login="sky_stock_other", groups="base.group_user")
        portal = new_test_user(self.env, login="sky_stock_portal", groups="base.group_portal")
        preserved = new_test_user(self.env, login="sky_stock_preserved", groups="base.group_user")
        preserved.write({"group_ids": [Command.link(cancel.id)]})
        users._sky_grant_picking_cancel()
        users._sky_grant_picking_cancel()
        for user in worker | manager | inactive | preserved:
            self.assertTrue(user.has_group("stock_ux.allow_picking_cancellation"))
        for user in other | portal:
            self.assertFalse(user.has_group("stock_ux.allow_picking_cancellation"))
        # An update repairs a removed permission without revoking existing grants.
        worker.write({"group_ids": [Command.unlink(cancel.id)]})
        users._sky_grant_picking_cancel()
        self.assertTrue(worker.has_group("stock_ux.allow_picking_cancellation"))
        self.assertTrue(preserved.has_group("stock_ux.allow_picking_cancellation"))
