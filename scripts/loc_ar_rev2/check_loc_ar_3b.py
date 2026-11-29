# ruff: noqa: F821
"""dw up sky_demo loc_ar_3; dw shell sky_demo loc_ar_3 < este archivo.

PDFs de aceptación con terceros ficticios; toda modificación de BD se revierte.
"""
import json
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

from odoo.addons.sky_report_layouts.tests.common import REPORTS, report_fixtures
from odoo.tools.pdf import PdfReader

assert env.cr.dbname == 'sky_demo__loc_ar_3'
assert env['ir.config_parameter'].sudo().get_param('database.is_neutralized') == 'true'
assert env['res.company']._get_environment_type() == 'homologation'
assert not env['res.company'].with_context(active_test=False).search_count([('arba_cot', '!=', False)])

try:
    with patch('requests.sessions.Session.request', side_effect=AssertionError('External network forbidden')):
        fixtures = report_fixtures(env)
        E = fixtures['env']
        E['ir.config_parameter'].sudo().set_param('report.url', 'http://127.0.0.1:8069')
        report = E['ir.actions.report']
        output = Path('/opt/odoo/custom/docs/loc_ar_rev2/loc_ar_3_reports')
        output.mkdir(parents=True, exist_ok=True)
        evidence = {}

        def render(name, action, record):
            html = report._render_qweb_html(action, record.ids)[0]
            pdf = report._render_qweb_pdf(action, record.ids)[0]
            assert pdf.startswith(b'%PDF'), name
            (output / f'{name}.pdf').write_bytes(pdf)
            pages = PdfReader(BytesIO(pdf)).pages
            assert pages, name
            text = '\n'.join(page.extract_text() for page in pages)
            if name == 'factura':
                assert '12345678901234' in text, 'CAE ausente en el PDF'
            if name == 'operaciones_paginado':
                assert len(pages) == 2, 'La grilla de 11 líneas debe ocupar dos hojas'
            evidence[name] = dict(action=action, bytes=len(pdf), pages=len(pages))
            print('PDF_OK', name, len(pdf), 'bytes', len(pages), 'páginas')
            return html.decode()

        for name, (action, key) in REPORTS.items():
            html = render('pedido' if name == 'presupuesto' else name, action, fixtures[key])
            if name == 'factura':
                assert '12345678901234' in html and 'alt="qr"' in html
                assert 'Cod. 01' in html
            if name == 'recepcion':
                assert '00002-00000061' in html and fixtures['purchase'].name in html
            if name == 'recibo':
                assert fixtures['payment'].create_uid.name in html

        quotation = fixtures['sale'].copy({'name': 'S00998'})
        assert quotation.state == 'draft'
        render('presupuesto', 'sale.action_report_saleorder', quotation)

        picking = fixtures['picking']
        picking.picking_type_id.write({
            'l10n_ar_voucher_print_mode': 'preprinted',
            'l10n_ar_delivery_report_view_id': E.ref('sky_report_layouts.preprinted_document').id,
            'l10n_ar_delivery_paperformat_id': E.ref('sky_report_layouts.paperformat_remito_preimpreso').id,
        })
        render('preimpreso_desde_entrega', 'stock.action_report_delivery', picking)
        # Eleven lines require two logical sheets, in the same geometry used for numbering.
        original = picking.move_line_ids[0]
        for _ in range(10):
            original.copy({'picking_id': picking.id, 'move_id': original.move_id.id, 'quantity': 2})
        render('operaciones_paginado', REPORTS['operaciones'][0], picking)
        picking.l10n_ar_delivery_guide_number = '00001-00000099,00001-00000100'
        # Native delivery action: original + duplicate, two sheets each.
        render('preimpreso_paginado', 'stock.action_report_delivery', picking)
        assert picking._l10n_ar_count_preprinted_sheets() == evidence['preimpreso_paginado']['pages'] // 2
        (output / 'index.json').write_text(json.dumps(evidence, indent=2, ensure_ascii=False) + '\n')
        print('REPORTS_OK', len(evidence))
finally:
    env.cr.rollback()
    print('ROLLBACK: descartados todos los datos y la configuración de prueba')
