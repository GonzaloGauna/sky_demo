"""Contrato COT opcional: se ejecuta cuando está instalada la localización AR."""
from unittest.mock import patch

from odoo import Command, fields
from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestCotFile(TransactionCase):
    def test_file_in_memory_without_credentials(self):
        if "arba_cot" not in self.env["res.company"]._fields:
            self.skipTest("Requiere l10n_ar_stock_ux instalado")
        company = self.env.company
        self.assertFalse(company.arba_cot)
        partner = self.env["res.partner"].create({
            "name": "Empresa ficticia COT", "country_id": self.env.ref("base.ar").id,
            "state_id": self.env.ref("base.state_ar_b").id, "street": "Calle ficticia 123",
            "city": "La Plata", "zip": "1900", "vat": "30714295698",
            "l10n_latam_identification_type_id": self.env.ref("l10n_ar.it_cuit").id,
            "l10n_ar_afip_responsibility_type_id": self.env.ref("l10n_ar.res_IVARI").id,
        })
        company.partner_id.write({
            "country_id": partner.country_id.id, "state_id": partner.state_id.id,
            "street": partner.street, "city": partner.city, "zip": partner.zip,
            "vat": partner.vat, "l10n_latam_identification_type_id": partner.l10n_latam_identification_type_id.id,
        })
        product = self.env["product.product"].create({
            "name": "Producto ficticio COT", "type": "consu", "arba_code": "123456", "default_code": "T3A",
        })
        product.uom_id.arba_code = "1"
        picking_type = self.env["stock.picking.type"].create({
            "name": "Remito ficticio COT", "sequence_code": "TCOT", "code": "outgoing",
            "company_id": company.id,
        })
        picking = self.env["stock.picking"].create({
            "picking_type_id": picking_type.id, "partner_id": partner.id,
            "location_id": self.env.ref("stock.stock_location_stock").id,
            "location_dest_id": self.env.ref("stock.stock_location_customers").id,
            "l10n_ar_delivery_guide_number": "00001-00000001",
            "l10n_ar_cai_data": {"document_type_id": self.env.ref("l10n_ar.dc_r_r").id},
            "move_ids": [Command.create({"product_id": product.id, "product_uom_qty": 2})],
        })
        args = (fields.Datetime.now(), "U", company.partner_id, "ABC123", False, "0", 2000)
        with patch("requests.post", side_effect=AssertionError("Red COT prohibida")) as post:
            filename, content, mimetype = picking._get_arba_file_data(*args)
            rows = [row.split("|") for row in content.rstrip("\r").split("\r")]
            self.assertRegex(filename, r"^TB_\d{11}_000000_\d{8}_\d{6}\.txt$")
            self.assertEqual(mimetype, "text/plain")
            self.assertEqual([row[0] for row in rows], ["01", "02", "03", "04"])
            self.assertEqual([len(row) for row in rows], [2, 44, 8, 2])
            self.assertEqual(rows[0], ["01", company.partner_id.ensure_vat()])
            self.assertEqual(rows[2][1:5], ["123456", "1", "200", "T3A"])
            self.assertEqual(rows[-1], ["04", "1"])
            wizard = self.env["arba.cot.wizard"].with_context(
                active_model="stock.picking", active_ids=picking.ids,
            ).create({
                "datetime_out": args[0], "partner_id": company.partner_id.id,
                "patente_vehiculo": "ABC123", "tipo_recorrido": "U", "importe": 2000,
            })
            with self.assertRaisesRegex(UserError, "configure ARBA COT"):
                wizard.confirm()
            post.assert_not_called()
        self.assertFalse(company.arba_cot)
