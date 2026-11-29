from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestCatalogViews(TransactionCase):
    def test_catalog_views(self):
        installed = self.env["ir.module.module"].search([
            ("name", "in", ["sale_ux", "purchase_ux"]), ("state", "=", "installed"),
        ])
        self.assertEqual(set(installed.mapped("name")), {"sale_ux", "purchase_ux"})
        for xmlid in ("sale.product_template_action", "purchase.product_normal_action_puchased"):
            action = self.env.ref(xmlid)
            with self.subTest(action=xmlid):
                self.assertEqual(action.views[0][1], "list")
                original = {view.view_mode: view.view_id.id for view in action.view_ids}
                for view in action.view_ids:
                    view.sequence = 0 if view.view_mode == "kanban" else 10
                self.env["ir.actions.act_window"]._sky_apply_catalog_views()
                self.env["ir.actions.act_window"]._sky_apply_catalog_views()
                # Read through a fresh recordset: view sequence is not a dependency of views.
                action.invalidate_recordset(["view_ids", "views"])
                self.assertEqual([mode for _view, mode in action.views], ["list", "kanban", "form", "activity"])
                self.assertEqual({view.view_mode: view.view_id.id for view in action.view_ids}, original)
