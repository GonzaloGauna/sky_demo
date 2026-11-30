import base64
from io import BytesIO
from unittest.mock import patch

from openpyxl import load_workbook

from odoo import fields
from odoo.addons.l10n_latam_check_ux.tests.common import LatamCheckCommon
from odoo.exceptions import AccessError, UserError
from odoo.tests import tagged
from odoo.tests.common import new_test_user


@tagged("post_install", "-at_install")
class TestOpening(LatamCheckCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        (cls.bank_journal.outbound_payment_method_line_ids.filtered(lambda line: line.code == "own_checks") - cls.own_checks_line).unlink()
        cls.opening_account = cls._create_account("SKYOPEN", "Apertura ficticia")
        cls.debit_bank = cls.env["account.journal"].create({
            "name": "Banco débito ficticio", "code": "SKYDB", "type": "bank", "company_id": cls.company.id,
        })

    def _wizard(self, bad=False):
        wizard = self.env["sky.check.opening"].create({"opening_account_id": self.opening_account.id})
        wizard.action_template()
        book = load_workbook(BytesIO(base64.b64decode(wizard.template)))
        today = fields.Date.to_string(self.today)
        third = book["Cheques de terceros"]
        for i in range(2):
            third.append([today, self.partner.name, self.bank.name, f"SKY00{i}", today,
                          100 + i, self.company_currency.name, self.third_party_journal.code])
        book["Cheques propios"].append([today, "99999999999" if bad else self.partner.name,
                                       self.bank_journal.code, "SKYOWN01", today, 300, self.debit_bank.code])
        stream = BytesIO()
        book.save(stream)
        wizard.file = base64.b64encode(stream.getvalue())
        return wizard

    def test_valid_workbook_and_debit(self):
        wizard = self._wizard()
        with patch("requests.sessions.Session.request", side_effect=AssertionError("Network forbidden")):
            wizard.action_validate()
            self.assertIn("Filas válidas: 3", wizard.report)
            wizard.action_import()
            self.assertTrue(wizard.done, wizard.report)
            checks = self.env["l10n_latam.check"].search([("name", "like", "SKY")])
            self.assertEqual(len(checks), 3)
            third = checks.filtered(lambda c: c.payment_method_code == "new_third_party_checks")
            self.assertEqual(len(third), 2)
            self.assertEqual(third.mapped("current_journal_id"), self.third_party_journal)
            own = checks - third
            self.assertEqual(own.issue_state, "handed")
            self.assertEqual(own.sky_debit_journal_id, self.debit_bank)
            for payment in checks.payment_id:
                self.assert_move_balanced(payment.move_id)
                self.assertEqual(payment.destination_account_id, self.opening_account)
                self.assertIn(self.opening_account, payment.move_id.line_ids.account_id)
                self.assertEqual(payment.move_id.state, "posted")
            debit = self.env["account.check.action.wizard"].with_context(active_ids=own.ids).create({"date": self.today})
            self.assertEqual(debit.sky_debit_journal_id, self.debit_bank)
            debit.action_confirm()
            self.assertEqual(own.issue_state, "debited")
            self.assertEqual(own.outstanding_line_id.amount_residual, 0)
            self.assertIn(self.debit_bank, own.outstanding_line_id.matched_debit_ids.debit_move_id.journal_id)
            with self.assertRaises(UserError):
                wizard.action_import()

    def test_invalid_row_creates_nothing(self):
        wizard = self._wizard(bad=True)
        before = [self.env[m].search_count([]) for m in ("l10n_latam.check", "account.payment", "account.move")]
        wizard.action_import()
        self.assertFalse(wizard.done)
        self.assertIn("Cheques propios, fila 2", wizard.report)
        self.assertIn("99999999999", wizard.report)
        self.assertEqual(before, [self.env[m].search_count([]) for m in ("l10n_latam.check", "account.payment", "account.move")])

    def test_native_error_rolls_back_entire_batch(self):
        wizard = self._wizard()
        payment_model = type(self.env["account.payment"])
        original = payment_model.action_post
        calls = []

        def fail_last(payment):
            calls.append(payment.id)
            if len(calls) == 3:
                raise UserError("Fallo nativo simulado")
            return original(payment)

        before = [self.env[m].search_count([]) for m in ("l10n_latam.check", "account.payment", "account.move")]
        with patch.object(payment_model, "action_post", fail_last):
            wizard.action_import()
        self.assertEqual(len(calls), 3)
        self.assertFalse(wizard.done)
        self.assertIn("No se importó ninguna fila", wizard.report)
        self.assertEqual(before, [self.env[m].search_count([]) for m in ("l10n_latam.check", "account.payment", "account.move")])

    def test_payment_pro_enabled(self):
        self.company.use_payment_pro = True
        wizard = self._wizard()
        wizard.action_import()
        self.assertTrue(wizard.done, wizard.report)
        payments = self.env["l10n_latam.check"].search([("name", "like", "SKY")]).payment_id
        self.assertEqual(len(payments), 3)
        for payment in payments:
            self.assert_move_balanced(payment.move_id)
            self.assertEqual(payment.destination_account_id, self.opening_account)
            self.assertEqual(len(payment.move_id.line_ids), 2)

    def test_all_rows_reported_and_duplicates_rejected(self):
        wizard = self._wizard()
        book = load_workbook(BytesIO(base64.b64decode(wizard.file)))
        book["Cheques de terceros"]["B2"] = "CUIT inexistente"
        book["Cheques propios"]["G2"] = "Banco inexistente"
        stream = BytesIO()
        book.save(stream)
        wizard.file = base64.b64encode(stream.getvalue())
        wizard.action_import()
        self.assertIn("Cheques de terceros, fila 2", wizard.report)
        self.assertIn("Cheques propios, fila 2", wizard.report)
        self.assertFalse(wizard.done)
        clean = self._wizard()
        clean.action_import()
        self.assertTrue(clean.done, clean.report)
        duplicate = self._wizard()
        duplicate.action_import()
        self.assertFalse(duplicate.done)
        self.assertIn("Duplicado".lower(), duplicate.report.lower())

    def test_security_and_foreign_currency(self):
        user = new_test_user(self.env, login="sky_opening_accountant", groups="account.group_account_user")
        with self.assertRaises(AccessError):
            self.env["sky.check.opening"].with_user(user).create({"opening_account_id": self.opening_account.id})
        wizard = self._wizard()
        book = load_workbook(BytesIO(base64.b64decode(wizard.file)))
        book["Cheques de terceros"]["G2"] = self.foreign_currency.name
        book["Cheques de terceros"]["G3"] = self.foreign_currency.name
        self.bank_journal.currency_id = self.foreign_currency
        self.debit_bank.currency_id = self.foreign_currency
        stream = BytesIO()
        book.save(stream)
        wizard.file = base64.b64encode(stream.getvalue())
        wizard.action_import()
        self.assertTrue(wizard.done, wizard.report)
        own = self.env["l10n_latam.check"].search([("name", "=", "SKYOWN01")])
        self.assertEqual(own.currency_id, self.foreign_currency)
        self.assertEqual(own.outstanding_line_id.balance, -30000)
        debit = self.env["account.check.action.wizard"].with_context(active_ids=own.ids).create({"date": self.today})
        debit.action_confirm()
        self.assertEqual(own.issue_state, "debited")
        self.assertEqual(own.outstanding_line_id.amount_residual_currency, 0)

    def test_explicit_checkbook_in_journal_with_multiple_methods(self):
        self._add_method_line(self.bank_journal, self.own_checks_method, "Otra chequera", self.deferred_check_account)
        wizard = self._wizard()
        wizard.action_validate()
        self.assertIn("Cheques propios, fila 2", wizard.report)
        book = load_workbook(BytesIO(base64.b64decode(wizard.file)))
        book["Cheques propios"]["C2"] = f"{self.bank_journal.code}/{self.own_checks_line.name}"
        stream = BytesIO()
        book.save(stream)
        wizard.file = base64.b64encode(stream.getvalue())
        wizard.action_import()
        self.assertTrue(wizard.done, wizard.report)
        check = self.env["l10n_latam.check"].search([("name", "=", "SKYOWN01")])
        self.assertEqual(check.payment_method_line_id, self.own_checks_line)
