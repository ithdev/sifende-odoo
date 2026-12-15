1. Confirmá la factura y pulsá **Enviar a EDI** (solo se envían documentos publicados). El
   documento pasa a *Procesando*. Una vez enviado, los datos de pago (tipo de pago, cheque,
   tarjeta, condición de pago y vencimientos) y los datos fiscales de la pestaña
   *Facturación Electrónica* (emisión, transacción, presencia, ID de recibo, contingencia,
   remisión, autofactura, transporte con sus vehículos y entregas, y documentos asociados) ya
   no se pueden modificar. Lo mismo vale mientras un envío espera confirmación (ver el punto 3).
2. El estado se actualiza solo: *Aceptado* con el XML y el KuDE adjuntos, o *Rechazado* con
   los mensajes de SIFEN en el campo *Mensaje EDI*. Si el webhook está registrado, Sifende
   avisa a Odoo en cuanto SIFEN responde; si no, o si el aviso se pierde, lo hace el cron
   «Sifende: verificar estado de documentos» (cada 5 minutos).
   El mismo cron vuelve a consultar cada hora los documentos aceptados dentro de su plazo de
   cancelación, por si se cancelaron en Sifende y se perdió el aviso. En cada ejecución consulta
   hasta 200 documentos por conector, empezando por los que hace más tiempo no se consultan,
   sea de la empresa que sea, para que ninguna se quede sin turno.
3. Si el documento queda con *Rechazado* antes de llegar a SIFEN (por ejemplo por un campo
   obligatorio), corregí el dato y pulsá **Reintentar** (o **Enviar a EDI**): usa una clave de
   idempotencia nueva. Lo mismo vale si lo volvés a borrador y lo publicás de nuevo.
   Si queda con *Error* por un fallo de conexión o de Sifende antes de registrar el documento
   (el mensaje lo indica), **Reintentar** usa la misma clave y no se duplica; mientras tanto el
   documento no vuelve a borrador y sus datos no se modifican, para que el reintento envíe
   exactamente lo mismo. Odoo guarda la solicitud original y la reenvía tal cual: si mientras
   tanto cambiaste el contacto, el producto o la unidad de medida, esos cambios no viajan en el
   reintento y quedan para el próximo documento. Esa solicitud contiene los datos fiscales
   completos: solo la ve el administrador del sistema, aunque quien factura la reenvía igual.
   Si el reintento falla antes de llegar a Sifende (sin permisos, API key vacía, ambiente que no
   coincide), el intento sigue abierto: corregí la configuración y **Reintentar** vuelve a
   usar la misma clave y la misma solicitud.
   Si la clave venció o el resultado es indeterminado, Odoo consulta el CDC del intento
   original. Solo lo vincula si Sifende confirma el documento y el ambiente. Mientras no
   lo confirme, **Reintentar** solo consulta: verificá la emisión en el panel de Sifende.
   Si el *Error* es un fallo definitivo del envío a SIFEN, el documento ya tiene CDC y número
   tomados: **Reintentar** no lo reemite y muestra el procedimiento. Reintentá el lote desde el
   panel de Sifende o pedíselo a soporte; Odoo consulta el documento cada hora y lo actualiza solo
   (*Procesando* y luego *Aceptado*) cuando vuelve a procesarse con el mismo CDC.
4. En una nota de crédito o de débito, elegí el *Motivo de emisión* en la pestaña
   *Facturación electrónica*. El documento asociado se completa solo con el CDC de la factura
   de origen cuando esta ya lo tiene. En una nota de remisión, indicá también el responsable de la
   emisión y los kilómetros del recorrido.
5. Si una factura o autofactura al contado se paga con *Cheque* (*Tipo de Pago* en la pestaña
   *Facturación electrónica*), completá el número del cheque (solo dígitos, hasta 8) y el banco
   (de 4 a 20 caracteres): Sifende los exige. Con tarjeta, la *Marca de la tarjeta* es
   obligatoria (*Otra* si no figura en la lista).
6. Si SIFEN rechaza un documento ya enviado (*Rechazado* con el CDC cargado), Sifende no
   permite reenviar ese número ni con los mismos datos, y **Reintentar** muestra el
   procedimiento en lugar de enviar. Si el número ya está inutilizado, no repitas el evento.
   Si está programado, en proceso o sin confirmar, esperá la actualización del cron.
   Si la inutilización fue rechazada, revisá el motivo en Sifende.
   Solo si no hay evento, con el rol *Contabilidad > Administrador*, abrí
   *Facturación Electrónica > Inutilización de números* (dentro de la aplicación de
   Facturación o Contabilidad), creá la inutilización con el timbrado y el número del
   documento rechazado, y pulsá **Enviar al SIFEN**. Luego pulsá **Restablecer a borrador**
   y **Cancelar** en el documento rechazado y emití uno nuevo, que recibe el número siguiente.
   Odoo solo permite inutilizar números sin documento o de documentos rechazados. Si Sifende
   no respondió, **Enviar al SIFEN** reenvía la misma solicitud que Odoo guardó,
   aunque mientras tanto cambie el timbrado o su serie; el rango y el motivo no se pueden
   cambiar. Para pedir otro rango, eliminá la inutilización y creá una nueva.
   La numeración nunca reutiliza un número inutilizado: con una inutilización aceptada, o
   enviada y todavía sin confirmar por Sifende, el siguiente documento salta al número que
   sigue al rango. Las rechazadas y los borradores sin enviar no cuentan.
