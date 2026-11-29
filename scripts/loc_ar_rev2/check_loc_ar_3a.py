# ruff: noqa: F821
"""Criterios 2–5, 20 y 21: dw shell sky_demo loc_ar_3 < este archivo.

Configuración y datos de prueba siempre con rollback; COT solo en memoria.
"""
import unittest
from io import BytesIO
from unittest.mock import patch

from odoo import Command, fields
from odoo.exceptions import UserError
from odoo.tools.pdf import PdfReader

assert env.cr.dbname == "sky_demo__loc_ar_3"
assert env["ir.config_parameter"].sudo().get_param("database.is_neutralized") == "true"
assert env["res.company"]._get_environment_type() == "homologation"
assert not env["res.company"].with_context(active_test=False).search_count([("arba_cot", "!=", False)])


class TestLocAr3a(unittest.TestCase):
    def test_club_workflow(self):
        E = env(context=dict(env.context, allowed_company_ids=[2], tracking_disable=True, lang="en_US"))
        club = E.company
        warehouse = E["stock.warehouse"].search([("company_id", "=", club.id)], limit=1)
        self.assertTrue(warehouse)
        customer = E["res.partner"].create({
            "name": "Cliente ficticio 3a", "country_id": E.ref("base.ar").id,
            "state_id": E.ref("base.state_ar_b").id, "street": "Calle de prueba 123",
            "city": "La Plata", "zip": "1900", "vat": "30714295698",
            "l10n_latam_identification_type_id": E.ref("l10n_ar.it_cuit").id,
            "l10n_ar_afip_responsibility_type_id": E.ref("l10n_ar.res_IVARI").id,
        })
        tax = E["account.tax"].search([
            ("company_id", "=", club.id), ("amount", "=", 21), ("type_tax_use", "=", "sale"),
        ], limit=1)
        self.assertTrue(tax)
        product = E["product.product"].create({
            "name": "Producto ficticio 3a", "type": "consu", "invoice_policy": "order",
            "list_price": 1000, "arba_code": "123456", "default_code": "T3A",
            "taxes_id": [Command.set(tax.ids)],
        })
        product.uom_id.arba_code = "1"
        operation = warehouse.out_type_id
        operation.write({
            "l10n_ar_voucher_print_mode": "autoprinted",
            "l10n_ar_cai_authorization_code": "12345678901234",
            "l10n_ar_cai_expiration_date": "2030-12-31",
            "l10n_ar_sequence_number_start": "00000001",
            "l10n_ar_sequence_number_end": "99999999",
            "l10n_ar_document_type_id": E.ref("l10n_ar.dc_r_r").id,
            "l10n_ar_delivery_sequence_prefix": "00001",
            "auto_assign_delivery_guide": True, "l10n_ar_copies": "duplicado",
        })
        self.assertTrue(operation.l10n_ar_sequence_id)
        journal = E["account.journal"].browse(59)
        self.assertEqual(journal.company_id, club)
        self.assertEqual(journal.l10n_ar_afip_pos_system, "II_IM")
        typology = E["sale.order.type"].create({
            "name": "Alquileres", "company_id": club.id, "warehouse_id": warehouse.id,
            "picking_type_id": operation.id, "journal_id": journal.id,
        })
        order = E["sale.order"].create({
            "partner_id": customer.id, "company_id": club.id, "type_id": typology.id,
            "order_line": [Command.create({"product_id": product.id, "product_uom_qty": 2, "price_unit": 1000})],
        })
        self.assertTrue(order.vat_discriminated)
        self.assertAlmostEqual(order.amount_untaxed, 2000)
        self.assertAlmostEqual(order.amount_total, 2420)
        self.assertAlmostEqual(order.order_line.report_price_subtotal, 2000)
        customer.l10n_ar_afip_responsibility_type_id = E.ref("l10n_ar.res_CF")
        self.assertFalse(order.vat_discriminated)
        self.assertAlmostEqual(order.order_line.report_price_subtotal, 2420)
        customer.l10n_ar_afip_responsibility_type_id = E.ref("l10n_ar.res_IVARI")
        order.action_confirm()
        picking = order.picking_ids
        self.assertEqual(len(picking), 1)
        picking.move_ids.write({"quantity": 2, "picked": True})
        picking.button_validate()
        self.assertEqual(picking.state, "done")
        self.assertRegex(picking.l10n_ar_delivery_guide_number, r"^00001-\d{8}$")
        self.assertEqual(picking.partner_id, customer)
        self.assertTrue(picking.date_done)
        view = E["stock.picking"].get_view(E.ref("stock.vpicktree").id, "list")["arch"]
        for field in ("l10n_ar_delivery_guide_number", "partner_id", "scheduled_date"):
            self.assertIn(field, view)
        print("REMITO_OK", picking.l10n_ar_delivery_guide_number, "cliente y fecha en lista")
        # El puerto publicado 8160 pertenece al host; wkhtmltopdf usa el HTTP interno.
        E["ir.config_parameter"].sudo().set_param("report.url", "http://127.0.0.1:8069")
        report = E["ir.actions.report"]
        html = report._render_qweb_html("stock.action_report_delivery", picking.ids)[0]
        self.assertEqual([html.count(x) for x in (b"ORIGINAL", b"DUPLICADO")], [1, 1])
        pdf = report._render_qweb_pdf("stock.action_report_delivery", picking.ids)[0]
        self.assertTrue(pdf.startswith(b"%PDF"))
        self.assertEqual(len(PdfReader(BytesIO(pdf)).pages), 2)
        print("COPIAS_PDF_OK", len(pdf), "bytes; ORIGINAL y DUPLICADO")
        invoices = order._create_invoices()
        self.assertEqual(invoices.journal_id, journal)
        self.assertEqual(invoices.l10n_latam_document_type_id.code, "1")
        print("VENTA_OK", order.amount_untaxed, order.amount_total, "diario", journal.id, "documento A")

        # Conserva CUIT/domicilio del club y almacén. Producto y destinatario ficticios.
        args = (fields.Datetime.now(), "U", club.partner_id, "ABC123", False, "0", order.amount_untaxed)
        with patch("requests.post", side_effect=AssertionError("Red COT prohibida")) as post:
            filename, content, mimetype = picking._get_arba_file_data(*args)
            rows = [row.split("|") for row in content.rstrip("\r").split("\r")]
            self.assertRegex(filename, r"^TB_\d{11}_000000_\d{8}_\d{6}\.txt$")
            self.assertEqual(mimetype, "text/plain")
            self.assertEqual([r[0] for r in rows], ["01", "02", "03", "04"])
            self.assertEqual([len(r) for r in rows], [2, 44, 8, 2])
            self.assertEqual(rows[0], ["01", club.partner_id.ensure_vat()])
            self.assertEqual(rows[1][23], club.partner_id.ensure_vat())
            origin = warehouse.partner_id or club.partner_id
            self.assertEqual(rows[1][26], (origin.street or "")[:40])
            self.assertEqual(rows[2][1:5], ["123456", "1", "200", "T3A"])
            self.assertEqual(rows[-1], ["04", "1"])
            wizard = E["arba.cot.wizard"].with_context(
                active_model="stock.picking", active_ids=picking.ids,
            ).create({
                "datetime_out": args[0], "partner_id": club.partner_id.id,
                "patente_vehiculo": "ABC123", "tipo_recorrido": "U", "importe": 2000,
            })
            with self.assertRaisesRegex(UserError, "configure ARBA COT"):
                wizard.confirm()
            post.assert_not_called()
        print("COT_MEMORIA_OK", [r[0] for r in rows], "POST=0; clave vacía")

        exempt = E["account.tax"].search([
            ("company_id", "=", club.id), ("type_tax_use", "=", "sale"), ("amount", "=", 0),
        ], limit=1)
        self.assertTrue(exempt)
        fiscal = E["account.fiscal.position"].create({
            "name": "Posición ficticia 3a", "company_id": club.id,
        })
        exempt = exempt.copy({
            "name": "Exento ficticio 3a", "original_tax_ids": [Command.set(tax.ids)],
            "fiscal_position_ids": [Command.set(fiscal.ids)],
        })
        self.assertIn(tax, invoices.invoice_line_ids.tax_ids)
        invoices.fiscal_position_id = fiscal
        invoices.action_update_fpos_values()
        self.assertEqual(invoices.invoice_line_ids.tax_ids, exempt)
        print("FISCAL_POSITION_NATIVE_OK", tax.id, "->", exempt.id, "action_update_fpos_values")

        purchase = E["purchase.order"].create({
            "partner_id": customer.id, "company_id": club.id,
            "order_line": [Command.create({"product_id": product.id, "product_qty": 10, "price_unit": 100})],
        })
        purchase.button_confirm()
        first = purchase.picking_ids
        first.l10n_ar_delivery_guide_number = "00002-00000061"
        first.move_ids.write({"quantity": 6, "picked": True})
        first.with_context(skip_backorder=True).button_validate()
        second = purchase.picking_ids - first
        self.assertEqual(len(second), 1)
        second.l10n_ar_delivery_guide_number = "00002-00000062"
        second.move_ids.write({"quantity": 4, "picked": True})
        second.button_validate()
        self.assertEqual(purchase.picking_ids.mapped("state"), ["done", "done"])
        self.assertEqual(sorted(purchase.picking_ids.mapped("l10n_ar_delivery_guide_number")),
                         ["00002-00000061", "00002-00000062"])
        self.assertEqual(sorted(purchase.picking_ids.move_ids.mapped("quantity")), [4, 6])
        print("CMP04_OK", "10 = 6 + 4; remitos independientes")


try:
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(TestLocAr3a))
    assert result.wasSuccessful(), "Falló la validación 3a"
finally:
    env.cr.rollback()
    print("ROLLBACK: configuración y datos de prueba descartados")
