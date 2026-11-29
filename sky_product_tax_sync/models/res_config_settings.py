from odoo import fields, models
from odoo.exceptions import AccessError


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    sky_tax_sync_enabled = fields.Boolean(
        string="Replicar impuestos", config_parameter="sky_product_tax_sync.enabled", default=False,
    )
    sky_tax_sync_reference_company_id = fields.Many2one(
        "res.company", string="Empresa de referencia",
        config_parameter="sky_product_tax_sync.reference_company_id",
        default=lambda self: self.env["res.company"].browse(2).exists(),
    )

    def action_sky_sync_all_taxes(self):
        self.ensure_one()
        if not self.env.is_admin():
            raise AccessError(self.env._("Solo un administrador puede configurar la réplica."))
        config = self.env["ir.config_parameter"].sudo()
        config.set_param("sky_product_tax_sync.enabled", self.sky_tax_sync_enabled)
        config.set_param("sky_product_tax_sync.reference_company_id", self.sky_tax_sync_reference_company_id.id)
        products = self.env["product.template"].with_context(active_test=False).search([("company_id", "=", False)])
        return products.action_sky_sync_taxes()
