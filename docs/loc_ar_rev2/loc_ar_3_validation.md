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

## 3b · sky_report_layouts

### Alcance y decisiones

Port del bloque 3b exclusivamente: factura y variante argentina, presupuesto/pedido,
remito preimpreso, operaciones paginadas, albarán desde venta, compra apaisada,
usuario en recibo, presentación/lotes, formatos A4 y recepción INV-04.
No se inicia 3c/3d. El estado global de la spec sigue `lista`.

Se conserva la distribución de bloques y el orden de columnas de los archivos de
referencia: factura con código/cantidad/precio/Disc 1/2/3/impuestos/importe; venta
con presentación adicional; compra con seis columnas y pie de instrucciones;
preimpreso con posiciones absolutas de cabecera, detalle y pie, y diez líneas
por hoja. Las operaciones mantienen las dos filas de información del picking,
cuatro columnas de productos y el paginador físico del pie nativo. No se copian los filtros por IDs 2/4 de v16. En el presupuesto se conserva
la empresa del diario del tipo para logo/nombre y su report_partner_id para
domicilio, con fallback a la empresa del documento; los demás diseños usan la
empresa del documento.

**Plantilla opcional: se necesita y se vendoriza.**
`l10n_ar_preprinted_template` 19.0.1.2.0, copia exacta de
`ingadhoc/argentina-sale@6fe101f4d0bb11b3729a497286b897e6f5f37904`,
commit `e599980`, registrado en sources.lock.json. Su resolución de plantilla y
paperformat se usa en el conteo previo de hojas y en la impresión nativa.
Se usan los hooks upstream mediante la configuración explícita de plantilla y
formato en el tipo de operación; no se sobrescriben sus valores por defecto.
El guion de aceptación configura el tipo del club dentro de su transacción y
revierte esos cambios. El informe separado también queda disponible para imprimir.

`modules.json`: 63 → 65 entradas únicas (opcional upstream + sky_report_layouts).
El verificador calcula el total dinámicamente; no requiere cambios.

### Mapeo v16 → 19 y APIs contrastadas

| Referencia v16 | Equivalente 19 y decisión |
|---|---|
| `account.report_invoice_document` / variante `l10n_ar` | Herencia de `l10n_ar.report_invoice_document` en prioridad 90 para aplicar la grilla después de las adaptaciones nativas; variante genérica primary sobre account y selección por `_get_name_invoice_report()` con `super()` |
| `l10n_ar_afipws_fe`, QR propio | `l10n_ar_fiscal_ws/views/report_invoice.xml` inyecta QR, autorización, vencimiento y leyenda fiscal; no se porta ningún generador de QR |
| `afip_auth_code`, vencimiento/QR anteriores | `l10n_ar_fiscal_auth_code`, `l10n_ar_fiscal_auth_code_due`, `l10n_ar_fiscal_qr_code`; CAE ficticio en borrador, sin postear |
| Precios e IVA por grupos excluido/incluido | Factura: `line._l10n_ar_prices_and_taxes()`; venta: `report_price_unit`, `report_price_subtotal`, `report_tax_id` y `vat_discriminated`; totales/leyendas y la columna NCM condicional para fiscal bond se conservan nativos |
| `discount1/2/3` | La pila solo tiene `discount`: Disc 1 lo muestra y Disc 2/3 quedan vacías; se conserva la grilla sin inventar porcentajes ni instalar lógica comercial adicional (§7) |
| `sale.order.line.product_uom`, `tax_id` | `product_uom_id`, `tax_ids` (y `report_tax_id` en el PDF argentino) |
| `product_packaging_id` / `stock.move.line.packaging_id` | Presentación de venta: `product_uom_id`; movimiento: `move_id.packaging_uom_id`, unificación de presentaciones/unidades en 19 |
| `move_line_ids_without_package`, `qty_done` | `move_line_ids`, `quantity`; páginas de diez líneas por slicing del recordset |
| `voucher_ids[0].name`, talonario `book_id` | `l10n_ar_delivery_guide_number`, configuración en `picking_type_id`; conserva la numeración y las copias de 3a |
| Preimpreso separado en v16 | Documento propio seleccionado por `_get_name_delivery_report` y paperformat por `_l10n_ar_preprinted_paperformat`; conteo real con `_l10n_ar_count_preprinted_sheets` |
| `partner.sales_team_id` | `picking.sale_id.team_id`, equipo de la venta que origina el albarán |
| `delivery.carrier.partner_id` | No existe en esta pila: bloque de dirección del transportista vacío; se conserva nombre/método de envío. No se inventa otro maestro (§7) |
| `purchase_order_number` | No existe; se conservan `client_order_ref` / `ref`, sin duplicar referencias (§7) |
| `purchase.order.line.product_uom`, `purchase.order.notes` | `product_uom_id`, `note` |
| `qty_to_text` | `currency_id.amount_to_text` |
| `account_payment_group`, `write_uid` | `account.payment`, informe `l10n_ar_tax.report_payment_receipt_document` sobre `account_payment_pro`; `create_uid` según criterio 9. También se aplica al recibo agrupado de l10n_ar_payment_bundle |
| Ocultamiento en cabecera | Campos booleanos en res.company, falsos por defecto; plantilla propia de cabecera en factura argentina/recibo; mantiene las posiciones al ocultar datos |
| `stock_report_delivery_has_serial_move_line` | La columna de lote del albarán se sustituye por presentación, como en v16, conservando su número y orden de columnas. INV-04 imprime el lote en su informe propio |
| `style` en `t-call` | En QWeb 19 se interpreta como argumento Python: se retira del nodo t y se conserva el estilo en contenedores HTML |
| Widgets en celdas | `t-field` en span dentro de td, exigencia del compilador 19 |
| INV-04 (nuevo) | Recepciones exclusivamente; `purchase_id`/`origin`, `l10n_ar_delivery_guide_number`, `date_done`/`scheduled_date`, `move_line_ids.quantity`, unidad, lote y firma |

