from lxml import etree

from odoo import Command, fields
from odoo.addons.l10n_ar.tests.common import TestArCommon
from odoo.tests import Form, tagged


@tagged("post_install", "-at_install")
class TestLocalizationUx(TestArCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company_ri.use_payment_pro = True
        cls.today = fields.Date.today()
        cls.journal = cls._create_journal("preprinted")
        cls.bank = cls.env["account.journal"].create({
            "name": "Sky UX Bank", "code": "SUXB", "type": "bank", "company_id": cls.company_ri.id,
        })
        cls.tax = cls.env.ref("account.%s_base_tax_withholding_iibb_caba_incurred" % cls.company_ri.id)

    def _invoice(self):
        invoice = self._create_invoice_ar(
            journal_id=self.journal, partner_id=self.res_partner_adhoc,
            invoice_date=self.today,
        )
        invoice.invoice_line_ids.write({"price_unit": 1000, "quantity": 1})
        invoice.action_post()
        return invoice

    def _receipt(self, invoice):
        debt = invoice.line_ids.filtered(lambda line: line.account_id.account_type == "asset_receivable")
        return self.env["account.payment"].create({
            "partner_type": "customer", "payment_type": "inbound",
            "partner_id": invoice.partner_id.id, "journal_id": self.bank.id,
            "date": self.today, "amount": invoice.amount_total,
            "to_pay_move_line_ids": [Command.set(debt.ids)],
        })

    def test_customer_receipt_withholding_adjusts_amount(self):
        invoice = self._invoice()
        self.assertEqual(invoice.amount_total, 1210)
        payment = self._receipt(invoice)
        with Form(payment) as form:
            with form.l10n_ar_withholding_line_ids.new() as withholding:
                withholding.tax_id = self.tax
                withholding.name = "SKY-50"
                withholding.amount = 50
            self.assertEqual(form.amount, 1160)
        self.assertEqual(payment.amount_exact, 1160)
        self.assertEqual(payment.payment_total, 1210)
        payment.action_post()
        self.assertEqual(invoice.payment_state, "paid")
        lines = payment.move_id.line_ids.filtered(lambda line: line.tax_line_id == self.tax)
        self.assertEqual(abs(sum(lines.mapped("balance"))), 50)

    def test_supplier_and_check_payments_unchanged(self):
        invoice = self._invoice()
        payment = self._receipt(invoice)
        method = self.env["account.payment.method"].search([
            ("code", "=", "new_third_party_checks"), ("payment_type", "=", "inbound"),
        ], limit=1)
        self.assertTrue(method)
        method_line = self.env["account.payment.method.line"].create({
            "journal_id": self.bank.id, "payment_method_id": method.id,
        })
        payment.payment_method_line_id = method_line
        payment.l10n_ar_withholding_line_ids = [Command.create({
            "tax_id": self.tax.id, "name": "SKY-CHECK", "amount": 50,
        })]
        before = payment.amount
        payment._onchange_withholdings()
        self.assertEqual(payment.amount, before)
        # A supplier bill with a withholding of 50 keeps the upstream netting behavior.
        purchase = self.env["account.journal"].create({
            "name": "Sky UX Purchases", "code": "SUXP", "type": "purchase",
            "company_id": self.company_ri.id, "l10n_latam_use_documents": False,
        })
        bill = self.env["account.move"].create({
            "move_type": "in_invoice", "journal_id": purchase.id,
            "partner_id": self.res_partner_adhoc.id, "invoice_date": self.today,
            "invoice_line_ids": [Command.create({
                "name": "Sky purchase", "quantity": 1, "price_unit": 1210,
                "account_id": self.company_data["default_account_expense"].id,
                "tax_ids": [Command.clear()],
            })],
        })
        bill.action_post()
        tax = self.env.ref("account.%s_ex_tax_withholding_iibb_caba_applied" % self.company_ri.id)
        tax = tax.copy({"name": "Sky supplier 50", "amount_type": "fixed", "amount": 50})
        debt = bill.line_ids.filtered(lambda line: line.account_id.account_type == "liability_payable")
        supplier = self.env["account.payment"].create({
            "partner_type": "supplier", "payment_type": "outbound",
            "partner_id": bill.partner_id.id, "journal_id": self.bank.id, "amount": 1210,
            "to_pay_move_line_ids": [Command.set(debt.ids)],
            "l10n_ar_withholding_line_ids": [Command.create({"tax_id": tax.id, "base_amount": 1210})],
        })
        self.assertEqual(supplier.withholdings_amount, 50)
        supplier._onchange_withholdings()
        self.assertEqual(supplier.amount, 1160)
        self.assertEqual(supplier.amount_exact, 1160)

    def test_customer_withholding_minimum_and_repeated_onchange(self):
        payment = self._receipt(self._invoice())
        with Form(payment) as form:
            with form.l10n_ar_withholding_line_ids.new() as withholding:
                withholding.tax_id = self.tax
                withholding.name = "SKY-LIMIT"
                withholding.amount = 1500
            self.assertEqual(form.amount, 0)
        payment._onchange_withholdings()
        self.assertEqual(payment.amount, 0)
        self.assertEqual(payment.amount_exact, 0)

    def test_customer_bundle_main_is_not_adjusted(self):
        invoices = self._invoice() | self._invoice()
        debt = invoices.line_ids.filtered(lambda line: line.account_id.account_type == "asset_receivable")
        journal = self.env["account.journal"].browse(self.company_ri._get_bundle_journal("inbound"))
        method = journal.inbound_payment_method_line_ids.filtered(lambda line: line.code == "payment_bundle")
        main = self.env["account.payment"].create({
            "partner_type": "customer", "payment_type": "inbound",
            "partner_id": self.res_partner_adhoc.id, "journal_id": journal.id,
            "payment_method_line_id": method.id, "date": self.today,
            "to_pay_move_line_ids": [Command.set(debt.ids)],
            "l10n_ar_withholding_line_ids": [Command.create({
                "tax_id": self.tax.id, "name": "SKY-BUNDLE", "amount": 100,
            })],
        })
        self.assertTrue(main.is_main_payment)
        main._onchange_withholdings()
        self.assertEqual(main.amount, 0)
        for amount in (900, 1420):
            self.env["account.payment"].create({
                "main_payment_id": main.id, "journal_id": self.bank.id,
                "partner_type": "customer", "payment_type": "inbound",
                "partner_id": self.res_partner_adhoc.id, "amount": amount,
            })
        self.assertEqual(main.payment_total, 2420)
        main.action_post()
        self.assertEqual(invoices.mapped("payment_state"), ["paid", "paid"])

    def test_vat_line_action_view_mode(self):
        action = self.env.ref("l10n_ar_fiscal_ws_reports.action_account_ar_vat_line")
        self.assertEqual(action.view_mode, "pivot,list")

    def test_ledger_open_invoice(self):
        invoice = self._invoice()
        ledger = self.env["account.vat.ledger"].create({
            "type": "sale", "date_from": self.today, "date_to": self.today,
            "journal_ids": [Command.set(self.journal.ids)], "first_page": 1,
        })
        self.assertIn(invoice, ledger.invoice_ids.move_id)
        for line in ledger.invoice_ids:
            action = line.open_journal_entry()
            self.assertEqual(action["res_model"], "account.move")
            self.assertEqual(action["res_id"], line.move_id.id)
            self.assertEqual(action["target"], "current")
        view = self.env.ref("l10n_ar_fiscal_ws_reports.account_vat_ledger_form")
        result = ledger.get_views([(view.id, "form")])
        arch = etree.fromstring(result["views"]["form"]["arch"])
        lists = arch.xpath("//field[@name='invoice_ids']/list")
        self.assertEqual(len(lists), 1)
        self.assertEqual(lists[0].get("no_open"), "1")
        self.assertEqual(lists[0].get("create"), "0")
        self.assertEqual(lists[0].get("delete"), "0")
        self.assertTrue(lists[0].xpath("button[@name='open_journal_entry'][@type='object']"))

    def test_vat_line_company_rule(self):
        from odoo.exceptions import AccessError
        from odoo.tests.common import new_test_user

        first = self._invoice()
        company = self.company_mono
        journal = self.env["account.journal"].with_company(company).create({
            "name": "Sky VAT second company", "code": "SVAT", "type": "sale",
            "company_id": company.id, "l10n_latam_use_documents": False,
        })
        tax = self.env["account.tax"].with_company(company).search([
            ("company_id", "=", company.id), ("type_tax_use", "=", "sale"),
            ("tax_group_id.l10n_ar_vat_afip_code", "=", "5"),
        ], limit=1)
        self.assertTrue(tax)
        account = self.env["account.account"].with_company(company).search([
            ("company_ids", "in", company.ids), ("account_type", "=", "income"),
        ], limit=1)
        second = self.env["account.move"].with_company(company).create({
            "move_type": "out_invoice", "journal_id": journal.id,
            "partner_id": self.res_partner_adhoc.id, "invoice_date": self.today,
            "invoice_line_ids": [Command.create({
                "name": "Sky VAT second company", "account_id": account.id,
                "quantity": 1, "price_unit": 100, "tax_ids": [Command.set(tax.ids)],
            })],
        })
        second.action_post()
        user = new_test_user(
            self.env, login="sky_vat_companies", groups="account.group_account_user",
            company_id=self.company_ri.id,
            company_ids=[Command.set((self.company_ri | company).ids)],
        )
        lines = self.env["account.ar.vat.line"].with_user(user)
        domain = [("move_id", "in", (first | second).ids)]
        one = lines.with_context(allowed_company_ids=self.company_ri.ids).search(domain)
        self.assertEqual(one.move_id, first)
        with self.assertRaises(AccessError):
            lines.with_context(allowed_company_ids=self.company_ri.ids).browse(second.id).read(["company_id"])
        both = lines.with_context(allowed_company_ids=(self.company_ri | company).ids).search(domain)
        self.assertEqual(set(both.company_id.ids), {self.company_ri.id, company.id})
        for line in both:
            action = line.open_journal_entry()
            move = self.env["account.move"].with_user(user).with_context(
                allowed_company_ids=(self.company_ri | company).ids,
            ).browse(action["res_id"])
            self.assertTrue(move.read(["name"]))
        rule = self.env.ref("sky_l10n_ar_ux.rule_account_ar_vat_line_company")
        self.assertTrue(rule["global"])
        self.assertTrue(all(rule[f"perm_{op}"] for op in ("read", "write", "create", "unlink")))
