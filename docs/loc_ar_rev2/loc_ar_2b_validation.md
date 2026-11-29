# Fase 2b: validación automática (2026-11-29)

Rama `task/loc_ar_2b`; sandbox neutralizado `sky_demo__loc_ar_2b`.
No se modifica `account_invoice_commission`, el core ni `fix_change_multicompany`.
Los 23 módulos de terceros coinciden byte a byte con los commits de `sources.lock.json`.

## Cambios propios

- `1448526`: `sky_stock_ux` asigna `stock_ux.allow_picking_cancellation` a internos con Inventario, incluidos archivados y grupos implícitos. Operación idempotente, no revoca permisos. El fixture crea primero el usuario activo y después lo archiva: `auth_signup.create()` invita al usuario salvo contexto `no_reset_password`, y rechaza invitar archivados.
- `addd54f`: `sky_product_ux` 19.0.1.1.0 depende de `sale_ux` y `purchase_ux`; conserva catálogos en lista tras sus actualizaciones.
- `d41117c`: lista dinámica de instalación ampliada a 57 módulos únicos.

## Sandbox y regresión propia

```bash
dw update sky_demo loc_ar_2b -m sky_l10n_ar_ux sky_account_menu sky_product_ux sky_stock_ux sky_socios
dw test sky_demo loc_ar_2b -m sky_l10n_ar_ux sky_account_menu sky_product_ux sky_stock_ux sky_socios -q
```

Ambos rc=0. Regresión: **20 tests, 0 fallos, 0 errores**; incluye `test_menu_structure`, catálogos y permiso de cancelar. Log `runtime/sky_demo/logs/test-loc_ar_2b-20261129-012840.log`.

`preflight.py` y `verify_install.py` ejecutados por `dw shell` sustituyendo solo en memoria el nombre autorizado de BD: **57 disponibles y LOC_AR_REV2_OK: 57/57**. Scripts de despliegue originales conservan su restricción.

Neutralización comprobada por ORM/consultas agregadas: `database.is_neutralized=true`, ARCA `homologation`, solo `base.autovacuum_job` activo (id 1), correo/fetchmail desactivados, 0 tickets fiscales, 0 gateways con token distinto de `neutralized`, 0 cuentas IAP con token. No se consulta ninguna clave privada.

Observación preexistente ajena al alcance: **172 productos del módulo hotel con `num_person` NULL**; no se alteran datos ni se suprime el aviso de esquema.

## Criterio 17 y pedido con tipo

```bash
dw shell sky_demo loc_ar_2b < projects/avanx/sky_demo/worktrees/loc_ar_2b/scripts/loc_ar_rev2/check_loc_ar_2b.py
```

Script reproducible con rollback incluso ante una excepción. Todos los asserts pasan:

- GEN-02: empresa 2 publica factura A al contacto de empresa 4, con selector `[2]` y `[2,4]`; se mantiene la política Waiki existente (desactivada).
- Comprobante interno publicado en diario sin documentos.
- API del diálogo de propiedades devuelve las cuentas por empresa 2 y 4 de un mismo contacto sin cambiar la empresa activa.
- Nombre corto `CLUB-2B` visible en `display_name` del diario.
- Tipo de pedido de ejemplo con secuencia `T2B/`; pedido `T2B/1` confirmado, factura creada en diario 59 y publicada. Diario fiscal **preimpreso** (`II_IM`), sin llamada ARCA.

`fix_change_multicompany` redefine `_check_company` en apuntes y asientos; `account_multicompany_ux` no redefine ese método ni la bandera Waiki. `base_company_dependent` valida importaciones de propiedades y expone su diálogo; no sustituye esa política contable.

El PR odoo/odoo#226688 no está aplicado: `sources/19.0/odoo/addons/sale/models/account_move.py` sigue copiando impuestos del anticipo sin la guarda por empresa (commit core `7751b12a9739e7828080f3b67ed628820c715aa9`). Se verifica la alternativa de pedido completo autorizada por criterio 17. No se afirma cobertura de anticipos trasladados entre empresas.

## Lint

`dw lint sky_demo loc_ar_2b`: rc=1, **273 avisos del upstream**. Distribución: F401=224, B018=23, E741=12, E731=1, B904=1, B023=8, E712=2, B007=2. Revertidos únicamente los 51 retoques automáticos de PO/README para respetar vendorización exacta.

