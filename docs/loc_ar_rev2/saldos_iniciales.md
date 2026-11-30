# Carga de saldos iniciales

La carga se hace una sola vez por empresa, con una fecha de corte acordada con
Contabilidad. Prepare una copia de los saldos del sistema anterior y compare los
totales por cuenta y moneda antes de comenzar. Los ejemplos de esta guía son ficticios.

## 1. Preparación

1. Seleccione una sola empresa como empresa actual.
2. Confirme con Contabilidad la fecha y la cuenta transitoria de apertura. Debe
   ser una cuenta activa de esa empresa, sin moneda fija y distinta de las cuentas
   de clientes, proveedores y cheques. No elija una cuenta de resultados por su cuenta.
3. Dé de alta previamente los clientes, proveedores, bancos, monedas y diarios.
   No se crean maestros automáticamente al importar.
4. Compruebe los saldos en moneda original y en moneda de la empresa. Para moneda
   extranjera, configure previamente las cotizaciones de las fechas de recepción.

## 2. Cheques pendientes

Se necesita permiso de administrador de Contabilidad. Abra
**Contabilidad → Acciones → Importar saldos iniciales de cheques**.
Seleccione la cuenta de apertura y pulse **Descargar plantilla Excel**.

La plantilla contiene dos hojas. Mantenga sus nombres y las cabeceras, y use una
fila por cheque desde la fila 2. Puede dejar una hoja vacía. No use fórmulas ni
filas de totales; pegue valores. Las fechas se escriben como `2026-11-30` o como
fechas de Excel. El importe debe ser un número positivo, sin símbolo monetario.
Mantenga los identificadores como texto para conservar los ceros iniciales.

### Cheques de terceros

Cargue únicamente cheques recibidos que todavía estén en cartera:

| Columna | Qué cargar |
|---|---|
| Fecha de recepción | Fecha original en que se recibió el cheque |
| Cliente | CUIT, con o sin guiones, o nombre exacto y único del cliente |
| Banco emisor | Código bancario argentino o nombre exacto y único del banco |
| Número | Número del cheque, conservando sus ceros |
| Fecha de pago | Vencimiento, igual o posterior a la recepción |
| Importe | Importe nominal positivo |
| Moneda | Código de moneda activa, por ejemplo ARS |
| Diario de cartera | Código o nombre exacto y único del diario donde queda el cheque |

El cliente debe tener CUIT. Esta plantilla identifica al librador con el CUIT de
ese cliente; si el librador es distinto, no cargue un CUIT ajeno para sortear la
validación: revise el caso con Contabilidad. El diario debe tener un único método
«Nuevos cheques de terceros», con su cuenta pendiente configurada. Para que se
vean como cartera, debe permitir además operar cheques de terceros existentes.

### Cheques propios

Cargue únicamente cheques ya emitidos que todavía no se hayan debitado:

| Columna | Qué cargar |
|---|---|
| Fecha de emisión | Fecha original de emisión |
| Proveedor | CUIT o nombre exacto y único del proveedor |
| Chequera/diario | Código o nombre exacto del diario bancario emisor; también `CÓDIGO_DIARIO/Nombre de chequera` |
| Número | Número del cheque, conservando sus ceros |
| Fecha de pago | Vencimiento, igual o posterior a la emisión |
| Importe | Importe nominal positivo |
| Debitar a banco | Código o nombre exacto del banco que pagará el cheque |

Si el diario tiene varias chequeras con cuenta configurada, indique
`CÓDIGO_DIARIO/Nombre de chequera` en lugar del diario solo. También puede usar
el nombre exacto de la chequera si es único.

La moneda del propio es la del diario emisor, o la de la empresa si el diario no
fija otra. El diario emisor debe permitir «Agregar fecha de débito», y el
método de la chequera elegida debe tener una cuenta de cheques pendientes conciliable. El banco
de débito debe ser de la misma empresa y tener su cuenta bancaria configurada.
Puede ser distinto del diario emisor. Su moneda debe ser compatible con el cheque.

### Validar e importar

1. Suba el XLSX y pulse **Validar archivo**. Lea el número de filas válidas y los
   errores, identificados por hoja y fila. Validar no crea cheques ni asientos.
2. Corrija todos los errores en Excel, guarde y vuelva a subir el archivo.
3. Pulse **Importar todo**. Se vuelve a validar el archivo completo. Si hay un
   error no se importa ninguna fila. Si falla una restricción al contabilizar,
   también se revierte todo el lote y se informa la fila que lo produjo.
4. Con el mensaje de importación completada, revise los cheques de terceros en
   cartera y los propios emitidos pendientes. Cada fila genera un cobro o pago
   contabilizado, con contrapartida en la cuenta de apertura elegida; no crea
   deuda pendiente de clientes o proveedores.
5. Compare cantidades, importes y asientos con su listado original. No vuelva a
   cargar el mismo archivo. La detección de duplicados rechaza números repetidos
   dentro del mismo diario, tipo y banco emisor (en propios, por chequera).

Los propios muestran **Debitar a banco** en su ficha y lista. Al seleccionar un
cheque y pulsar **Debitar cheque**, se propone ese banco. Confirme la fecha y el
banco antes de aceptar: la confirmación contabiliza el débito y cancela el apunte
pendiente de ese cheque. Si selecciona cheques con bancos distintos, debítelos en
lotes separados o elija conscientemente un banco para todo el lote.

## 3. Clientes, proveedores y otras cuentas

Se utiliza el importador estándar de **asientos contables**, no este asistente.
La plantilla de ejemplo es [saldos_iniciales_ejemplo.csv](saldos_iniciales_ejemplo.csv).
Son nombres y códigos ficticios: reemplácelos por los de su empresa. Cree primero
un asiento borrador de ejemplo en el diario de apertura y expórtelo con los campos
que ofrece su instalación; así podrá comprobar el formato y el mapeo del importador.

Desde la lista de asientos, use **Importar registros** y asigne las columnas:
referencia, fecha, diario, líneas/cuenta, líneas/contacto, líneas/etiqueta,
líneas/débito y líneas/crédito. Los títulos del CSV describen esos campos; si no
se detectan automáticamente, selecciónelos manualmente. Las filas sin referencia,
fecha ni diario continúan el mismo asiento. Use **Probar** antes de importar.
Los códigos de cuenta y el código/nombre de diario deben existir y ser únicos.

- Cliente deudor: débito en su cuenta por cobrar con el contacto correspondiente;
  crédito en apertura.
- Proveedor acreedor: crédito en su cuenta por pagar con el contacto correspondiente;
  débito en apertura.
- Otras cuentas: saldo deudor al débito y acreedor al crédito, contra apertura.
- Para cuentas conciliables, conviene una línea por documento pendiente, con su
  referencia y vencimiento, para poder conciliar los cobros y pagos posteriores.
- Para moneda extranjera, añada moneda e importe en moneda a cada línea según
  el formato exportado. Débito/crédito expresan moneda de la empresa. Contabilidad
  debe revisar la conversión y los tipos de cambio antes de publicar el asiento.

Revise el borrador y compruebe que el total de débitos coincide con el de créditos.
Contabilice solo después del control. No duplique las cuentas de cheques ya
cargadas por el asistente dentro del asiento general. La cuenta de apertura debe
quedar con el saldo previsto por Contabilidad al terminar todas las cargas.
