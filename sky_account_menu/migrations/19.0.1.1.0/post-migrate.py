def migrate(cr, version):
    from odoo import SUPERUSER_ID, api

    api.Environment(cr, SUPERUSER_ID, {})["ir.ui.menu"]._sky_apply_menu_names()