Fuentes verificadas: sources/19.0/odoo/addons/{account,l10n_ar,sale,purchase,
stock,stock_delivery,delivery,l10n_latam_invoice_document}; ORM de los cinco modelos
involucrados y código de l10n_ar_sale, l10n_ar_stock_ux, l10n_ar_stock_preprinted,
l10n_ar_preprinted_template, l10n_ar_fiscal_ws, account_payment_pro y l10n_ar_tax.
La factura real está en l10n_ar_fiscal_ws; l10n_ar_fiscal_ws_reports aporta libros,
por lo que no se añade como dependencia directa del diseño.

Se añade la ACL de lectura de sale.order.type para base.group_user, equivalente
a la referencia: 19 solo la daba a vendedores/facturación, y los usuarios de
inventario también tienen lectura nativa del pedido y pueden imprimirlo. No se
concede escritura/creación/borrado y se conserva la regla global multiempresa
de sale_order_type. Se prueba lectura y render con stock.group_stock_user y
escritura denegada. journal_id.company_id conserva la empresa de cabecera y
report_partner_id sustituye al talonario de venta. La cabecera lee con sudo
únicamente la compañía del diario, su nombre y logo: account.journal no es
legible por stock.group_stock_user en 19. No se concede acceso al diario ni se
elevan los datos del pedido; su ACL y sus reglas multiempresa se mantienen.
No hay modelos persistentes nuevos: solo se extienden company, picking y move.
Las cadenas propias están en español; se incluyen es.po y es_AR.po.

### Pruebas y ejemplos

**Bloque 3b implementado para revisión**, código en `c008e8e`.

| Verificación | Resultado |
|---|---|
| `dw update sky_demo loc_ar_3 -m sky_report_layouts` | rc=0, sin ERROR/CRITICAL; warnings heredados de hotel/num_person |
| Regresión de cinco módulos propios anteriores más sky_report_layouts | **28 tests, 0 fallos, 0 errores**, rc=0; `test-loc_ar_3-20261129-230547.log` |
| Clean/demo con sky_report_layouts y tests del opcional | **26 tests, 0 fallos, 0 errores**, rc=0; `test-loc_ar_3-fresh-20261129-231521.log` |
| Clean/demo upstream puro, mismo contexto y tests del opcional | **19 tests, 0 fallos, 0 errores**, rc=0; `test-loc_ar_3-fresh-20261129-221552.log` |
| PDF de aceptación por shell | **13 PDF / 19 páginas**, rc=0, `REPORTS_OK 13` y rollback |
| Preflight / verify_install, destino adaptado solo en memoria | **65/65**, con rollback |
| Traducciones extraídas por `odoo.tools.translate.trans_export` | **101 términos** en es.po y es_AR.po |
| Hooks de todos los archivos propios | rc=0 |
| Copia upstream opcional / nombre prohibido / diff --check | exacta / 0 coincidencias / limpio |

