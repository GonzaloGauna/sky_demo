# Fase 3: validación

## 3a · Registro de implementación parcial (2026-11-29)

Rama `task/loc_ar_3`, inicialmente limpia desde `40e8671`.
Aplicadas las skills `odoo-implement`, `odoo-sandbox` y `odoo-version-notes`.
Leídos AGENTS del proyecto, spec aprobada, spec 2b, su validación,
`sources.lock.json`, `modules.json` y `verify_install.py`.

### Orígenes inspeccionados

| Origen | Commit | Ubicación |
|---|---|---|
| ingadhoc/argentina-sale · 19.0 | `6fe101f4d0bb11b3729a497286b897e6f5f37904` | `/tmp/sky-loc-ar-3-argentina-sale` |
| ingadhoc/stock · 19.0 | `41d5c74bdd1067a78d8c724b8b9ecfa6cc0ae65c` | `/tmp/sky-loc-ar-3-stock` |
| OCA/stock-logistics-workflow · 19.0 | `3057a917c4e573991294846da6edc82a128a505b` | `shared/19.0/oca/stock-logistics-workflow` del workspace, limpio |

Clones con `git clone --branch 19.0 --single-branch` y checkout detached de los
commits aprobados: rc=0. Inspeccionados los manifests de los cuatro módulos
argentina-sale de 3a, `stock_declared_value` y `stock_picking_invoice_link`.

### Bloqueo inicial (resuelto en la spec)

`l10n_ar_stock_ux/tests/test_arba_cot_credentials.py:28` del origen fijado escribe
`cls.company.arba_cot = "dummy-cot-key"` en `setUpClass`. La clase contiene seis
tests; sus peticiones están mockeadas, pero el fixture rellena el campo.
`models/res_company.py:33–42` exige ese campo en `_get_arba_cot_request_data`.

La redacción inicial impedía ejecutar esos tests exactos.
Registrado en §7 de la spec con propuesta de parche solo de tests: mockear
`_get_arba_cot_request_data` en vez de escribir el campo, conservando el mock de
`requests.post`. No aplicado. Claude resolvió la contradicción en §4-3a: se permiten fixtures ficticios revertidos con red mockeada; se conserva el upstream exacto.

### Estado de la ejecución anterior y comprobaciones

- `dw list`: rc=0, sandbox `loc_ar_3` existente; servidor activo en `loc_ar_2b`.
- `búsqueda del nombre prohibido` en el worktree: sin resultados, rc=1 (cero coincidencias).
- No se ejecutaron `dw update`, `dw test`, `dw lint` ni shell/SQL sobre la BD.
- No hubo llamadas a ARBA, escritura de credenciales ni cambios en el sandbox.
- Sin módulos copiados ni cambios en locks, instalador o código funcional.
- Criterios 1–5, 20, 21 y 22 pendientes. Bloques 3b, 3c y 3d no iniciados.
- Sin commits ni push. La spec sigue `lista`; bloque 3a sin implementar.

### Reanudación tras la aclaración de §7

Los clones existentes conservan los hashes aprobados. Vendorizados sin cambios:

| Commit local | Origen | Módulos |
|---|---|---|
| `2c827f2` | ingadhoc/argentina-sale | l10n_ar_sale, l10n_ar_sale_order_type, l10n_ar_stock_ux, l10n_ar_stock_preprinted |
| `3a5e2f6` | ingadhoc/stock | stock_declared_value |
| `5d43b73` | OCA/stock-logistics-workflow | stock_picking_invoice_link |

Cada commit incluye sus entradas en `sources.lock.json`. `diff -rq` sobre los seis
módulos, excluyendo únicamente cachés Python, rc=0 en todos. No se modifican
fixtures upstream ni `local_changes.patch`. No se incorpora la plantilla opcional:
su evaluación corresponde a 3b. Las dependencias directas constan en los manifests;
la instalación y comprobación completa de la cadena siguen pendientes.
`modules.json` queda preparado con 63 nombres únicos, **sin commit**, pendiente de
validación. No se modifica `verify_install.py`.

### Nuevo bloqueo: criterio 4, TXT desde el asistente

El origen exacto no ofrece descarga ni conservación del TXT sin envío:

- `l10n_ar_stock_ux/wizards/arba_cot_wizard.py:61`: `confirm()` llama a
  `_arba_send_picking()` y devuelve `True`.
- `wizards/arba_cot_wizard_views.xml`: solo Confirmar y Cancelar, sin binario ni descarga.
- `models/stock_picking.py:453`: `_get_arba_file_data()` devuelve una tupla en memoria.
- `models/stock_picking.py:496–516`: prepara la tupla, pide credenciales y hace POST.
- `models/stock_picking.py:517–544`: adjunta el TXT únicamente tras respuesta exitosa.

Con la clave vacía se aborta sin entregar el archivo. El helper permite validar el
contenido por shell, pero falta el resultado TXT disponible desde el asistente
pedido en el criterio 4. Registrado en §7. Se requiere autorizar una extensión por
herencia para generar/descargar sin red o aclarar que basta la validación de la
tupla mediante shell. No se implementa ninguna alternativa por iniciativa propia.

### Comandos y estado final de esta continuación

```bash
dw update sky_demo loc_ar_3 -m stock_declared_value stock_picking_invoice_link l10n_ar_sale l10n_ar_sale_order_type l10n_ar_stock_ux l10n_ar_stock_preprinted
```

rc=0, sin ERROR/CRITICAL en la salida; advertencias preexistentes de hotel y
`num_person`. El comando ya estaba en curso al detectar el bloqueo y se dejó
finalizar. **No instala módulos aún no instalados**: la consulta de estados por
`dw psql` confirma los seis como `uninstalled`. No equivale a superar el criterio 1.
No se ejecutan `dw test`, regresión fresh/demo ni `dw lint` tras el bloqueo.
`git diff --check` rc=0; búsqueda del nombre prohibido: cero coincidencias.

Consultas agregadas de solo lectura mediante `dw psql sky_demo loc_ar_3`:

- `database.is_neutralized=true`, ARCA `homologation`.
- Solo cron activo: id 1, `base.autovacuum_job`.
- Servidores de salida y fetchmail activos: 0.
- Conexiones/tickets fiscales (`l10n_ar_fiscal_ws_connection`): 0.
- Gateways con token sin neutralizar: 0; tokens IAP: 0.
- Columna `res_company.arba_cot`: todavía no existe (módulo sin instalar);
  no se escribieron credenciales ni se invocó ningún método COT.

Dos consultas preliminares usaron nombres inexistentes de tabla de tickets y
PostgreSQL las rechazó; se contrastó el nombre correcto en `NEUTRALIZE_SQL` de
`bin/dw` y se repitió con éxito. Sin escrituras de diagnóstico.

3a continúa parcial: criterios 1–5, 20, 21 y 22 pendientes de validación.
Spec en `lista`; 3b/3c/3d no iniciados. Sin push ni cambios en base/producción.
