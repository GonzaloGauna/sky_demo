import logging
from collections import defaultdict

from odoo import Command, api, models
from odoo.tools import float_compare, split_every

_logger = logging.getLogger(__name__)
_TAX_FIELDS = ("taxes_id", "supplier_taxes_id")


class ProductTemplate(models.Model):
    _inherit = "product.template"

    @api.model_create_multi
    def create(self, vals_list):
        # Native account.create also writes defaults for other companies.
        products = super(ProductTemplate, self.with_context(sky_skip_tax_sync=True)).create(vals_list)
        products = products.with_env(self.env)
        if not self.env.context.get("sky_skip_tax_sync"):
            products._sky_sync_taxes()
        return products

    def write(self, vals):
        result = super().write(vals)
        if not self.env.context.get("sky_skip_tax_sync") and set(vals).intersection(_TAX_FIELDS):
            self._sky_sync_taxes()
        return result

    def _sky_sync_taxes(self):
        stats = {"products": 0, "taxes": 0, "warnings": 0}
        config = self.env["ir.config_parameter"].sudo()
        if config.get_param("sky_product_tax_sync.enabled", "False") != "True":
            return stats
        reference_id = int(config.get_param("sky_product_tax_sync.reference_company_id", "2") or 0)
        reference = self.env["res.company"].sudo().browse(reference_id).exists()
        if not reference or not reference.active:
            return stats
        self.check_access("write")
        # Only shared products and their tax links are elevated, as in account.create.
        products = self.filtered(lambda product: not product.company_id).sudo()
        companies = self.env["res.company"].sudo().search([
            ("active", "=", True), ("id", "!=", reference.id), ("account_fiscal_country_id.code", "=", "AR"),
        ])
        taxes = self.env["account.tax"].sudo().search([("active", "=", True), ("company_id", "in", companies.ids)])
        index = defaultdict(list)
        for tax in taxes:
            index[(tax.company_id.id, self._sky_tax_key(tax))].append(tax)
        for batch_ids in split_every(500, products.ids):
            batch = products.browse(batch_ids)
            for product in batch:
                stats["products"] += 1
                values = {}
                for field_name in _TAX_FIELDS:
                    current = product[field_name]
                    source = current.filtered(lambda tax: tax.company_id == reference)
                    commands = []
                    for company in companies:
                        mapped = self.env["account.tax"].sudo()
                        missing = []
                        for tax in source:
                            candidates = [candidate for candidate in index[(company.id, self._sky_tax_key(tax))]
                                          if float_compare(candidate.amount, tax.amount, precision_digits=4) == 0]
                            candidates.sort(key=lambda candidate: (candidate.name != tax.name, candidate.sequence, candidate.id))
                            if candidates:
                                mapped |= candidates[0]
                            else:
                                missing.append(tax)
                        if missing:
                            for tax in missing:
                                message = self.env._(
                                    "No se replicó el impuesto %(tax)s en %(company)s: no hay equivalente. Se conservan los impuestos existentes.",
                                    tax=tax.display_name, company=company.display_name,
                                )
                                product.message_post(body=message, subtype_xmlid="mail.mt_note")
                                _logger.warning("%s: %s", product.display_name, message)
                                stats["warnings"] += 1
                            continue
                        previous = current.filtered(lambda tax, company=company: tax.company_id == company)
                        commands.extend(Command.unlink(tax.id) for tax in previous - mapped)
                        commands.extend(Command.link(tax.id) for tax in mapped - previous)
                        stats["taxes"] += len(mapped - previous)
                    if commands:
                        values[field_name] = commands
                if values:
                    product.with_context(sky_skip_tax_sync=True).write(values)
        return stats

    @api.model
    def _sky_tax_key(self, tax):
        group = tax.tax_group_id
        codes = (group.l10n_ar_vat_afip_code, group.l10n_ar_tribute_afip_code)
        return (tax.type_tax_use, tax.amount_type, tax.price_include, codes if any(codes) else group.name)

    def action_sky_sync_taxes(self):
        stats = self._sky_sync_taxes()
        return {
            "type": "ir.actions.client", "tag": "display_notification",
            "params": {"title": self.env._("Réplica de impuestos"), "type": "info", "sticky": True,
                       "message": self.env._("Productos: %(products)s · Impuestos añadidos: %(taxes)s · Avisos: %(warnings)s", **stats)},
        }