Los siete hooks dirigidos a todos los archivos propios nuevos/modificados pasan (XML, espacios, final de archivo, conflictos, debug, tamaño y ruff). `git diff --check` de ajustes propios también pasa.

## Regresión fresh/demo

Primera ejecución ampliada (23 terceros + los cuatro módulos `sky_l10n_ar_ux`, `sky_account_menu`, `sky_product_ux`, `sky_stock_ux`): rc=1, **401 tests, 1 fallo y 1 error**. Log `test-loc_ar_2b-fresh-20261129-013120.log`.

- `sale_order_type.TestSaleOrderType.setUpClass`: el fixture busca un diario sin restringir empresa y obtiene uno AR ajeno a la empresa estadounidense del tipo. Reproducido en upstream con traceback idéntico.
- `sky_l10n_ar_ux.TestLocalizationTranslations.test_no_broken_translations`: no hay campos de `account_financial_report` porque ese módulo no se instaló en esta base reducida. Ese test antiguo requiere la pila completa y sí pasa en el sandbox de tarea. No se cambia código ni se añade una dependencia funcional fuera de esta fase.

Se repite la regresión requerida con los 23 módulos de terceros y los dos ajustes propios de esta fase. Se mantienen aparte los 20 tests propios verdes sobre el sandbox completo.

```bash
phase2b_modules=(sale_order_type sale_order_type_ux sale_order_type_user_default sale_order_line_number sale_ux sale_stock_ux purchase_ux purchase_stock_ux purchase_global_discount l10n_ar_purchase l10n_ar_purchase_stock product_ux product_planned_price account_invoice_commission stock_picking_state base_exception portal_backend stock_ux product_stock_by_location product_replenishment_cost base_bg account_multicompany_ux base_company_dependent)
dw test sky_demo loc_ar_2b -m "${phase2b_modules[@]}" sky_product_ux sky_stock_ux --fresh --demo -q
# A continuación, misma instalación sin ajustes propios de esta fase:
dw test sky_demo loc_ar_2b -m "${phase2b_modules[@]}" --fresh --demo -q
```

En la comparación, “upstream puro” significa los 23 módulos nuevos exactos de los commits aprobados, sin instalar módulos `sky_*` ni `fix_change_multicompany`. Las dependencias anteriores conservan la pila aprobada de fases previas, como en 2a. No se reemplaza esa pila con versiones nuevas.

Ejecución integrada de esta fase: **386 tests, 0 fallos, 1 error**, rc=1. Log `test-loc_ar_2b-fresh-20261129-014351.log`. Los dos tests propios de esta fase pasan; la única incidencia es `sale_order_type.TestSaleOrderType.setUpClass`.

Comparación terminada:

| Ejecución | Tests | Fallos | Errores | rc |
|---|---:|---:|---:|---:|
| 23 terceros + sky_product_ux/sky_stock_ux | 386 | 0 | 1 | 1 |
| 23 terceros sin sky_* ni fix_change_multicompany | 384 | 0 | 1 | 1 |

Log upstream `test-loc_ar_2b-fresh-20261129-015430.log`. Mismo único error `setUpClass (odoo.addons.sale_order_type.tests.test_sale_order_type.TestSaleOrderType)` y **traceback idéntico**, incluida la incompatibilidad entre `My Company (San Francisco)` y el diario de `(AR) Exento`. La búsqueda del fixture OCA en `test_sale_order_type.py:46` no filtra por empresa. No se modifica el fixture vendorizado.

**Cero incidencias adicionales de integración**. La diferencia de dos tests corresponde a los dos tests propios de esta fase, ambos aprobados. Se verificó por `dw psql` que los cinco módulos `sky_*` y `fix_change_multicompany` permanecen `uninstalled` en upstream. Identidades y conteos en `loc_ar_2b_comparison.json`.

Comprobación final del sandbox principal: neutralizado, homologación, únicamente cron 1 activo; cero correo saliente/excepción, tickets fiscales, gateways sin neutralizar y tokens IAP. No hubo push.

Estas suites conservan rc=1 por el error upstream; la tarea queda implementada para revisión, sin afirmar que la suite de terceros está verde.

## Revisión pendiente

Revisión Claude y pruebas de navegador de §6, incluido ensayo del instalador en `deploy_rehearsal` (criterio 18). Esta validación en el sandbox de tarea no sustituye ese ensayo ni autoriza merge/despliegue.
