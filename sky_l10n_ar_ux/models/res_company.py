from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    agip_padron_type = fields.Selection(string="Tipo de padrón AGIP")