Los 19 tests upstream tienen las mismas identidades en ambas corridas; los siete
adicionales son los propios. **Cero incidencias nuevas de integración**.
Evidencia estructurada: `loc_ar_3b_comparison.json`.

```bash
dw test sky_demo loc_ar_3 -m sky_account_menu sky_l10n_ar_ux sky_product_ux sky_socios sky_stock_ux sky_report_layouts -q
dw test sky_demo loc_ar_3 -m sky_report_layouts --fresh --demo --tags /sky_report_layouts,/l10n_ar_preprinted_template -q
dw test sky_demo loc_ar_3 -m l10n_ar_fiscal_ws l10n_ar_sale_order_type l10n_ar_purchase_stock l10n_ar_preprinted_template l10n_ar_payment_bundle stock_delivery --fresh --demo --tags /l10n_ar_preprinted_template -q
dw up sky_demo loc_ar_3
dw shell sky_demo loc_ar_3 < scripts/loc_ar_rev2/check_loc_ar_3b.py
```

Los tests cubren los nueve informes en HTML, columnas e importes con IVA incluido
y discriminado, QR/CAE, ocultamiento de CUIT/IIBB/domicilio, creador del recibo,
proveedor/remito/compra/lote/firma en INV-04, rechazo de salidas para INV-04,
configuración explícita del preimpreso y un número por hoja, repetido en cada copia,
paginación lógica y usuario de inventario con escritura del tipo denegada.

Los PDF están en `loc_ar_3_reports/`, con índice de acciones, tamaños y páginas,
y README para revisarlos/reproducirlos. Se comprobaron además mediante extracción
de texto y rasterización local: CAE y vencimiento visibles, QR como imagen,
recepción P00999 con CUIT sintético y lote, presupuestos sin superposición,
operaciones con cabecera repetida y paginador 1/2–2/2. Once líneas requieren
exactamente dos hojas; el preimpreso original/duplicado requiere cuatro y su
conteo upstream devuelve dos hojas por copia. No se observan errores de recursos
locales en la generación final (`/tmp/sky-3b-pdf-layout.log`).

Las primeras corridas corrigieron fixtures propios (CAI obligatorio, copia de
diario, campo picking_type_id dependiente de sale_order_type_ux y grupos del
usuario de test), sintaxis QWeb 19 y separación física del paginador. El nuevo
test de inventario detectó la ACL del diario: se limitó la lectura elevada a la
identidad pública de su empresa. Las corridas interrumpidas con rc=143 se descartaron; el contraste final
se repitió completo y en secuencia, sin presentarlas como válidas.
No se parchearon tests upstream ni datos del cliente.

`dw lint sky_demo loc_ar_3` general conserva rc=1 por **63 incidencias upstream**
(56 de 3a y siete del opcional), más espacios finales en cinco archivos upstream.
Se revierten esos retoques automáticos para conservar las copias exactas; los
hooks sobre todos los archivos propios y evidencias pasan sin excepciones nuevas.


### Ajustes de geometría verificados sobre PDF

La cabecera alta del presupuesto se conserva (filas de 150/200 px y bloques
5–2–5 / 6–6), con formato propio de margen superior 65 mm y separación 60 mm:
con el domicilio multilínea del club, el formato de 50/45 mm superponía cabecera
y cliente en wkhtmltopdf 19. Los bloques y sus columnas permanecen en su orden.
En operaciones se conserva A4 apaisado, diez líneas por página y tipografía;
los márgenes verticales de las dos filas de información pasan a 12 px y los
campos automáticos reciben separación de 20 px; el margen inferior de la tabla
es 4 px y el de la nota es cero. Se conserva web.external_layout con o=picking,
cabecera repetida y pie nativo, margen superior 30 mm, separación 25 mm y DPI 100.
Esto conserva las proporciones tipográficas y evita una tercera hoja física al
imprimir once líneas, sin eliminar información ni reducir columnas.
El preimpreso conserva coordenadas y tamaños de la referencia; solo se corrige
un separador CSS inválido y se selecciona el número 19 correspondiente a cada
hoja de la lista de números separada por comas. No se porta el archivo _ref2.

