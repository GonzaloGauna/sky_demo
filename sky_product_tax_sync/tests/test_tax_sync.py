from odoo import Command
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestTaxSync(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        ar = cls.env.ref("base.ar")
        cls.reference, cls.target = cls.env["res.company"].create([
            {"name": name, "country_id": ar.id, "account_fiscal_country_id": ar.id}
            for name in ("Referencia AR prueba", "Destino AR prueba")
        ])
        cls.other = cls.env["res.company"].create({
            "name": "Destino no argentino prueba", "country_id": cls.env.ref("base.us").id,
            "account_fiscal_country_id": cls.env.ref("base.us").id,
        })
        cls.env = cls.env(context=dict(cls.env.context, allowed_company_ids=[cls.reference.id, cls.target.id, cls.other.id]))
        cls.config = cls.env["ir.config_parameter"].sudo()
        cls.config.set_param("sky_product_tax_sync.reference_company_id", cls.reference.id)
        cls.config.set_param("sky_product_tax_sync.enabled", False)
        cls.groups = cls.env["account.tax.group"].create([
            {"name": "IVA prueba", "company_id": company.id, "l10n_ar_vat_afip_code": "5"}
            for company in (cls.reference, cls.target)
        ])
        cls.taxes = cls.env["account.tax"].create([
            {"name": f"IVA prueba {use}", "company_id": company.id, "type_tax_use": use,
             "amount_type": "percent", "amount": 21, "tax_group_id": group.id}
            for company, group in zip((cls.reference, cls.target), cls.groups, strict=True)
            for use in ("sale", "purchase")
        ])
        cls.sale, cls.purchase, cls.target_sale, cls.target_purchase = cls.taxes

    def product(self, **values):
        return self.env["product.template"].create({
            "name": "Producto compartido prueba", "taxes_id": [Command.set(self.sale.ids)],
            "supplier_taxes_id": [Command.set(self.purchase.ids)], **values,
        })

    def enable(self):
        self.config.set_param("sky_product_tax_sync.enabled", True)

    def test_create_write_and_recursion(self):
        self.enable()
        product = self.product()
        self.assertIn(self.target_sale, product.taxes_id)
        self.assertIn(self.target_purchase, product.supplier_taxes_id)
        product.write({"taxes_id": [Command.set(self.sale.ids)]})
        self.assertIn(self.target_sale, product.taxes_id)
        product.write({"taxes_id": [Command.clear()]})
        self.assertFalse(product.taxes_id)
        self.assertIn(self.target_purchase, product.supplier_taxes_id)

    def test_disabled_private_and_skip(self):
        product = self.product()
        self.assertNotIn(self.target_sale, product.taxes_id)
        self.enable()
        private = self.product(company_id=self.reference.id)
        self.assertNotIn(self.target_sale, private.taxes_id)
        product.with_context(sky_skip_tax_sync=True).write({"taxes_id": [Command.set(self.sale.ids)]})
        self.assertNotIn(self.target_sale, product.taxes_id)

    def test_missing_preserves_destination_and_warns(self):
        product = self.product(taxes_id=[Command.set((self.sale | self.target_sale).ids)])
        self.target_sale.amount = 10
        self.enable()
        stats = product._sky_sync_taxes()
        self.assertIn(self.target_sale, product.taxes_id)
        self.assertGreaterEqual(stats["warnings"], 1)
        self.assertTrue(product.message_ids.filtered(lambda msg: "no hay equivalente" in (msg.body or "")))

    def test_mass_action_and_idempotence(self):
        products = self.product() | self.product() | self.product()
        self.enable()
        stats = products._sky_sync_taxes()
        self.assertEqual(stats["products"], 3)
        self.assertGreaterEqual(stats["taxes"], 6)
        self.assertEqual(products._sky_sync_taxes()["taxes"], 0)
        self.assertEqual(products.action_sky_sync_taxes()["tag"], "display_notification")
        for product in products:
            self.assertIn(self.target_sale, product.taxes_id)
            self.assertIn(self.target_purchase, product.supplier_taxes_id)

    def test_matching_and_excluded_companies(self):
        duplicate = self.target_sale.copy({"name": "Otro IVA", "sequence": 0})
        product = self.product()
        self.enable()
        product._sky_sync_taxes()
        self.assertNotIn(duplicate, product.taxes_id)
        self.target_sale.price_include_override = "tax_included"
        product._sky_sync_taxes()
        self.assertIn(duplicate, product.taxes_id)
        self.assertNotIn(self.target_sale, product.taxes_id)
        duplicate.tax_group_id = self.env["account.tax.group"].create({
            "name": "Otro grupo", "company_id": self.target.id, "l10n_ar_vat_afip_code": "4",
        })
        self.assertGreaterEqual(product._sky_sync_taxes()["warnings"], 1)
        self.target.active = False
        self.assertEqual(product.with_context(active_test=False)._sky_sync_taxes()["taxes"], 0)

    def test_settings_button(self):
        product = self.product()
        settings = self.env["res.config.settings"].create({
            "sky_tax_sync_enabled": True, "sky_tax_sync_reference_company_id": self.reference.id,
        })
        result = settings.action_sky_sync_all_taxes()
        self.assertEqual(result["tag"], "display_notification")
        self.assertIn(self.target_sale, product.taxes_id)

    def test_tolerance_sequence_and_other_company_preserved(self):
        other_group = self.env["account.tax.group"].create({
            "name": "Otro país", "company_id": self.other.id,
        })
        other_tax = self.env["account.tax"].create({
            "name": "Impuesto otro país", "company_id": self.other.id,
            "amount": 21, "tax_group_id": other_group.id,
        })
        product = self.product(taxes_id=[Command.set((self.sale | other_tax).ids)])
        preferred = self.target_sale.copy({"name": "IVA destino preferido", "sequence": 1, "amount": 21.00001})
        self.target_sale.write({"name": "IVA destino anterior", "sequence": 20})
        self.enable()
        product._sky_sync_taxes()
        self.assertIn(preferred, product.taxes_id)
        self.assertNotIn(self.target_sale, product.taxes_id)
        self.assertIn(other_tax, product.taxes_id)
        self.assertEqual(product.taxes_id.filtered(lambda tax: tax.company_id == self.other), other_tax)
        product.product_variant_id.write({"supplier_taxes_id": [Command.set(self.purchase.ids)]})
        self.assertIn(self.target_purchase, product.supplier_taxes_id)

    def test_restricted_editor_and_read_only_user(self):
        from odoo.exceptions import AccessError
        from odoo.tests.common import new_test_user

        product = self.product()
        editor = new_test_user(self.env, login="sky_tax_editor", groups="base.group_user,account.group_account_manager,product.group_product_manager",
                               company_id=self.reference.id, company_ids=[Command.set(self.reference.ids)])
        self.enable()
        product.with_user(editor).with_context(allowed_company_ids=self.reference.ids).write({
            "taxes_id": [Command.set(self.sale.ids)],
        })
        self.assertIn(self.target_sale, product.taxes_id)
        reader = new_test_user(self.env, login="sky_tax_reader", groups="base.group_portal",
                               company_id=self.reference.id, company_ids=[Command.set(self.reference.ids)])
        with self.assertRaises(AccessError):
            product.with_user(reader).action_sky_sync_taxes()
