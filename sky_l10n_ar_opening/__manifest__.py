{  # noqa: B018
    "name": "Saldos iniciales de cheques",
    "version": "19.0.1.0.0",
    "author": "Avanx",
    "license": "AGPL-3",
    "depends": ["l10n_latam_check_ux", "account_payment_pro", "l10n_ar_bank", "sky_account_menu"],
    "external_dependencies": {"python": ["openpyxl"]},
    "data": ["security/ir.model.access.csv", "views/opening_views.xml"],
    "installable": True,
}
