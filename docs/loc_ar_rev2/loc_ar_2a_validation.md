# Validación automática loc_ar_2a — 2026-11-28

Código: rama `task/loc_ar_2a`. Sandbox `sky_demo__loc_ar_2a`, ARCA en homologación.

## Implementación y sandbox

- `dw update sky_demo loc_ar_2a -m l10n_ar_fiscal_ws_reports account_fiscal_year l10n_ar_payment_bundle account_cashbox_bundle l10n_latam_check_ux sky_l10n_ar_ux`: rc=0, sin log ERROR/CRITICAL.
- Instalación previa de los cinco módulos nuevos con `dw test --install --tags /sky_l10n_ar_ux`: rc=0.
- `dw test sky_demo loc_ar_2a -m sky_l10n_ar_ux -q`: rc=0, **6/6**. Log `runtime/sky_demo/logs/test-loc_ar_2a-20261128-183723.log`.
- `verify_install.py` mediante `dw shell`: **LOC_AR_REV2_OK: 32/32**. Se adaptó exclusivamente en memoria el assert del nombre de BD a la tarea; el archivo conserva la restricción del servidor. No se ejecutó el instalador del servidor en este entorno.
- Diario bundle creado en empresa 2: id 92, «Pagos múltiples», código `CSH4`.
- Los tres módulos ADHOC nuevos coinciden byte a byte con `account-payment@0603a5fe7cdb8356560818312a366fb3b59dab61`.

## Regresión limpia con demo

```bash
dw test sky_demo loc_ar_2a -m account_payment_pro l10n_ar_tax account_payment_pro_receiptbook account_cashbox sky_account_menu sky_l10n_ar_ux l10n_ar_payment_bundle l10n_latam_check_ux --fresh --demo -q
```

Resultado: rc=1, **401 tests, 10 fallos y 10 errores**. Log `runtime/sky_demo/logs/test-loc_ar_2a-fresh-20261128-183802.log`.
Las cifras por módulo siguientes cuentan incidencias, incluidos subtests; las estadísticas internas de Odoo incluyen además preparaciones de clases.

| Módulo | Fallos | Errores |
|---|---:|---:|
| account_cashbox | 0 | 1 |
| account_payment_pro | 8 | 2 |
| l10n_ar_tax | 1 | 2 |
| account_payment_pro_receiptbook | 0 | 0 |
| sky_account_menu | 0 | 0 |
| sky_l10n_ar_ux | 0 | 0 |
| l10n_ar_payment_bundle | 1 | 2 |
| l10n_latam_check_ux | 0 | 3 |

Comparación contra R7/R8 de `specs/loc_ar_rev2.review.md`, con las identidades exactas del log de R8 `test-loc_ar_rev2-fresh-20261120-194329.log`: **ningún fallo nuevo en los seis módulos de regresión del criterio 10**. Las 14 incidencias que persisten en los módulos anteriores figuran en esa referencia:

- `account_cashbox`: `TestCashboxAllowedUsersViewPayments.test_viewer_can_see_sessions_and_payments`.
- `account_payment_pro`: `TestChecksPaymentPro.test_amount_can_be_written_on_a_multi_check_payment_with_a_draft_move`.
- `account_payment_pro`: `TestChecksPaymentPro.test_writing_amount_on_two_payments_at_once`.
- `account_payment_pro`: `TestOwnCheckCurrency.test_a_check_in_the_same_currency_as_the_bill_books_no_exchange_difference [la factura queda saldada (en proceso de pago hasta que se debite el cheque)]`.
- `l10n_ar_tax`: `TestOwnCheckNetAmount.test_own_check_with_withholding_settles_the_invoice_in_a_single_declared_state [la factura queda en un único estado declarado: in_payment]`.
- `account_payment_pro`: `TestPartnerLedgerSign.test_customer_receipt_and_vendor_payment_net_the_debt_with_the_right_sign [cliente: el cobro resta la deuda, no la suma]`.
- `account_payment_pro`: `TestPartnerLedgerSign.test_customer_receipt_and_vendor_payment_net_the_debt_with_the_right_sign [proveedor: el pago resta la deuda, no la suma]`.
- `l10n_ar_tax`: `TestPaymentChecksWithholding.test_tc10_resync_en_borrador_con_retencion_y_write_off`.
- `account_payment_pro`: `TestPaymentState.test_a_foreign_currency_collection_with_exchange_difference_settles_to_paid [transitoria abierta: en proceso de pago, saldo 0 en ambas monedas]`.
- `account_payment_pro`: `TestPaymentState.test_the_invoice_is_in_payment_until_the_outstanding_account_is_reconciled [transitoria abierta: en proceso de pago, nunca pagada]`.
- `account_payment_pro`: `TestPaymentState.test_two_partial_collections_stay_in_payment_until_every_outstanding_closes [cobrada del todo pero con las dos transitorias abiertas]`.
- `account_payment_pro`: `TestPaymentState.test_two_partial_collections_stay_in_payment_until_every_outstanding_closes [una transitoria cerrada y la otra abierta: sigue en proceso]`.
- `account_payment_pro`: `TestPaymentState.test_unreconciling_the_outstanding_account_sends_the_invoice_back_to_in_payment [vuelve a en proceso de pago, con el saldo todavía en $0]`.
- `l10n_ar_tax`: `TestPerceptionBaseMinimumThreshold.test_10_cancelled_keeps_booked_perception_when_threshold_raised`.

