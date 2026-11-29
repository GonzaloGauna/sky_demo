from unittest.mock import patch

from odoo import Command
from odoo.exceptions import AccessError, UserError
from odoo.tests import tagged
from odoo.tests.common import new_test_user
from odoo.addons.account.tests.common import AccountTestInvoicingCommon

from .common import REPORTS, report_fixtures


@tagged('post_install', '-at_install')
class TestReportLayouts(AccountTestInvoicingCommon):
    @classmethod
    def get_default_groups(cls):
        return super().get_default_groups() | cls.env.ref('sales_team.group_sale_manager')

    @classmethod
    @AccountTestInvoicingCommon.setup_chart_template('ar_ri')
    def setUpClass(cls):
        super().setUpClass()
        company = cls.company_data['company']
        company.write({'name': 'Club FICTICIO 3b', 'l10n_ar_gross_income_type': 'local',
                       'l10n_ar_gross_income_number': 'IIBB-EMPRESA-3B'})
        company.partner_id.write({'name': company.name, 'vat': '30000000015',
                                 'street': 'DOMICILIO-EMPRESA-3B',
                                 'l10n_latam_identification_type_id': cls.env.ref('l10n_ar.it_cuit').id,
                                 'l10n_ar_afip_responsibility_type_id': cls.env.ref('l10n_ar.res_IVARI').id})
        cls.fixtures = report_fixtures(cls.env, company=company)
        cls.report = cls.fixtures['env']['ir.actions.report']

    def html(self, action, record):
        with patch('requests.sessions.Session.request', side_effect=AssertionError('External network forbidden')):
            return self.report._render_qweb_html(action, record.ids)[0].decode()

    def test_all_reports(self):
        for name, (action, record) in REPORTS.items():
            with self.subTest(report=name):
                html = self.html(action, self.fixtures[record])
                self.assertIn('Material FICTICIO', html) if name not in ('factura', 'presupuesto', 'recibo') else self.assertTrue(html)

    def test_invoice_authorization_and_columns(self):
        html = self.html('account.account_invoices', self.fixtures['invoice'])
        for text in ('12345678901234', 'qr', 'Cod. 01', 'Disc 1', 'Disc 2', 'Disc 3', 'SKY-3B'):
            self.assertIn(text, html)
        self.assertTrue(self.fixtures['invoice'].l10n_ar_fiscal_qr_code)

    def test_company_options_invoice_and_receipt(self):
        club = self.fixtures['club']
        # Distinct sentinels cannot be confused with customer or QR data.
        club.partner_id.street = 'DOMICILIO-EMPRESA-3B'
        club.l10n_ar_gross_income_number = 'IIBB-EMPRESA-3B'
        for action, key in (REPORTS['factura'], REPORTS['recibo']):
            with self.subTest(report=key):
                club.write({'hide_fiscal_data': False, 'hide_company_address': False})
                visible = self.html(action, self.fixtures[key])
                self.assertIn('DOMICILIO-EMPRESA-3B', visible)
                self.assertIn('IIBB-EMPRESA-3B', visible)
                club.write({'hide_fiscal_data': True, 'hide_company_address': True})
                hidden = self.html(action, self.fixtures[key])
                self.assertNotIn('DOMICILIO-EMPRESA-3B', hidden)
                self.assertNotIn('IIBB-EMPRESA-3B', hidden)
                self.assertNotIn(club.partner_id.l10n_ar_formatted_vat, hidden)

    def test_receipt_creator_and_incoming_reference(self):
        self.assertIn(self.fixtures['payment'].create_uid.name,
                      self.html(*('account.action_report_payment_receipt', self.fixtures['payment'])))
        html = self.html('sky_report_layouts.action_reception_report', self.fixtures['receipt'])
        for text in ('00002-00000061', '30000000007', self.fixtures['purchase'].name, 'Firma de quien recibe', 'LOTE-FICTICIO-3B'):
            self.assertIn(text, html)
        with self.assertRaises(UserError):
            self.fixtures['picking']._sky_check_receipt_report()

    def test_sales_vat_included_and_excluded(self):
        sale = self.fixtures['sale']
        html = self.html('sale.action_report_saleorder', sale)
        self.assertIn('Disc 1', html)
        self.assertIn('Disc 2', html)
        self.assertIn('Disc 3', html)
        self.assertIn('SKY-3B', html)
        self.assertAlmostEqual(sale.order_line.report_price_subtotal, 1900)
        self.fixtures['partner'].l10n_ar_afip_responsibility_type_id = sale.env.ref('l10n_ar.res_CF')
        self.assertFalse(sale.vat_discriminated)
        self.assertAlmostEqual(sale.order_line.report_price_subtotal, 2299)
        html = self.html('sale.action_report_saleorder', sale)
        self.assertNotIn('name="th_taxes"', html)

    def test_preprinted_routing_and_pagination(self):
        picking = self.fixtures['picking']
        picking.picking_type_id.write({
            'l10n_ar_voucher_print_mode': 'preprinted',
            'l10n_ar_delivery_report_view_id': picking.env.ref('sky_report_layouts.preprinted_document').id,
            'l10n_ar_delivery_paperformat_id': picking.env.ref('sky_report_layouts.paperformat_remito_preimpreso').id,
        })
        self.assertEqual(picking._get_name_delivery_report('stock.report_delivery_document'),
                         'sky_report_layouts.preprinted_document')
        self.assertEqual(picking._l10n_ar_preprinted_paperformat(),
                         picking.env.ref('sky_report_layouts.paperformat_remito_preimpreso'))
        first = picking.move_line_ids[0]
        for _ in range(10):
            first.copy({'picking_id': picking.id, 'move_id': first.move_id.id, 'quantity': 2})
        self.assertEqual([len(page) for page in picking._sky_report_line_pages()], [10, 1])
        picking.l10n_ar_delivery_guide_number = '00001-00000099,00001-00000100'
        html = self.html('stock.action_report_delivery', picking)
        self.assertEqual(html.count('00001-00000099'), 2)
        self.assertEqual(html.count('00001-00000100'), 2)
        self.assertEqual(html.count('SKY-3B'), 22)  # 11 lines, original + duplicate
        html = self.html('sky_report_layouts.action_report_stock_picking_pick', picking)
        self.assertEqual(html.count('Preparación de pedido:'), 2)

    def test_stock_user_reads_report_type_without_write_access(self):
        E = self.fixtures['env']
        reader = new_test_user(
            E, login='sky_report_stock_reader', groups='stock.group_stock_user',
            company_id=E.company.id, company_ids=[Command.set(E.company.ids)],
        )
        typology = self.fixtures['sale'].type_id.with_user(reader)
        self.assertEqual(typology.name, 'Prueba FICTICIA 3b')
        with self.assertRaises(AccessError):
            typology.write({'name': 'No debe guardarse'})
        with patch('requests.sessions.Session.request', side_effect=AssertionError('External network forbidden')):
            html = self.report.with_user(reader)._render_qweb_html(
                'sale.action_report_saleorder', self.fixtures['sale'].ids,
            )[0].decode()
        self.assertIn('SKY-3B', html)
