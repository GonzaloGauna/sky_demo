# Fase 3: validación

## 3a · Módulos ADHOC/OCA (2026-11-29)

Continuación desde `9461892`, rama `task/loc_ar_3`, base `40e8671`.
Alcance exclusivo: criterios 1–5, 20 (#16), 21 (CMP-04) y regresión de 3a del 22.
No se iniciaron 3b, 3c ni 3d. La spec completa conserva estado lista.
Aplicadas las skills odoo-implement, odoo-sandbox, odoo-version-notes y odoo-debug.

### Orígenes y vendorización

| Origen | Commit completo | Módulos |
|---|---|---|
| ingadhoc/argentina-sale, 19.0 | `6fe101f4d0bb11b3729a497286b897e6f5f37904` | l10n_ar_sale, l10n_ar_sale_order_type, l10n_ar_stock_ux, l10n_ar_stock_preprinted |
| ingadhoc/stock, 19.0 | `41d5c74bdd1067a78d8c724b8b9ecfa6cc0ae65c` | stock_declared_value |
| OCA/stock-logistics-workflow, 19.0 | `3057a917c4e573991294846da6edc82a128a505b` | stock_picking_invoice_link |

Se reutilizaron los clones fijados de la ejecución anterior en
`/tmp/sky-loc-ar-3-argentina-sale` y `/tmp/sky-loc-ar-3-stock`; OCA procede del
checkout local limpio en `shared/19.0/oca/stock-logistics-workflow`.
Los commits `2c827f2`, `3a5e2f6` y `5d43b73` contienen las copias y el lock.
`diff -rq --exclude=__pycache__` contra los seis orígenes: **6/6 sin diferencias**.
No se altera `local_changes.patch` ni ningún fixture upstream.
La plantilla opcional `l10n_ar_preprinted_template` se evalúa en 3b.

`modules.json` pasa de 57 a **63 nombres únicos**, commit `4cf959e`.
La instalación resuelve la cadena de dependencias completa sin vendorizar nada más.
`verify_install.py` no necesita cambios: calcula el total desde modules.json.

### Instalación y seguridad

```bash
dw test sky_demo loc_ar_3 -m stock_declared_value stock_picking_invoice_link l10n_ar_sale l10n_ar_sale_order_type l10n_ar_stock_ux l10n_ar_stock_preprinted --install -q
dw update sky_demo loc_ar_3 -m stock_declared_value stock_picking_invoice_link l10n_ar_sale l10n_ar_sale_order_type l10n_ar_stock_ux l10n_ar_stock_preprinted
```

La instalación deja los seis en `installed`; su suite detecta incidencias descritas abajo.
Update posterior **rc=0**, sin ERROR/CRITICAL; warnings preexistentes de hotel y
restricción NOT NULL de `product.template.num_person`.
Auditoría por ORM con rollback: **LOC_AR_REV2_OK: 63/63**, neutralized=true,
ARCA homologation, COT vacío en todas las empresas, solo `base.autovacuum_job`
activo, correo/fetchmail activos=0 y tickets fiscales=0.
No operaciones sobre base/producción, ni push, ni credenciales COT persistidas.

Los bloqueos históricos de §7 quedaron resueltos por Gonzalo/Claude: se conserva
el fixture upstream ficticio con POST mockeado y se valida el TXT en memoria.
No se desarrolla descarga ni se cambia el asistente.

### Prueba reproducible del club, con rollback

```bash
dw up sky_demo loc_ar_3
dw shell sky_demo loc_ar_3 < projects/avanx/sky_demo/worktrees/loc_ar_3/scripts/loc_ar_rev2/check_loc_ar_3a.py
```

El guion tiene un unittest propio con aserciones para todos los flujos y un
`finally: env.cr.rollback()`. Usa la empresa 2 con sus datos de CUIT/domicilio;
cliente, producto, tipo Alquileres, CAI y remitos de recepción son ficticios y
transitorios. La factura queda en borrador, en el diario preimpreso 59, sin ARCA.

- **2 · VTA-04/INV-02:** pedido de 2 unidades confirmado y entregado. Validar asigna
  `00001-00000001` del documento R. La vista lista nativa de transferencias incluye
  número de remito, cliente y fecha; no se crea otro menú. Activar la columna
  opcional «Delivery Guide No.» si está oculta.
- **Talonario:** el README anuncia creación automática, pero el código la hace al
  configurar documento/prefijo en el tipo de operación (`_ensure_l10n_ar_stock_sequence`).
  El test configura el tipo de salida del almacén del club; obtiene secuencia sin
  código propio ni datos noupdate. Se revierte toda la configuración.
- **3 · Copias:** tipo en duplicado, HTML con ORIGINAL y DUPLICADO, PDF válido
  de **2 páginas y 21.160 bytes**. Render final sin aviso de conexión local.
  Se utiliza autoimpreso R con CAI ficticio dentro de la transacción; la numeración
  preimpresa está cubierta por los tests upstream. Las leyendas no se imprimen en
  la cabecera preimpresa porque ya vienen en el papel.
- **4 · COT:** `_get_arba_file_data` devuelve nombre TB, contenido y text/plain;
  registros 01/02/03/04 con 2/44/8/2 campos, separados por `|` y terminados en CR.
  Comprueba CUIT, domicilio de origen, código de producto y unidad, cantidad 200
  (2 unidades ×100) y footer 04|1. Estructura contrastada con el helper upstream
  y el identificador de sus fixtures de respuesta; no existe un golden TXT upstream.
  La confirmación del asistente sin clave levanta UserError de credenciales y el
  mock de requests.post exige **0 llamadas**. No se descarga, adjunta ni envía TXT.
- **5 · #23/#24:** 2.000 neto y 2.420 con IVA 21%; responsable inscripto discrimina
  y consumidor final muestra subtotal con IVA mediante report_price_subtotal.
  Alquileres entrega factura del diario 59 y documento A (código 1). El tipo
  configura diario; el documento se deriva de ese diario y la responsabilidad,
  según upstream, sin añadir campos propios.
- **20 · #16:** factura borrador con IVA 21%, posición fiscal de prueba que lo
  reemplaza por exento. **Odoo 19 ofrece acción explícita nativa**
  `action_update_fpos_values()`; tras ejecutarla la línea toma el impuesto destino.
  No se afirma recálculo automático por simple write: `_compute_tax_ids` depende
  de producto/unidad en esta versión. Se descarta el addon solicitado, ya que el
  flujo nativo cubre la operación. La API 19 usa tax_ids many2many y
  account.tax.original_tax_ids; no usa tax_src_id/tax_dest_id de versiones previas.
- **21 · CMP-04:** compra de 10, primera recepción de 6 con remito
  `00002-00000061`, backorder de 4 con `00002-00000062`. Ambas terminan done y
  conservan sus propios números; sin desarrollo funcional adicional.

Primeros intentos del guion corrigieron solo fixtures propios (XML ID fiscal,
precio explícito para aislar cambio de moneda y API de posición fiscal).
Un intento coincidió con dw test actualizando tablas y sufrió deadlock: se
repite secuencialmente. El primer PDF en shell sin servidor generó un aviso
ConnectionRefusedError de recursos locales; se repite tras dw up de esta tarea.

### Tests propios y regresión

Se añade `sky_stock_ux/tests/test_cot_file.py`: prueba de contrato del TXT y
confirmación sin clave con POST mockeado. No modifica dependencias funcionales;
se omite si l10n_ar_stock_ux no está instalado. En esta tarea sí se ejecuta.
Sin modelos nuevos, ACL ni cambios de datos/estructura del addon.

Primera suite de terceros en el dump: **87 tests, 2 fallos, 3 errores**, rc=1,
log `test-loc_ar_3-20261129-151510.log`:

- stock_declared_value, test_pricelist_price_in_move_uom: precio convertido
  por tipo de cambio del sandbox (3.840.000 frente a 2.400).
- l10n_ar_sale, tests 05 y 08 de percepciones: pedido bloqueado en la configuración
  del dump; edición de línea/precio prohibida.
- l10n_ar_stock_ux, dos tests de lotes/despachos: usan stock_location_stock de otra
  empresa que la de su picking.
- Además, aviso de esquema por num_person NULL preexistente y lecturas de archivos
  del filestore ausentes en la copia. No se alteran esos datos del cliente.

Primera regresión de cinco sky_*: 21 tests; el test COT pasa y el test de
traducciones detecta 56 subtests con textos dañados heredados del dump.
Se reaplican exclusivamente los archivos existentes es_AR de
account_financial_report y l10n_ar_fiscal_ws_reports mediante
`_update_translations(filter_lang="es_AR", overwrite=True)` en la BD de tarea,
equivalente a la opción --i18n-overwrite del instalador. Sin cambios de código.
Repetición: **21 tests, 0 fallos, 0 errores**, rc=0, log
`test-loc_ar_3-20261129-153000.log`. Incluye el nuevo test del asistente COT.

Comprobación final del shell (rc=0), con URL interna del informe temporal y rollback:

```text
REMITO_OK 00001-00000001 cliente y fecha en lista
COPIAS_PDF_OK 21160 bytes; ORIGINAL y DUPLICADO
VENTA_OK 2000.0 2420.0 diario 59 documento A
COT_MEMORIA_OK [01, 02, 03, 04] POST=0; clave vacía
FISCAL_POSITION_NATIVE_OK 538 -> impuesto exento de prueba; action_update_fpos_values
CMP04_OK 10 = 6 + 4; remitos independientes
Ran 1 test — OK
ROLLBACK: configuración y datos de prueba descartados
LOC_AR_REV2_PREFLIGHT_OK: 63 módulos disponibles
LOC_AR_REV2_OK: 63/63
```

Preflight y verify_install se ejecutaron con el nombre de sandbox sustituido
solo en memoria y commit del verificador convertido en rollback; los originales
siguen restringidos a su destino. URL de render temporal: 127.0.0.1:8069;
web.base.url del host usa 8160, inaccesible como loopback dentro del contenedor.

### Contexto de la regresión limpia

Primer intento integrado con seis módulos, sky_stock_ux y fix_change_multicompany:
`test-loc_ar_3-fresh-20261129-153330.log`, **92 tests, 4 fallos y 8 errores**.
El contexto mínimo omitía l10n_ar_fiscal_ws, ya incluido en la pila aprobada de
57 módulos y presente en el sandbox. Sin él, falta res.company._get_environment_type:
fallan el test propio del asistente y los seis tests upstream de credenciales
(uno con dos subtests). El manifest upstream no declara esa dependencia.
No se modifica el manifest ni se simula el método: se repiten ambas corridas
con l10n_ar_fiscal_ws instalado y sin incluir sus tests en los tags, para medir
exactamente los módulos de 3a. Es una corrección del contexto de prueba.
Los otros cuatro fallos son de cabecera/copia/CAI en los fixtures de informes
sobre la compañía demo; se contrastan contra upstream puro.

```bash
dw test sky_demo loc_ar_3 -m stock_declared_value stock_picking_invoice_link l10n_ar_sale l10n_ar_sale_order_type l10n_ar_stock_ux l10n_ar_stock_preprinted sky_stock_ux fix_change_multicompany l10n_ar_fiscal_ws --fresh --demo --tags /stock_declared_value,/stock_picking_invoice_link,/l10n_ar_sale,/l10n_ar_sale_order_type,/l10n_ar_stock_ux,/l10n_ar_stock_preprinted,/sky_stock_ux,/fix_change_multicompany -q
```

Integrada con contexto completo: **92 tests, 4 fallos, 0 errores**, rc=1;
log `test-loc_ar_3-fresh-20261129-154609.log`. Pasan los dos tests de sky_stock_ux,
incluido el COT, y los de fix_change_multicompany. Los cuatro fallos restantes:

- TestL10nArStockUxDeliveryReport.test_copies_from_operation_type
- TestL10nArStockUxDeliveryReport.test_copies_per_picking_when_printing_together
- TestL10nArStockUxDeliveryReport.test_renders_as_plain_voucher_after_clearing_guide_number
- TestL10nArStockUxDeliveryReport.test_renders_with_full_cai_data

La compañía demo principal tiene external_report_layout_id vacío (comprobado
por dw psql); sus fixtures no configuran el diseño que imprime cabecera/copia/CAI.
El club del sandbox sí tiene configuración y la prueba de PDF anterior pasa.
Se contrasta upstream puro con la misma pila de contexto y tags, retirando
sky_stock_ux y fix_change_multicompany de módulos y tags:
**87 tests, los mismos 4 fallos y 0 errores**, rc=1;
log `test-loc_ar_3-fresh-20261129-155635.log`.

**Cero incidencias nuevas de integración.** Coinciden identidad, frames y
aserciones de los cuatro fallos. Se excluye del hash únicamente el HTML variable
que la aserción vuelca tras «not found in b». Evidencia estructurada:
`loc_ar_3a_comparison.json`. La diferencia de cinco tests corresponde a los dos
de sky_stock_ux y los tres de Waiki, todos aprobados.
Las suites de terceros conservan rc=1: no se presentan como verdes ni se cambian
sus fixtures fuera de alcance. El comportamiento del club queda cubierto por
la prueba con rollback, PDF de dos páginas y los 21 tests propios verdes.

### Lint y límites

`dw lint sky_demo loc_ar_3`: rc=1 por **56 avisos upstream**, más espacios finales
upstream en cinco archivos. Se revierten exclusivamente los retoques automáticos
a esos cinco PO/README para conservar copias exactas. Hooks sobre archivos propios:
rc=0. Búsqueda de nombre prohibido: 0 coincidencias; git diff --check limpio.

Bloque **3a implementado para revisión**, con los límites upstream indicados.
Commits de esta continuación: `4cf959e` (instalador), `df94211` (test COT),
`afaa772` (guion de rollback) y el commit de esta evidencia.
Sin cambios de alcance; las decisiones menores y correcciones del contexto de
pruebas están descritas arriba y en §9 de la spec.
Revisión Claude y prueba funcional en navegador corresponden al siguiente paso
tras la implementación. Los bloques 3b/3c/3d y el ensayo global del criterio 23
quedan fuera de esta ejecución.

### Auditoría final

Tras la comparación se vuelve a levantar `dw up sky_demo loc_ar_3`:
HTTP 200 en localhost:8160, servidor sobre sky_demo__loc_ar_3.
La consulta final por dw psql confirma database.is_neutralized=true,
homologation, 0 empresas con COT, solo cron 1/autovacuum, y cero correo activo,
fetchmail activo, tickets fiscales, gateways sin neutralizar y tokens IAP.
En upstream fresh se comprueba sky_stock_ux y fix_change_multicompany uninstalled,
l10n_ar_fiscal_ws installed, homologación y COT vacío.
La CLI reaplica medidas de neutralización al fresh; se completa además por ORM
su marca database.is_neutralized=true, que no se crea automáticamente en una BD
nueva por esa rutina. No se modifica dw ni ningún dato de negocio.
Último contraste de los seis orígenes: 6/6 exactos; nombre prohibido: 0;
hooks propios y git diff --check: limpios. Sin push.
