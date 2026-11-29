from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    hide_fiscal_data = fields.Boolean(string="Ocultar datos fiscales", default=False)
    hide_company_address = fields.Boolean(string="Ocultar dirección de la empresa", default=False)