7. Para cancelar un documento aceptado, pulsá **Cancelar EDI**: se abre el asistente
   «Cancelar documento electrónico», donde se escribe el motivo (se envía a SIFEN) y se
   confirma con **Cancelar Documento**. Hace falta el rol *Contabilidad > Facturación* y
   estar dentro del plazo que valida Odoo (48 horas las facturas y autofacturas, 7 días las
   notas). Si Sifende no respondió, al volver a abrir el asistente aparece el motivo original,
   que no se puede cambiar: se reenvía tal cual con la misma clave. En SANDBOX Sifende no
   admite cancelaciones: el botón no aparece y Odoo avisa si se intenta por otra vía.
   Si la clave de una cancelación o inutilización venció o el resultado es indeterminado,
   Odoo bloquea el reenvío. Verificá el evento en Sifende antes de volver a operar.
8. Con el documento *Aceptado*, **Imprimir** (el botón y los reportes del menú) entrega el KuDE
   que genera Sifende, con el CDC y el QR, en lugar del PDF estándar de Odoo. **Enviar** manda
   por correo el KuDE, tal como lo entregó Sifende, y el XML firmado (si todavía no están
   descargados, Odoo los trae de Sifende; si Sifende aún no los entrega, muestra un aviso y se
   puede reintentar).
   Mientras el documento no esté *Aceptado* (borrador, procesando, rechazado o con error),
   **Enviar** avisa que todavía no hay comprobante fiscal. **Imprimir** sigue imprimiendo el PDF
   de Odoo, pero con el aviso «Sin validez fiscal». Si el documento fue *Cancelado*, **Enviar**
   no manda el KuDE y **Imprimir** muestra el aviso de documento cancelado; lo mismo entregan
   el portal del cliente y el menú *Imprimir > PDF*, y el KuDE y el XML originales siguen
   guardados para archivo. El envío automático o por lotes tampoco manda una proforma de un
   documento que no está *Aceptado*: queda sin enviar y el motivo en el chatter. Las facturas de
   proveedor y las de otros proveedores de EDI conservan el comportamiento estándar de Odoo.

9. Los pagos, las cuotas y el XML respetan el total de Odoo. En PYG, Gs. 107.437 se emiten
   por Gs. 107.437. Si configuraste un ajuste de efectivo hacia abajo a múltiplos de 50,
   se declaran Gs. 37 de ajuste y se cobran Gs. 107.400. Los ajustes incompatibles con
   Sifende bloquean el envío. El ajuste en guaraníes no se aplica a otras monedas.
10. Si el número ya está en uso, Odoo intenta recuperar el CDC del mismo documento.
   Para un conflicto anterior, pulsá **Reintentar** si está disponible. Si el número
   corresponde a otro documento, subí
   *Número Desde* del timbrado al siguiente número libre del punto (panel de Sifende >
   Numeración) y pulsá **Renumerar**: el documento toma el siguiente número libre, nunca uno que
   Sifende ya informó, y se envía de nuevo con **Enviar a EDI**.
11. En una autofactura, el tipo y el número de la constancia de la sección *Autofactura* se
   agregan solos como documento asociado al confirmar o enviar: no hace falta cargarlos otra vez
   en *Documentos asociados*. Sifende recibe solo el tipo; el número y el código de control
   quedan en Odoo. La autofactura solo admite pago al contado: con un plazo de pago o en
   cuotas, el envío se frena con un error.
12. Todas las líneas del documento necesitan producto: Sifende toma de él el código y el NCM. En
   una nota de remisión, el campo *Datos de transporte* ofrece solo los transportes sin
   documento o del propio documento.
13. El título del documento, el asunto del correo y el nombre del PDF muestran el tipo y el número
   fiscal (por ejemplo, *Nota de Débito 001-001-0000101*). El número interno de Odoo
   (*FE 00000027*) es la secuencia contable del diario y no se modifica.
14. Si Sifende responde que falta configuración (datos del contribuyente, timbrado o certificado
   sin vigencia), el documento queda en *Error*, no en *Rechazado*: el mensaje indica qué
   corregir en el panel de Sifende; luego pulsá **Reintentar**.
15. Si Sifende no responde al cancelar un documento o al enviar una inutilización, volvé a
   intentarlo: Odoo reenvía la misma solicitud guardada y no se duplica el evento. *Probar conexión*
   avisa de los puntos de expedición inactivos, y *Registrar webhook*, de un webhook
   desactivado en Sifende.
16. Si el contacto no tiene departamento ni una ciudad que Sifende reconozca, la factura y las
   notas se emiten sin la dirección del receptor, porque SIFEN la rechaza sin ciudad. La nota
   de remisión sí la exige: elegí la *Ciudad SIFEN* en el contacto.
17. En un transporte aéreo, cada vehículo necesita su *Número de vuelo* (6 caracteres), que
   aparece en la lista de vehículos al elegir la modalidad *Aéreo*.
18. Cada línea del documento lleva un solo impuesto porcentual de IVA (10 %, 5 % o exento). Sifende
   no puede representar un grupo de impuestos, un importe fijo ni varios impuestos en la misma
   línea: Odoo lo avisa antes de enviar, sin llamar a Sifende, y hay que reemplazarlos por el
   impuesto de IVA que corresponda.
19. El timbrado, el establecimiento y el punto de expedición que se envían a SIFEN son los del
   *Timbrado* del documento (el mismo que da su número), no los del diario: si elegís a mano otro
   timbrado, o si renovás el del diario después de publicar, el documento sigue saliendo con el
   que se le asignó. Antes de enviar, Odoo exige que ese timbrado sea de la empresa y del tipo de
   documento y que esté vigente.

La vista previa del XML y del QR no está disponible: Sifende no genera documentos sin
emitirlos.
