# Diseños de informes Sky

Port de los diseños v16 de referencia para Odoo 19. Los informes de factura y
venta conservan los totales y las leyendas de la localización. El QR y el CAE
proceden exclusivamente de l10n_ar_fiscal_ws; el módulo no emite comprobantes.

Para usar el diseño en la impresión nativa, elegir «preprinted_document» y el
formato «Remito Preimpreso A4» en el tipo de operación. El formato A4 sin márgenes participa tanto en el conteo
de hojas como en la impresión gracias a l10n_ar_preprinted_template.

Las opciones de empresa están en Configuración de informes. Son falsas por
defecto y afectan a la cabecera de facturas argentinas y recibos argentinos.
El remito de recepción exige una transferencia entrante.

Adaptaciones de campos y evidencia: docs/loc_ar_rev2/loc_ar_3_validation.md, §3b.
