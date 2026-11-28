# loc_ar_fix1 — verificación automática

Sandbox exclusivo: `sky_demo__loc_ar_fix1`. No se ejecutó el instalador contra el servidor.

## Cambios

- GEN-03: caracteres recuperados por palabra y contexto en los catálogos de `account_financial_report`. En las entradas obsoletas, `Age ≤ …` se contrastó con el POT vigente y se recuperó la sangría, no signos de interrogación españoles.
- `l10n_ar_fiscal_ws_reports/i18n/l10n_ar_fiscal_ws_reports.pot` se exportó con `odoo.tools.translate.trans_export` desde el módulo instalado; `es.po` cubre todos sus términos, incluidos textos de ayuda, selecciones y mensajes Python.
- Nombres de menús centralizados en `MENU_NAMES`; se oculta el duplicado de conciliación en cada carga. Se declaran dependencias explícitas para los menús y el campo AGIP heredados.
- Regla global de IVA por compañías activas y etiqueta «Tipo de padrón AGIP» en `sky_l10n_ar_ux` 19.0.1.1.0.
- `muk_web_chatter` 19.0.1.4.13 es copia exacta de `muk-it/odoo-modules@1b1d522b2b6bc3d1cc5c7c12f6efc5a162b83305`, clonado fuera del repositorio. No se modificaron otros módulos MuK.
- `sky_product_ux` 19.0.1.0.0 reordena las vistas existentes sin cambiar sus referencias; la función en datos se ejecuta en cada actualización. `modules.json` contiene 33 módulos.

## Traducciones en el sandbox y en el servidor

`bin/dw:update_modules` no pasa `--i18n-overwrite`. Tras `dw update`, se utilizó su equivalente ORM, cuya firma se verificó en `sources/19.0/odoo/odoo/addons/base/models/ir_module.py`:

```bash
dw shell sky_demo loc_ar_fix1 <<'PY'
modules = env['ir.module.module'].search([
    ('name', 'in', ['account_financial_report', 'l10n_ar_fiscal_ws_reports']),
])
modules._update_translations(filter_lang='es_AR', overwrite=True)
env.cr.commit()
PY
```

Para el servidor se añadió `--i18n-overwrite` a la línea `-i … -u …` de `scripts/loc_ar_rev2/install_or_update.sh`; la opción existe en `sources/19.0/odoo/odoo/tools/config.py:414`. Avisar a Fernando: sobrescribe las traducciones manuales de todos los módulos actualizados.

## Resultados (2026-11-28)

- `dw update sky_demo loc_ar_fix1 -m account_financial_report l10n_ar_fiscal_ws_reports muk_web_chatter sky_l10n_ar_ux sky_account_menu sky_product_ux`: rc=0. La primera carga de `sky_product_ux` se completó con `dw test … --install -q`: rc=0, 1 test del módulo nuevo.
- `dw update sky_demo loc_ar_fix1 -m account_financial_report l10n_ar_fiscal_ws_reports muk_web_chatter sky_l10n_ar_ux sky_account_menu sale purchase sky_product_ux`: rc=0. Incluye la regresión tras volver a cargar Ventas y Compras. Hay avisos heredados de otros módulos, incluido docutils al procesar una descripción, sin fallo de actualización.
- `dw test sky_demo loc_ar_fix1 -m sky_l10n_ar_ux sky_account_menu sky_product_ux -q`: rc=0, **16 tests, 0 fallos y 0 errores**. Log: `runtime/sky_demo/logs/test-loc_ar_fix1-20261128-232452.log` (ruta del workspace).
- Comprobación ORM posterior: **0** traducciones con `??` en **200 campos**, **56 vistas** y **18 selecciones** de `account_financial_report` en `es_AR`. Se comprobaron también las etiquetas del Libro IVA, sus estados y los tipos de comprobante en los tests.
- Los dos catálogos conservan `list,kanban,form,activity` y las referencias originales a sus vistas después de actualizar `sale` y `purchase`.
- `modules.json`: **33/33** módulos instalados. Esto comprueba el estado del sandbox, no sustituye el ensayo del instalador en `deploy_rehearsal`.
- MuK en BD: `19.0.1.4.13`; comparación de todos los archivos de su directorio contra el checkout fijado: sin diferencias, excluyendo únicamente `__pycache__` generado.
- Validación estática de traducciones: **128/128** términos del POT cubiertos, ningún `msgstr` vacío (salvo cabecera multilínea), marcadores `%s` conservados; cero `??` en `es.po` y `es_AR.po` de `account_financial_report`.
- `bash -n scripts/loc_ar_rev2/install_or_update.sh`: rc=0.
- Neutralización comprobada: `database.is_neutralized=true`, ARCA `homologation`, sin crons de negocio activos (se exceptúa autovacuum) y sin servidores de correo entrante/saliente activos. No se consultó la clave privada.

## Lint

`dw lint sky_demo loc_ar_fix1` revisa también los archivos vendorizados. Su única observación pendiente es B018 en `muk_web_chatter/__manifest__.py:1`: el diccionario del manifest es el formato de Odoo y se conserva el archivo exacto de upstream. No se añade un `noqa` local al proveedor. Los siete hooks pasan sobre todos los archivos propios cambiados. El hook de espacios normalizó los espacios finales del archivo de parche.

## Revisión pendiente

Según §6 de la spec, Claude debe verificar en navegador los criterios 1–6 (incluido el chatter en factura, pago y Libro IVA), y ensayar el instalador en `deploy_rehearsal` para el criterio 8. Esta implementación no equivale a esa revisión funcional.