Los ejemplos usan los datos del club como emisor y un tercero ficticio nuevo,
con CUIT sintético 30000000007 (checksum calculado localmente, sin consulta a
registro fiscal), producto ficticio, compra P00999, venta S00999 y CAE ficticio.
También se imprime una copia en borrador S00998 para mostrar el presupuesto.
Los tests aislados crean su propia empresa ficticia con plan ar_ri, sin depender
de empresas ni configuración del dump; no necesitan sale_order_type_ux.

### Cierre de 3b

Actualización final rc=0 (`/tmp/sky-3b-update-close.log`); servidor de la tarea
HTTP 200 en http://localhost:8160 (`/tmp/sky-3b-up-close.log`). Preflight y
verify_install ejecutados con destino adaptado solo en memoria y rollback:
65 módulos disponibles y 65/65 instalados. Auditoría final rc=0
(`/tmp/sky-3b-audit-close.log`): tarea neutralizada, homologación, COT vacío,
solo autovacuum y correo/fetchmail inactivos; ningún tercero, producto, diario,
usuario o empresa de los fixtures persiste. La base fresh conserva ambos módulos
instalados y las mismas condiciones; se persisten únicamente sus marcas técnicas
de neutralización/homologación, sin datos de negocio del guion.

Los hooks finales de evidencias pasan (`/tmp/sky-3b-lint-close.log`), la copia
opcional sigue exacta y git grep del nombre prohibido no devuelve coincidencias.
Quedan la revisión formal por Claude y su prueba funcional de navegador.
La spec general sigue lista; 3c/3d no iniciados. No se hizo push.

## 3c · sky_product_tax_sync

### Alcance y decisiones

Exclusivamente GEN-04: módulo propio 19.0.1.0.0, autor Avanx, parámetros
`sky_product_tax_sync.enabled` (falso por defecto) y
`sky_product_tax_sync.reference_company_id` (empresa 2 si existe).
Automático en create y write de impuestos sobre plantillas compartidas;
acciones desde listas/formularios de plantillas y variantes, botón en Ajustes
contables y resumen de productos procesados, enlaces añadidos y avisos.
El botón guarda solo los parámetros propios y requiere administrador.
No se inicia 3d; estado global de la spec conservado en lista.

Fuentes contrastadas: account/models/product.py, account/models/account_tax.py,
l10n_ar/models/account_tax_group.py, product/models/product_product.py,
account/views/res_config_settings_views.xml, ORM models.py (check_access,
with_company, _check_company), base/models/res_config.py y mail_thread.py.
A diferencia de la hipótesis inicial, taxes_id/supplier_taxes_id son Many2many
globales, sin company_dependent/check_company. No se usa with_company como
si los valores fueran propiedades: comandos link/unlink modifican exclusivamente
los enlaces de cada empresa destino. Las variantes delegan a la plantilla.

Emparejamiento por uso, cálculo, importe comparado a cuatro decimales, inclusión
en precio y códigos argentinos de grupo IVA/tributo; sin códigos, nombre del
grupo. Desempate por nombre igual, secuencia e ID. Si falta cualquier equivalente,
se conserva todo el campo de esa empresa/producto y se avisa por cada impuesto
faltante en chatter y log; no se hace un reemplazo parcial. Un origen vacío
limpia solo los impuestos de destinos elegibles. Contexto sky_skip_tax_sync evita
recursión, incluso los writes internos de create nativo. No se toca empresa propia
ni empresas inactivas/no argentinas. La sincronización desactivada no interviene.

Una búsqueda obtiene empresas destino activas y una sus impuestos activos,
fuera de todos los bucles de productos; índice en memoria y lotes de 500 IDs.
La lectura fiscal y los enlaces destino se elevan de forma limitada, siguiendo
account.create: se comprueba primero acceso de escritura a los productos y solo
se elevan plantillas compartidas. No hay modelos ni ACL nuevos.
modules.json suma 66 entradas únicas; verify_install calcula el total dinámico.

### Verificación

Primera instalación: seis tests aprobados (0 fallos/errores), pero dw devuelve
rc=1 por el ERROR de esquema heredado `product_template.num_person contains null
values`. No se corrigen datos de cliente fuera de alcance. Las invocaciones con --install sobre el módulo ya instalado devolvieron rc=0
pero ejecutaron cero tests: se descartan como evidencia de pruebas.
La actualización posterior devuelve rc=0 pese al mismo ERROR de esquema heredado, además del warning de la restricción ausente.
Se amplía la suite a ocho tests con tolerancia/desempates, variantes y permisos.

