# Recibos de cobro con múltiples medios de pago (Odoo 19)

Agrupa en un único recibo numerado varios pagos de un mismo cliente
(transferencia con retenciones, cheques / e-cheq, efectivo) e imprime un PDF con:

- Comprobantes cancelados (importe, monto imputado y saldo)
- Detalle de medios de pago, con número, banco y vencimiento de cada cheque / e-cheq
- Retenciones con número de certificado y base imponible
- Total de medios de pago, total de retenciones y total cancelado (también en letras)

También sirve para proveedores: genera Órdenes de pago con numeración propia.

No modifica la contabilidad: solo agrupa pagos que ya registró Odoo.

## Instalación en Odoo.sh

1. Copiá la carpeta `ar_payment_receipt` en la raíz de tu repositorio (o en la
   carpeta de módulos que tengas configurada).
2. Hacé commit y push a una rama **staging**.
3. En la base de staging: Aplicaciones › Actualizar lista de aplicaciones,
   buscá "Recibos de cobro" e instalá.
4. Probalo y, si está todo bien, mergeá a producción e instalalo allí.

## Uso

1. Registrá un pago por cada medio contra la factura (Registrar pago):
   - Banco: transferencia + retenciones (grilla de retenciones de `l10n_ar_withholding`)
   - Cheques de terceros: el e-cheq (número, banco, fecha de pago)
   - Efectivo: el saldo
2. Contabilidad › Clientes › Pagos: seleccioná esos pagos ›
   Acciones › **Agrupar en recibo**.
   (Alternativa: Contabilidad › Clientes › **Recibos** › Nuevo, y agregás los pagos.)
3. **Confirmar** asigna el número (RC 0001-00000001…) e **Imprimir** genera el PDF.

Desde la factura y desde cada pago hay un botón para abrir el recibo.

## Configuración opcional

- Numeración: Ajustes › Técnico › Secuencias, buscá "Recibos de cobro" /
  "Órdenes de pago" (prefijo y próximo número). Requiere el modo desarrollador.
- Para que el importe en letras diga "Pesos": Contabilidad › Configuración ›
  Monedas › ARS › Unidad monetaria = "Pesos".

## Reglas

- Todos los pagos del recibo tienen que ser del mismo cliente (o sus contactos),
  de la misma moneda y compañía, y estar confirmados.
- Un pago no puede estar en dos recibos activos.
- Un recibo confirmado no se borra: se cancela (queda como ANULADO).
