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