Primera regresión ampliada (`test-loc_ar_3-20261129-232934.log`): 36 tests,
un fallo y un error propios, además del error de esquema heredado. Causas:
usuario editor sin product.group_product_manager y copia de impuesto con nombre
modificado automáticamente por account.tax.copy_data, que alteraba el desempate.
Se corrigen los fixtures: grupo nativo de edición y nombres distintos explícitos
para probar secuencia sin activar la prioridad del nombre. No se cambian ACL,
reglas ni restricciones nativas de impuestos. Se exige active=True explícito en
empresas/impuestos destino incluso al procesar productos archivados.

Código: `81a7a5d`. Clean/demo integrado:
**15 tests, 0 fallos, 0 errores**, rc=0,
`test-loc_ar_3-fresh-20261129-233335.log`.
Ocho propios (creación/escritura, borrado de origen, desactivación/contexto,
producto privado, faltantes/chatter, acción sobre tres productos/idempotencia,
precio incluido/grupo, exclusiones, Ajustes, tolerancia/secuencia, variantes y
permisos) y siete nativos de account.TestProduct.

```bash
dw update sky_demo loc_ar_3 -m sky_product_tax_sync
dw test sky_demo loc_ar_3 -m sky_product_tax_sync --fresh --demo --tags /sky_product_tax_sync,/account:TestProduct -q
dw test sky_demo loc_ar_3 -m l10n_ar --fresh --demo --tags /account:TestProduct -q
dw shell sky_demo loc_ar_3 < scripts/loc_ar_rev2/check_loc_ar_3c.py
```

`dw lint sky_demo loc_ar_3`: rc=1 por las mismas **63 incidencias upstream**
registradas en 3b. Se revierten los cambios automáticos de whitespace a los cinco
archivos de terceros para conservar las copias exactas. Hooks del módulo propio,
modules.json y guion de aceptación: limpios, sin excepciones nuevas. Búsqueda del
nombre prohibido antes del commit: cero coincidencias; diff --check limpio.

Contraste upstream puro: **7 tests, 0 fallos, 0 errores**, rc=0,
`test-loc_ar_3-fresh-20261129-233608.log`. Coinciden las siete identidades con
la integrada; cero incidencias nuevas. Evidencia: `loc_ar_3c_comparison.json`.

Guion de aceptación con rollback: rc=0, `/tmp/sky-3c-acceptance.log`.
Producto real compartido **353, Cuota social Activo**: impuestos de cliente y
proveedor IVA 21% del club. La escuela no tiene equivalentes en el dump: se
comprueban los dos avisos y conservación de sus enlaces antes de crear un grupo
y dos impuestos sintéticos dentro de la transacción. Tras replicar, las empresas
24/26 tienen sus equivalentes; los impuestos de empresa 1 se conservan.
Se comprueba instalación 66/66 y cero peticiones de red (requests bloqueado).
Rollback verificado sobre los enlaces originales, ausencia de fixtures y réplica
desactivada. La comprobación posterior debe limpiar la caché `stable` de
ir.config_parameter: invalidate_all por sí solo no elimina el valor transitorio
del parámetro después de rollback; dos intentos iniciales detectaron esa caché,
sin persistir cambios (consulta separada de parámetros: cero filas propias).

```text
MISSING_EQUIVALENT_OK school; chatter and existing links preserved
REAL_SHARED_PRODUCT_OK 353 {'products': 1, 'taxes': 2, 'warnings': 0} targets=24,26; company1 preserved
LOC_AR_REV2_OK 66 / 66
NETWORK_CALLS 0
ROLLBACK_VERIFIED: original links, no fixtures, synchronization disabled
```

### Regresión final y límites heredados

```bash
dw test sky_demo loc_ar_3 -m sky_account_menu sky_l10n_ar_ux sky_product_ux sky_socios sky_stock_ux sky_report_layouts sky_product_tax_sync -q
```

