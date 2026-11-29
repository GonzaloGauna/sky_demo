# Ejemplos PDF · bloque 3b

Emisor: CLUB ARGENTINO DE SKI. Cliente/proveedor, producto, pedidos, recepción,
remito del proveedor y autorizaciones son de prueba. El CUIT del tercero es
sintético y se valida únicamente por checksum. No se consultan ARCA ni ARBA.

Los trece PDF se generan en una transacción que termina con rollback; no quedan
registros de prueba en la base. El preimpreso se muestra sin el papel de imprenta,
con las coordenadas de la referencia v16. La factura permanece en borrador con
CAE ficticio 12345678901234 y vencimiento 31/12/2030.

| Informe | Archivo | Páginas |
|---|---|---:|
| Factura argentina con QR y CAE | [factura.pdf](factura.pdf) | 1 |
| Pedido confirmado S00999 | [pedido.pdf](pedido.pdf) | 1 |
| Comprobante de entrega, original y duplicado | [remito.pdf](remito.pdf) | 2 |
| Remito preimpreso (acción propia) | [preimpreso.pdf](preimpreso.pdf) | 1 |
| Operaciones A4 apaisado | [operaciones.pdf](operaciones.pdf) | 1 |
| Albarán desde venta | [albaran_venta.pdf](albaran_venta.pdf) | 1 |
| Compra P00999 apaisada | [compra.pdf](compra.pdf) | 1 |
| Recibo con usuario creador | [recibo.pdf](recibo.pdf) | 1 |
| INV-04: remito de recepción | [recepcion.pdf](recepcion.pdf) | 1 |
| Presupuesto en borrador S00998 | [presupuesto.pdf](presupuesto.pdf) | 1 |
| Preimpreso desde acción nativa, dos copias | [preimpreso_desde_entrega.pdf](preimpreso_desde_entrega.pdf) | 2 |
| Operaciones de once líneas, dos hojas | [operaciones_paginado.pdf](operaciones_paginado.pdf) | 2 |
| Preimpreso de once líneas, dos hojas por copia | [preimpreso_paginado.pdf](preimpreso_paginado.pdf) | 4 |

Reproducción desde el worktree:

```bash
dw up sky_demo loc_ar_3
dw shell sky_demo loc_ar_3 < scripts/loc_ar_rev2/check_loc_ar_3b.py
```

El guion exige la BD de tarea neutralizada, homologación y COT vacío. Bloquea
requests, usa el HTTP interno de Odoo para recursos locales y revierte también
la configuración temporal del tipo de operación. Comprueba CAE dentro del PDF,
remito del proveedor, creador del recibo, paginación física y conteo de hojas.
`index.json` registra acción, tamaño y páginas de cada archivo.