Las seis incidencias de los módulos incorporados en esta fase:

- `l10n_ar_payment_bundle`: `TestBundleInheritedMove.test_inbound_converted_to_bundle_drops_old_move`.
- `l10n_ar_payment_bundle`: `TestBundleInheritedMove.test_outbound_converted_to_bundle_drops_old_move`.
- `l10n_ar_payment_bundle`: `TestBundleOverUnderPayment.test_payment_on_account_without_debt_selected_does_not_auto_reconcile_old_debt [el pago a cuenta postea sin exigir deuda]`.
- `l10n_latam_check_ux`: `TestCheckResetToDraft.test_removing_a_third_party_check_in_draft_rebuilds_the_entry`.
- `l10n_latam_check_ux`: `TestL10nLatamCheckUxTransfers.test_internal_transfer_own_checks_bank_to_cash`.
- `l10n_latam_check_ux`: `TestOwnChecksDraftResync.test_internal_transfer_with_several_own_checks`.

Causas observadas: reconstrucción de un pago con varias líneas de liquidez (cheques); falta de cuenta pendiente en transferencias y al convertir un pago a bundle; expectativa upstream `paid` frente a `in_process` para un bundle a cuenta.

## Comparación de los módulos nuevos con su upstream

```bash
dw test sky_demo loc_ar_2a -m account_payment_pro l10n_ar_tax account_payment_pro_receiptbook account_cashbox sky_account_menu l10n_ar_payment_bundle l10n_latam_check_ux --fresh --demo --tags /l10n_ar_payment_bundle,/l10n_latam_check_ux -q
```

Resultado: rc=1, **137 tests, 1 fallo y 5 errores**. Log `runtime/sky_demo/logs/test-loc_ar_2a-fresh-20261128-184822.log`. Las identidades de las seis incidencias coinciden exactamente con las de ambas suites en la regresión completa. Los dos módulos nuevos se ejecutaron con su código upstream puro del commit fijado, **sin instalar `sky_l10n_ar_ux`**. Las dependencias conservan la pila aprobada de fase 1 y sus parches documentados; esta comparación no sustituye esa pila por los heads actuales de terceros.

Se confirma que esas seis incidencias no las introduce el módulo UX. Permanecen como riesgos de los módulos adoptados; no se corrigieron fuera de alcance. La suite principal no tiene fallos nuevos respecto de R7/R8.

## Lint

`dw lint sky_demo loc_ar_2a`: rc=1, revisado. **98 avisos en código upstream sin modificar**: 61 F401, 4 B018, 15 E741, 18 B023. Distribución: `account_cashbox_bundle` 7, `account_fiscal_year` 5, `l10n_ar_payment_bundle` 41 y `l10n_latam_check_ux` 45.
Los hooks de espacios señalaron README/CONTRIBUTORS OCA y líneas de contexto de `local_changes.patch`; se revirtieron los cambios automáticos para conservar origen y parche aplicable. Todos los hooks sobre los archivos propios del módulo UX y `modules.json` pasan.

## Pendiente funcional

La revisión, las pruebas de navegador, la guía y el ensayo completo del instalador en `deploy_rehearsal` corresponden a Claude, según §6 de la spec. No se hizo push ni se operó sobre producción o BD base.