Log `test-loc_ar_3-20261129-234035.log`: **36 tests, 0 fallos, 0 errores**.
El proceso Odoo termina rc=0, pero **dw devuelve rc=1** porque detecta una línea
ERROR de esquema previa a los tests: `product_template.num_person` contiene NULL
heredados del dump y no puede aplicar NOT NULL al actualizar la plantilla.
Es el campo requerido de hotel_management_odoo, sin valor por defecto para esos
registros existentes; no lo introduce este módulo. No se presenta el comando del
sandbox como verde ni se silencian logs ni se rellenan datos ajenos a GEN-04.
La suite del módulo nuevo y los siete tests nativos sí tienen dw rc=0 en fresh,
donde el defecto preexistente del dump no está presente. La regresión de los 28
tests anteriores conserva cero fallos/errores, junto a los ocho nuevos.

La actualización sin tests también devuelve rc=0 pese a registrar el ERROR
de NOT NULL y el warning de restricción ausente. Odoo lo considera no bloqueante;
dw update propaga rc=0, mientras dw test detecta esa línea y devuelve rc=1.
Queda como límite heredado visible en ambos comandos, sin presentarlos como limpios.

Auditoría final por dw shell: rc=0, `/tmp/sky-3c-audit.log`.
Sandbox neutralizado, homologación, COT vacío, solo autovacuum activo; sin correo,
fetchmail, tickets fiscales, gateways sin neutralizar ni tokens IAP. No quedan
empresas ni impuestos de prueba ni parámetros propios activados. La BD fresh
conserva el upstream puro, sin el addon instalado; se persisten únicamente sus
marcas técnicas database.is_neutralized=true y homologación mediante ORM.
No se leen claves ni se rellenan credenciales. No hubo conexiones ARCA/ARBA.

**3c implementado para revisión**, con la salvedad explícita de los comandos
sandbox/lint generales por defectos heredados. Pendientes: revisión de Claude y
su prueba funcional en navegador. La spec global sigue lista; 3d no iniciado.
Sin push. El guion permite repetir la prueba del producto real sin persistir datos.

Servidor levantado con `dw up sky_demo loc_ar_3`: rc=0, HTTP 200 en
http://localhost:8160 sobre sky_demo__loc_ar_3, log `/tmp/sky-3c-up-final.log`.
La advertencia de huellas de otros módulos se conserva sin actualizar la pila
fuera de alcance. Se reaplica únicamente sky_product_tax_sync para registrar
su huella final después de los ajustes Python y tests.
Actualización de cierre: rc=0, **con el mismo ERROR heredado de num_person**,
`/tmp/sky-3c-update-close.log`; neutralización reaplicada automáticamente por dw.
La lectura final del log detectó el ERROR pese al rc=0: no se considera una
actualización sin errores. Su corrección requiere tratar el defecto de datos
preexistente de hotel_management_odoo fuera del bloque 3c.
Hooks finales de archivos propios: rc=0 (`/tmp/sky-3c-lint-close.log`).

## 3d · sky_l10n_ar_opening — TES-03/04

### Diseño y decisiones

Módulo nuevo 19.0.1.0.0, autor Avanx. Solo este bloque: no se modifican 3a–3c.
Dependencias explícitas l10n_latam_check_ux, account_payment_pro, l10n_ar_bank y
sky_account_menu; openpyxl disponible en la imagen (la plantilla se genera y se
reabre en los tests). modules.json contiene 67 módulos únicos.

APIs contrastadas en sources/19.0/odoo/addons/account/models/account_payment.py,
account_account.py, l10n_latam_check/models/{account_payment,l10n_latam_check,
account_journal}.py, sus vistas, y base/models/{res_currency,ir_actions}.py.
En el repo se revisan los modelos, vistas y tests de l10n_latam_check_ux,
account_payment_pro y l10n_ar_bank. La pila real usa l10n_latam.check y
account.payment: new_third_party_checks entrantes, own_checks salientes y
l10n_latam_new_check_ids. La cartera deriva de current_journal_id; el propio
pendiente tiene issue_state=handed por su outstanding_line_id sin conciliar.
No se inventan estados ni se cargan saldos sueltos sin apunte del cheque.

El asistente sky.check.opening está en Contabilidad → Acciones, solo para
account.group_account_manager, con ACL del transitorio y comprobación de grupo
en sus acciones. Opera en la empresa actual sin sudo. Genera la plantilla XLSX
con las dos hojas y cabeceras de la spec; no contiene datos reales. Una fila
crea un pago/cobro nativo publicado, con destination_account_id igual a la cuenta
transitoria elegida y un cheque ligado a su apunte pendiente.

