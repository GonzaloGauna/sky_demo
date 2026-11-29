# ruff: noqa: B018
{
    "name": "Diseños de informes Sky",
    "version": "19.0.1.0.0",
    "category": "Localization/Argentina",
    "summary": "Facturas, ventas, compras, remitos y recibos",
    "author": "Avanx",
    "license": "AGPL-3",
    "depends": [
        "l10n_ar_fiscal_ws", "l10n_ar_sale_order_type", "l10n_ar_purchase_stock",
        "l10n_ar_preprinted_template", "l10n_ar_payment_bundle", "stock_delivery",
    ],
    "data": [
        "security/ir.model.access.csv",
        "reports/paperformat.xml",
        "views/res_company.xml",
        "reports/headers.xml",
        "reports/invoice.xml",
        "reports/sale.xml",
        "reports/purchase.xml",
        "reports/preprinted.xml",
        "reports/operations.xml",
        "reports/sale_picking.xml",
        "reports/receipt.xml",
        "reports/delivery.xml",
        "reports/reception.xml",
    ],
    "installable": True,
}
