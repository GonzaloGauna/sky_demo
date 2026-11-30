# ruff: noqa: F821
"""dw shell sky_demo loc_ar_3 < scripts/loc_ar_rev2/check_loc_ar_3d.py.

Aceptación TES-03/04 con datos ficticios y rollback verificado; red bloqueada.
"""
import base64
import json
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

from openpyxl import load_workbook

from odoo import Command, fields
from odoo.modules.module import get_module_path

assert env.cr.dbname == "sky_demo__loc_ar_3"
config = env["ir.config_parameter"].sudo()
assert config.get_param("database.is_neutralized") == "true"
assert env["res.company"]._get_environment_type() == "homologation"
assert not env["res.company"].with_context(active_test=False).search_count([("arba_cot", "!=", False)])
models = ("l10n_latam.check", "account.payment", "account.move", "account.journal", "res.partner")
before = {model: env[model].search_count([]) for model in models}
try:
    with patch("requests.sessions.Session.request", side_effect=AssertionError("External network forbidden")) as network:
        company = env["res.company"].browse(2)
        env = env(context=dict(env.context, allowed_company_ids=company.ids))
        # Recalculate baseline in the same company context as the final check.
        before = {model: env[model].search_count([]) for model in models}
        today = fields.Date.today()
        accounts = env["account.account"].create([
            {"name": name, "code": code, "account_type": "asset_current", "reconcile": reconcile,
             "company_ids": [Command.set(company.ids)]}
            for name, code, reconcile in (("Apertura ficticia 3d", "SKY3DOPEN", False),
                                           ("Cartera ficticia 3d", "SKY3DTHIRD", True),
                                           ("Propios ficticios 3d", "SKY3DOWN", True))
        ])
        opening, third_account, own_account = accounts
        partner = env["res.partner"].create({"name": "Tercero ficticio 3d", "vat": "30710158254"})
        bank = env["res.bank"].create({"name": "Banco emisor ficticio 3d", "bank_number": "999"})
        wallet, issuer, debit_bank = env["account.journal"].create([
            {"name": "Cartera ficticia 3d", "code": "SK3TC", "type": "cash", "company_id": company.id},
            {"name": "Emisor ficticio 3d", "code": "SK3EM", "type": "bank", "company_id": company.id, "check_add_debit_button": True},
            {"name": "Débito ficticio 3d", "code": "SK3DB", "type": "bank", "company_id": company.id},
        ])
        for journal, code, account in ((wallet, "new_third_party_checks", third_account),
                                       (wallet, "in_third_party_checks", third_account),
                                       (issuer, "own_checks", own_account)):
            method = env.ref("l10n_latam_check.account_payment_method_" + code)
            lines = (journal.inbound_payment_method_line_ids | journal.outbound_payment_method_line_ids).filtered(lambda line, method=method: line.payment_method_id == method)
            if lines:
                lines.payment_account_id = account
            else:
                env["account.payment.method.line"].create({"journal_id": journal.id, "payment_method_id": method.id, "payment_account_id": account.id})
        wizard = env["sky.check.opening"].create({"opening_account_id": opening.id})
        wizard.action_template()
        book = load_workbook(BytesIO(base64.b64decode(wizard.template)))
        for number, amount in (("SKY3D001", 100), ("SKY3D002", 200)):
            book["Cheques de terceros"].append([today, partner.name, bank.name, number, today, amount, company.currency_id.name, wallet.code])
        book["Cheques propios"].append([today, "CUIT inexistente 3d", issuer.code, "SKY3D003", today, 300, debit_bank.code])
        output = BytesIO()
        book.save(output)
        wizard.file = base64.b64encode(output.getvalue())
        counts = {model: env[model].search_count([]) for model in models}
        wizard.action_import()
        assert not wizard.done and "Cheques propios, fila 2" in wizard.report, wizard.report
        assert counts == {model: env[model].search_count([]) for model in models}
        print("INVALID_ROW_OK: zero new checks/payments/moves;", wizard.report)
        book["Cheques propios"]["B2"] = partner.name
        output = BytesIO()
        book.save(output)
        wizard.file = base64.b64encode(output.getvalue())
        wizard.action_validate()
        assert "Filas válidas: 3" in wizard.report, wizard.report
        assert counts == {model: env[model].search_count([]) for model in models}
        wizard.action_import()
        assert wizard.done, wizard.report
        checks = env["l10n_latam.check"].search([("name", "in", ["SKY3D001", "SKY3D002", "SKY3D003"])])
        assert len(checks) == 3
        own = checks.filtered(lambda c: c.payment_method_code == "own_checks")
        assert len(checks - own) == 2 and (checks - own).current_journal_id == wallet
        assert own.issue_state == "handed" and own.sky_debit_journal_id == debit_bank
        for payment in checks.payment_id:
            assert payment.move_id.state == "posted" and payment.destination_account_id == opening
            assert company.currency_id.is_zero(sum(payment.move_id.line_ids.mapped("balance")))
            assert len(payment.move_id.line_ids) == 2
        print("OPENING_OK: 2 third party on hand, 1 own handed; 3 balanced posted opening moves")
        debit = env["account.check.action.wizard"].with_context(active_ids=own.ids).create({"date": today})
        assert debit.sky_debit_journal_id == debit_bank
        debit.action_confirm()
        assert own.issue_state == "debited" and not own.outstanding_line_id.amount_residual
        assert own.outstanding_line_id.matched_debit_ids.debit_move_id.journal_id == debit_bank
        print("DEBIT_BANK_OK: proposed and used different bank; pending check reconciled")
        names = json.loads((Path(get_module_path("sky_l10n_ar_opening")).parent / "docs/loc_ar_rev2/modules.json").read_text())
        installed = env["ir.module.module"].search_count([("name", "in", names), ("state", "=", "installed")])
        assert installed == len(names)
        print("LOC_AR_REV2_OK", installed, "/", len(names))
        assert network.call_count == 0
        print("NETWORK_CALLS", network.call_count)
finally:
    env.cr.rollback()

env.invalidate_all()
assert before == {model: env[model].search_count([]) for model in models}
assert not env["account.account"].search_count([("name", "=", "Apertura ficticia 3d")])
assert config.get_param("database.is_neutralized") == "true"
assert env["res.company"]._get_environment_type() == "homologation"
assert not env["res.company"].with_context(active_test=False).search_count([("arba_cot", "!=", False)])
print("ROLLBACK_VERIFIED: no fixtures, checks, payments, opening/debit moves persisted; neutralized")
