from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestLocalizationTranslations(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        lang = cls.env["res.lang"].with_context(active_test=False).search([("code", "=", "es_AR")])
        if not lang.active:
            cls.env["res.lang"]._activate_lang("es_AR")
            cls.env["ir.module.module"].search([
                ("name", "in", ["account_financial_report", "l10n_ar_fiscal_ws_reports"]),
            ])._update_translations(filter_lang="es_AR", overwrite=True)

    def test_no_broken_translations(self):
        records = self.env["ir.model.data"].search([
            ("module", "=", "account_financial_report"), ("model", "=", "ir.model.fields"),
        ])
        fields = self.env["ir.model.fields"].with_context(lang="es_AR").browse(records.mapped("res_id"))
        self.assertTrue(fields)
        for field in fields:
            with self.subTest(field=field.name):
                self.assertNotIn("??", field.field_description)
                self.assertNotIn("??", field.help or "")
        wizard = self.env["general.ledger.report.wizard"].with_context(lang="es_AR").fields_get()
        self.assertEqual(wizard["centralize"]["string"], "Activar centralización")

    def test_vat_ledger_spanish_labels(self):
        ledger = self.env["account.vat.ledger"].with_context(lang="es_AR").fields_get()
        self.assertEqual(ledger["prorate_tax_credit"]["string"], "Prorratear crédito fiscal")
        self.assertEqual(ledger["invoice_ids"]["string"], "Comprobantes")
        self.assertEqual(dict(ledger["state"]["selection"])["draft"], "Borrador")
        self.assertEqual(dict(ledger["state"]["selection"])["presented"], "Presentado")
        lines = self.env["account.ar.vat.line"].with_context(lang="es_AR").fields_get()
        for name, label in {"date": "Fecha", "move_name": "Comprobante", "company_id": "Empresa",
                            "total": "Total", "vat_21": "IVA 21 %"}.items():
            self.assertEqual(lines[name]["string"], label)
        types = dict(lines["move_type"]["selection"])
        self.assertEqual(types["out_invoice"], "Factura de cliente")
        self.assertEqual(types["in_invoice"], "Factura de proveedor")
        action = self.env.ref("l10n_ar_fiscal_ws_reports.action_account_sale_vat_ledger").with_context(lang="es_AR")
        self.assertEqual(action.name, "Libro IVA Ventas")
        company = self.env["res.company"].with_context(lang="es_AR").fields_get(["agip_padron_type"])
        self.assertEqual(company["agip_padron_type"]["string"], "Tipo de padrón AGIP")
