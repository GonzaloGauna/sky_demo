# ruff: noqa: F821
"""Criterio 17: ejecutar con dw shell sky_demo loc_ar_2b; siempre rollback."""
from odoo import Command, fields

assert env.cr.dbname == "sky_demo__loc_ar_2b"
assert env["ir.config_parameter"].sudo().get_param("database.is_neutralized") == "true"
assert env["res.company"]._get_environment_type() == "homologation"

try:
    club = env["res.company"].browse(2)
    other = env["res.company"].browse(4)
    E = env(context=dict(env.context, allowed_company_ids=[2, 4], tracking_disable=True))
    partner = E["res.partner"].browse(other.partner_id.id)
    journal = E["account.journal"].browse(59)
    assert journal.company_id == club and journal.l10n_ar_afip_pos_system == "II_IM"
    # Usar exclusivamente el diario preimpreso: action_post no llama a ARCA.
    tax = E["account.tax"].search([
        ("company_id", "=", 2), ("name", "=", "IVA 21%"), ("type_tax_use", "=", "sale"),
    ], limit=1)
    assert tax
    for selected in ([2], [2, 4]):
        moves = E["account.move"].with_context(allowed_company_ids=selected)
        fiscal = moves.create({
            "move_type": "out_invoice", "partner_id": partner.id, "journal_id": journal.id,
            "invoice_date": fields.Date.today(),
            "invoice_line_ids": [Command.create({
                "name": "Prueba GEN-02 fiscal", "quantity": 1, "price_unit": 1000,
                "tax_ids": [Command.set(tax.ids)],
            })],
        })
        fiscal.action_post()
        assert fiscal.state == "posted" and fiscal.company_id == club
        assert fiscal.l10n_latam_document_type_id.code == "1", "Se esperaba factura A"
        print("GEN02_FISCAL_OK", selected, fiscal.name)
    internal_journal = E["account.journal"].create({
        "name": "Prueba interna fase 2b", "code": "T2B", "type": "sale",
        "company_id": 2, "l10n_latam_use_documents": False,
    })
    internal = E["account.move"].create({
        "move_type": "out_invoice", "partner_id": partner.id, "journal_id": internal_journal.id,
        "invoice_date": fields.Date.today(),
        "invoice_line_ids": [Command.create({
            "name": "Prueba GEN-02 interna", "quantity": 1, "price_unit": 750,
            "tax_ids": [Command.clear()],
        })],
    })
    internal.action_post()
    assert internal.state == "posted" and not internal.l10n_latam_use_documents
    print("GEN02_INTERNAL_OK", internal.name)

    # El diálogo entrega propiedades de ambas empresas sin cambiar la activa.
    contact = E["res.partner"].create({"name": "Prueba propiedades fase 2b"})
    expected = {}
    for company in club | other:
        account = E["account.account"].search([
            ("company_ids", "in", company.ids), ("account_type", "=", "asset_receivable"),
        ], limit=1)
        assert account
        contact.with_company(company).property_account_receivable_id = account
        expected[company.id] = account.id
    E.flush_all()
    values = E["base.company.dependent"].get_company_dependent_values(
        "res.partner", contact.id, "property_account_receivable_id",
    )["values"]
    assert {row["company_id"]: row["value_id"] for row in values} == expected
    assert E.company.id == 2
    print("COMPANY_PROPERTIES_OK", expected)

    E.user.write({"group_ids": [Command.link(E.ref("base.group_multi_company").id)]})
    club.short_name = "CLUB-2B"
    journal._compute_display_name()
    assert "CLUB-2B" in journal.display_name
    print("JOURNAL_SHORT_NAME_OK", journal.display_name)

    # Alternativa autorizada al PR #226688: pedido completo, tipo, secuencia y diario.
    sequence = E["ir.sequence"].create({"name": "Prueba fase 2b", "prefix": "T2B/", "company_id": 2})
    typology = E["sale.order.type"].create({
        "name": "Alquileres prueba fase 2b", "company_id": 2,
        "sequence_id": sequence.id, "journal_id": journal.id,
    })
    product = E["product.product"].create({
        "name": "Servicio prueba fase 2b", "type": "service", "invoice_policy": "order",
        "list_price": 1000, "taxes_id": [Command.set(tax.ids)],
    })
    order = E["sale.order"].create({
        "partner_id": partner.id, "company_id": 2, "type_id": typology.id,
        "order_line": [Command.create({"product_id": product.id, "product_uom_qty": 1})],
    })
    order.action_confirm()
    assert order.state == "sale" and order.name.startswith("T2B/")
    invoices = order._create_invoices()
    assert len(invoices) == 1 and invoices.journal_id == journal and invoices.company_id == club
    invoices.invoice_date = fields.Date.today()
    invoices.action_post()
    assert invoices.state == "posted"
    print("SALE_COMPLETE_OK", order.name, invoices.name, invoices.journal_id.id)
finally:
    env.cr.rollback()
    print("ROLLBACK: datos de prueba descartados")