Se precargan terceros, bancos, diarios, monedas, cotizaciones y cheques existentes
fuera de los bucles de filas. Los índices se resuelven en memoria. Las búsquedas
internas de los flujos nativos no se reimplementan. Las claves ambiguas se
rechazan. Un diario de propios con varias chequeras requiere indicar el nombre
único del método o CÓDIGO_DIARIO/Nombre de chequera; no se elige el primero.
La moneda propia proviene del diario o empresa. El librador de terceros usa el
CUIT del cliente, ya que la plantilla aprobada no tiene otro campo para librador.
La cuenta de apertura es activa, de la empresa, sin moneda fija ni tipo
cliente/proveedor/fuera de balance, distinta de la cuenta pendiente.
Se comprueban importe positivo, fechas, métodos/cuentas, moneda/cotización,
cartera operable, banco de débito y duplicados (propios por chequera/número;
terceros por diario/banco/número), dentro del archivo y frente a la empresa.
Estas decisiones menores están registradas también en §7 de la spec.

Validar muestra filas válidas y errores por hoja/fila sin dar altas de negocio.
Importar revalida, no crea nada con errores y usa un savepoint para que también
un fallo nativo tardío revierta cheques, pagos y asientos anteriores del lote.
El informe identifica la fila del fallo nativo. Finalizado un asistente, se
impide reejecutarlo; otro asistente detecta los cheques duplicados.

TES-04: sky_debit_journal_id con control de compañía/tipo bancario, visible en
ficha y lista. El asistente de débito heredado propone el banco si todos los
seleccionados tienen el mismo; con bancos distintos no propone uno arbitrario.
El banco se puede confirmar/cambiar. Con banco seleccionado se publica el débito
en ese diario, contra su cuenta bancaria, y se concilia solo el apunte del cheque;
se conservan moneda e importe pendiente. Sin banco seleccionado se conserva
super() y el flujo anterior. No se parchea ni vendoriza otra copia de terceros.

La guía saldos_iniciales.md explica preparación, columnas, validación, importación,
débito y controles, y el importador estándar para clientes/proveedores/cuentas.
Incluye saldos_iniciales_ejemplo.csv con contactos/códigos ficticios y explica
cómo mapearlo, probarlo y controlar moneda, vencimiento y duplicación de cheques.

### Diagnóstico de las primeras corridas

Una instalación inicial coincidió por error con update y agotó el bloqueo de
ir_module_module_dependency: se descarta esa corrida y se continúa en secuencia.
Las primeras suites detectaron métodos own_checks duplicados en el fixture:
Odoo 19 argentino los crea y les asigna cuenta automáticamente al crear un diario.
El fixture elimina su duplicado automático; el guion de shell reutiliza el método
existente. El asistente rechaza ambigüedades y permite seleccionar una chequera
explícita, sin modificar la configuración real del cliente.
Cinco tests propios pasan en el sandbox en test-loc_ar_3-20261129-235624.log,
rc=0. Se amplía después la cobertura a moneda extranjera, permisos y selección
explícita de chequera para el cierre; resultados finales abajo.

El lint general reproduce las mismas 63 incidencias upstream y whitespace en los
cinco archivos ya conocidos. Se revierten únicamente esos retoques automáticos;
los hooks de archivos propios pasan, sin excepciones nuevas de alcance general.
Los noqa de imports de registro Odoo y expresión de manifest siguen la convención
existente del repo. No se modifican los defectos heredados de hotel_management_odoo.

### Aceptación local con rollback

`dw shell sky_demo loc_ar_3 < scripts/loc_ar_rev2/check_loc_ar_3d.py`:
rc=0, `/tmp/sky-3d-acceptance.log`. Empresa club, todos los terceros, bancos,
cuentas y diarios de la prueba nuevos y ficticios. Red HTTP bloqueada.

```text
INVALID_ROW_OK: zero new checks/payments/moves; Filas válidas: 2. Errores: 1.
Cheques propios, fila 2: Tercero inexistente o ambiguo: CUIT inexistente 3d
OPENING_OK: 2 third party on hand, 1 own handed; 3 balanced posted opening moves
DEBIT_BANK_OK: proposed and used different bank; pending check reconciled
LOC_AR_REV2_OK 67 / 67
NETWORK_CALLS 0
ROLLBACK_VERIFIED: no fixtures, checks, payments, opening/debit moves persisted; neutralized
```

