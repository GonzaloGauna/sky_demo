# ruff: noqa: F821
"""dw shell sky_demo loc_ar_3 < scripts/loc_ar_rev2/check_loc_ar_3c.py.

Producto real compartido; fixtures fiscales locales y configuración con rollback.
"""
import json
from pathlib import Path
from unittest.mock import patch

from odoo import Command
from odoo.modules.module import get_module_path

assert env.cr.dbname == "sky_demo__loc_ar_3"
config = env["ir.config_parameter"].sudo()
assert config.get_param("database.is_neutralized") == "true"
assert env["res.company"]._get_environment_type() == "homologation"
assert not env["res.company"].with_context(active_test=False).search_count([("arba_cot", "!=", False)])
try:
    with patch("requests.sessions.Session.request", side_effect=AssertionError("External network forbidden")) as network:
        reference = env["res.company"].browse(2)
        targets = env["res.company"].browse([24, 26])
        assert all(company.account_fiscal_country_id.code == "AR" for company in reference | targets)
        product = env["product.template"].search([("company_id", "=", False)], limit=1)
        assert product
        original = {name: product[name].ids for name in ("taxes_id", "supplier_taxes_id")}
        config.set_param("sky_product_tax_sync.reference_company_id", reference.id)
        config.set_param("sky_product_tax_sync.enabled", True)
        sales = env["account.tax"].search([("company_id", "=", reference.id), ("amount", "=", 21), ("type_tax_use", "=", "sale")], limit=1)
        purchases = env["account.tax"].search([("company_id", "=", reference.id), ("amount", "=", 21), ("type_tax_use", "=", "purchase")], limit=1)
        assert sales and purchases
        preserved = {name: product[name].filtered(lambda tax: tax.company_id.id == 1).ids for name in original}
        school_before = {name: product[name].filtered(lambda tax: tax.company_id.id == 26).ids for name in original}
        product.write({"taxes_id": [Command.link(sales.id)], "supplier_taxes_id": [Command.link(purchases.id)]})
        school = targets.filtered(lambda company: company.id == 26)
        # The dump has no 21% equivalents in the school. Prove the warning first.
        assert product.message_ids.filtered(lambda msg: school.name in (msg.body or "") and "no hay equivalente" in (msg.body or ""))
        assert all(product[name].filtered(lambda tax: tax.company_id.id == 26).ids == school_before[name] for name in original)
        print("MISSING_EQUIVALENT_OK school; chatter and existing links preserved")
        # Synthetic equivalents only inside this transaction; no chart/customer data changed.
        group = env["account.tax.group"].create({
            "name": "IVA prueba rollback", "company_id": school.id, "l10n_ar_vat_afip_code": "5",
        })
        school_taxes = env["account.tax"].create([
            {"name": "IVA 21% prueba rollback", "company_id": school.id, "tax_group_id": group.id,
             "type_tax_use": source.type_tax_use, "amount_type": source.amount_type,
             "amount": source.amount, "price_include_override": "tax_included" if source.price_include else "tax_excluded"}
            for source in sales | purchases
        ])
        stats = product._sky_sync_taxes()
        for company in targets:
            for name in original:
                linked = product[name].filtered(lambda tax, company=company: tax.company_id == company)
                assert linked and all(tax.amount == 21 for tax in linked)
        for name in original:
            assert product[name].filtered(lambda tax: tax.company_id.id == 1).ids == preserved[name]
        assert school_taxes <= product.taxes_id | product.supplier_taxes_id
        print("REAL_SHARED_PRODUCT_OK", product.id, stats, "targets=24,26; company1 preserved")
        names = json.loads((Path(get_module_path("sky_product_tax_sync")).parent / "docs/loc_ar_rev2/modules.json").read_text())
        installed = env["ir.module.module"].search_count([("name", "in", names), ("state", "=", "installed")])
        assert installed == len(names)
        print("LOC_AR_REV2_OK", installed, "/", len(names))
        assert network.call_count == 0
        print("NETWORK_CALLS", network.call_count)
finally:
    env.cr.rollback()
    print("ROLLBACK: product, tax fixtures, messages and settings discarded")

env.invalidate_all()
env.registry.clear_cache("stable")  # ir.config_parameter caches values beyond a cursor rollback.
assert all(product[name].ids == original[name] for name in original)
assert not env["account.tax.group"].search_count([("name", "=", "IVA prueba rollback")])
assert config.get_param("sky_product_tax_sync.enabled", "False") == "False"
print("ROLLBACK_VERIFIED: original links, no fixtures, synchronization disabled")
