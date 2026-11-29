"""Synthetic fixtures shared by tests and the rollback-only PDF sample script."""
from odoo import Command, fields


def report_fixtures(env, company=None):
    club = company or env['res.company'].browse(2).exists()
    assert club and club.country_code == 'AR', 'These acceptance fixtures require the club sandbox'
    lang = 'es_AR' if env['res.lang'].search_count([('code', '=', 'es_AR'), ('active', '=', True)]) else 'en_US'
    env = env(context=dict(env.context, allowed_company_ids=club.ids, tracking_disable=True, lang=lang))
    club = env.company
    # Explicit layout makes custom_header/custom_footer work independently of dump settings.
    club.external_report_layout_id = env.ref('web.external_layout_standard')
    club.hide_fiscal_data = False
    club.hide_company_address = False
    partner = env['res.partner'].create({
        'name': 'Cliente y proveedor FICTICIO 3b', 'country_id': env.ref('base.ar').id,
        'street': 'Calle Ficticia 123', 'city': 'La Plata', 'zip': '1900',
        'vat': '30000000007', 'l10n_latam_identification_type_id': env.ref('l10n_ar.it_cuit').id,
        'l10n_ar_afip_responsibility_type_id': env.ref('l10n_ar.res_IVARI').id,
    })
    tax = env['account.tax'].search([('company_id', '=', club.id), ('amount', '=', 21), ('type_tax_use', '=', 'sale')], limit=1)
    product = env['product.product'].create({
        'name': 'Material FICTICIO de prueba 3b', 'default_code': 'SKY-3B',
        'type': 'consu', 'invoice_policy': 'order', 'taxes_id': [Command.set(tax.ids)],
    })
    warehouse = env['stock.warehouse'].search([('company_id', '=', club.id)], limit=1)
    operation = warehouse.out_type_id
    operation.write({
        'l10n_ar_document_type_id': env.ref('l10n_ar.dc_r_r').id,
        'l10n_ar_delivery_sequence_prefix': '00001', 'auto_assign_delivery_guide': False,
        'l10n_ar_cai_authorization_code': '12345678901234',
        'l10n_ar_cai_expiration_date': '2030-12-31',
        'l10n_ar_sequence_number_start': '00000001', 'l10n_ar_sequence_number_end': '99999999',
        'l10n_ar_copies': 'duplicado', 'l10n_ar_voucher_print_mode': 'autoprinted',
    })
    journal = env['account.journal'].search([('company_id', '=', club.id), ('type', '=', 'sale'), ('l10n_ar_afip_pos_system', '=', 'II_IM')], limit=1)
    journal = journal.copy({'name': 'Diario FICTICIO 3b', 'code': 'T3B',
                            'l10n_ar_afip_pos_system': 'RLI_RLM', 'l10n_ar_afip_pos_number': 99})
    typology = env['sale.order.type'].create({
        'name': 'Prueba FICTICIA 3b', 'company_id': club.id, 'warehouse_id': warehouse.id,
        'journal_id': journal.id,
    })
    sale = env['sale.order'].create({
        'name': 'S00999', 'partner_id': partner.id, 'type_id': typology.id,
        'order_line': [Command.create({'product_id': product.id, 'product_uom_qty': 2, 'price_unit': 1000, 'discount': 5})],
    })
    sale.action_confirm()
    picking = sale.picking_ids
    picking.move_ids.write({'quantity': 2, 'picked': True})
    picking.button_validate()
    picking.l10n_ar_delivery_guide_number = '00001-00000099'
    invoice = sale._create_invoices()
    invoice.write({
        'invoice_date': fields.Date.today(), 'l10n_latam_document_number': '00001-00000999',
        'l10n_ar_fiscal_auth_mode': 'CAE', 'l10n_ar_fiscal_auth_code': '12345678901234',
        'l10n_ar_fiscal_auth_code_due': '2030-12-31',
    })
    purchase = env['purchase.order'].create({
        'name': 'P00999', 'partner_id': partner.id,
        'order_line': [Command.create({'product_id': product.id, 'product_qty': 6, 'price_unit': 100})],
    })
    purchase.button_confirm()
    receipt = purchase.picking_ids
    receipt.l10n_ar_delivery_guide_number = '00002-00000061'
    receipt.move_ids.write({'quantity': 6, 'picked': True})
    receipt.button_validate()
    receipt.move_line_ids.write({'lot_name': 'LOTE-FICTICIO-3B'})
    bank = env['account.journal'].search([('company_id', '=', club.id), ('type', '=', 'cash')], limit=1)
    payment = env['account.payment'].create({
        'partner_id': partner.id, 'company_id': club.id, 'journal_id': bank.id,
        'payment_type': 'inbound', 'partner_type': 'customer', 'amount': 2420,
        'memo': 'Recibo FICTICIO 3b',
    })
    return dict(env=env, club=club, partner=partner, product=product, sale=sale,
                picking=picking, invoice=invoice, purchase=purchase, receipt=receipt, payment=payment)


REPORTS = {
    'factura': ('account.account_invoices', 'invoice'),
    'presupuesto': ('sale.action_report_saleorder', 'sale'),
    'remito': ('stock.action_report_delivery', 'picking'),
    'preimpreso': ('sky_report_layouts.action_remito_preimpreso', 'picking'),
    'operaciones': ('sky_report_layouts.action_report_stock_picking_pick', 'picking'),
    'albaran_venta': ('sky_report_layouts.action_report_sale_stock_picking_pick', 'picking'),
    'compra': ('sky_report_layouts.action_report_purchase_order_landscape', 'purchase'),
    'recibo': ('account.action_report_payment_receipt', 'payment'),
    'recepcion': ('sky_report_layouts.action_reception_report', 'receipt'),
}