El guion comprueba que validar tampoco da altas, que cada asiento publicado tiene
exactamente dos líneas y la cuenta elegida como contrapartida, y que el débito
concilia el cheque correcto. Tras rollback compara los recuentos de cheques,
pagos, asientos, diarios y terceros con los originales y la ausencia de la cuenta
ficticia. Homologación, neutralización y COT vacío antes y después. No consulta
claves ni rellena credenciales.

### Verificación automática de cierre

Código: `efbd76e`.

```bash
dw update sky_demo loc_ar_3 -m sky_l10n_ar_opening
dw test sky_demo loc_ar_3 -m sky_l10n_ar_opening --tags /sky_l10n_ar_opening,/l10n_latam_check_ux:TestOwnCheckDebitWithoutReconcileWizard -q
dw test sky_demo loc_ar_3 -m sky_l10n_ar_opening --fresh --demo --tags /sky_l10n_ar_opening,/l10n_latam_check_ux:TestOwnCheckDebitWithoutReconcileWizard -q
dw test sky_demo loc_ar_3 -m l10n_latam_check_ux --fresh --demo --tags /l10n_latam_check_ux:TestOwnCheckDebitWithoutReconcileWizard -q
dw lint sky_demo loc_ar_3
```

Actualización final: rc=0, `/tmp/sky-3d-update-final.log`, sin ERROR/CRITICAL.
Conserva el warning heredado por la restricción NOT NULL ausente de
product.template.num_person; no se actualiza ni corrige el módulo del hotel.

Sandbox: **7 tests propios, 0 fallos, 0 errores**, dw rc=0,
`test-loc_ar_3-20261130-000216.log`. El tag del módulo de cheques no hace que sus
tests se ejecuten en esta actualización exclusiva del addon nuevo: aquí son siete.

Clean/demo integrado: **8 tests, 0 fallos, 0 errores**, dw rc=0,
`test-loc_ar_3-fresh-20261129-235716.log`: siete propios y uno upstream de débito
Community, que sí se instala junto con la dependencia en la base limpia.
Cobertura propia: XLSX válido 2+1 y estados/asientos; CUIT inexistente con cero
altas; fallo nativo tardío con reversión de todo el lote; payment_pro activado;
varias filas erróneas y reimportación duplicada; ACL y moneda extranjera con
débito conciliado; selección explícita de chequera cuando hay varias.

Hooks propios y guion: rc=0, `/tmp/sky-3d-hooks-final.log`; diff --check limpio.
`dw lint` general: rc=1 por las mismas 63 incidencias upstream, sin incidencias
propias. No se presenta el lint general como verde y se conservan las copias de
terceros sin cambios.

Contraste upstream puro: **1 test, 0 fallos, 0 errores**, dw rc=0,
`test-loc_ar_3-fresh-20261130-000424.log`. Es la misma identidad del test de
Community de la integrada. Siete identidades adicionales corresponden al addon
nuevo; cero incidencias nuevas. Comparación en loc_ar_3d_comparison.json.

Auditoría final: rc=0, `/tmp/sky-3d-audit.log`, sobre task y fresh. Homologación,
neutralización, COT vacío, solo autovacuum activo, correo/fetchmail inactivos,
sin tickets fiscales ni certificados cargados, sin gateways con token operativo
ni tokens IAP. No se consulta la columna de clave privada. Sin fixtures de apertura.
En la base descartable se persisten solo las dos marcas técnicas de neutralización
y homologación por ORM, tras el contraste puro; no se persisten datos de negocio.

**3d implementado para revisión de Claude**, criterios 17–19 y parte 3d de 22/24.
La spec global pasa a implementada, con 3a–3c aprobados y 3d pendiente de revisión.
Sin push, sin llamadas ARCA/ARBA y sin cambios de credenciales ni del resto de bloques.

Servidor final: `dw up sky_demo loc_ar_3` rc=0, HTTP 200 en
http://localhost:8160, BD sky_demo__loc_ar_3 (`/tmp/sky-3d-up-final.log`).
Conserva el aviso previo de huellas pendientes de otros 30 módulos; no se usa
--update ni se actualizan módulos ajenos a 3d. El addon nuevo no está entre ellos.
Hooks de documentación, comparación y guion: rc=0, `/tmp/sky-3d-docs-lint.log`.
Búsqueda del nombre prohibido: cero coincidencias antes de cada commit.
