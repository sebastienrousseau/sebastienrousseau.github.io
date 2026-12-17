---
title: "Automatizar la creación de archivos de pago conformes con ISO 20022 con Pain001"
subtitle: "Pain001: la biblioteca Python de código abierto que simplifica el cumplimiento de ISO 20022"
description: "Automatice la creación de archivos de pago pain.001 conformes con ISO 20022 a partir de CSV o SQLite con Pain001, la biblioteca Python de código abierto."
date: "September 29, 2023"
language: "es-ES"
locale: "es_ES"
banner: "https://cloudcdn.pro/stocks/images/andrea-de-santis-T3Qen8vVgRc.webp"
banner_alt: "Un edificio muy alto perforado con numerosas aberturas"
keywords: "ISO 20022, pain.001, Pain001, Python, pagos, automatización, CBPR+, HVPS+, SEPA, cumplimiento, transferencias"
---


> **Resumen ejecutivo / Puntos clave**
>
> - **ISO 20022 pain.001** (CustomerCreditTransferInitiation) es el formato de mensaje XML estructurado que se utiliza para iniciar transferencias de crédito en el marco de la SEPA (reglamento EPC SCT) y del CBPR+ (norma de mensajería transfronteriza de SWIFT, obligatoria para los bancos corresponsales a partir de noviembre de 2025).
> - **[pain001 ⧉][00]** lee los datos de pago desde un archivo CSV o SQLite, asigna las filas a la jerarquía de mensajes pain.001.001.09 (GrpHdr → PmtInf → CdtTrfTxInf), y genera un archivo XML conforme mediante un generador basado en plantillas: tres líneas de Python desde los datos hasta el XML validado.
> - **La validación XSD** se ejecuta en cada archivo generado antes de que se escriba la salida; la biblioteca genera una excepción descriptiva en la que se identifica el elemento defectuoso, la cardinalidad o la discrepancia de tipos, de modo que los errores se detectan en el momento de la generación y no en el momento del envío al banco.
> - **Los valores de CtrlSum y NbOfTxs** se calculan a partir del conjunto de transacciones, no se introducen manualmente, lo que elimina la causa más habitual de rechazo de archivos de pago en las pasarelas de procesamiento de SEPA y CBPR+.
> - A través del parámetro `message_type` se admiten tanto las variantes de mensaje **de la transferencia SEPA** (en euros, dentro de la zona SEPA) como **las de CBPR+** (transfronterizas y multidivisa), y las diferencias en la validación a nivel de campo se gestionan internamente.

[**pain001 ⧉**][00] es una biblioteca de código abierto en Python destinada a generar archivos de iniciación de pagos según la norma ISO 20022. Lee los datos de pago a partir de una entrada estructurada (CSV o SQLite), valida los datos, genera un documento XML «pain.001.001.09» conforme a la norma y valida el resultado con respecto al esquema XSD de la norma ISO 20022, todo ello con una sola llamada a una función.

En este artículo se describe la estructura del mensaje ISO 20022 «pain.001», cómo «pain001» asigna los datos de entrada a los elementos del mensaje, el proceso de validación y las opciones de configuración «SEPA» frente a «CBPR+».

## Estructura del mensaje ISO 20022 pain.001

El mensaje ISO 20022 pain.001.001.09 (CustomerCreditTransferInitiation) consta de tres niveles:

**GrpHdr** (encabezado de grupo): uno por archivo:

| Elemento | Descripción | Ejemplo |
|---|---|---|
| `MsgId` | Identificador único del mensaje | `ACME20240115-001` |
| `CreDtTm` | Fecha y hora de creación | `2024-01-15T09:00:00` |
| `NbOfTxs` | Número total de transacciones | `3` |
| `CtrlSum` | Suma de todos los importes indicados | `15000.00` |
| `InitgPty/Nm` | Nombre de la parte demandante | `Acme Corp` |

**PmtInf** (Información de pago): uno o varios por archivo; agrupa las transacciones por cuenta del deudor y fecha de pago:

| Elemento | Descripción |
|---|---|
| `PmtInfId` | Identificador de la información de pago |
| `PmtMtd` | Forma de pago: siempre `TRF` para la transferencia bancaria |
| `ReqdExctnDt/Dt` | Fecha de ejecución solicitada |
| `Dbtr/Nm` | Nombre del deudor (remitente) |
| `DbtrAcct/Id/IBAN` | IBAN del deudor |
| `DbtrAgt/FinInstnId/BICFI` | Código BIC del banco deudor |

**CdtTrfTxInf** (Información sobre la transacción de transferencia de crédito): uno o varios por cada bloque PmtInf:

| Elemento | Descripción |
|---|---|
| `PmtId/EndToEndId` | Referencia de extremo a extremo (que se mantiene a lo largo de toda la cadena) |
| `Amt/InstdAmt` | Importe indicado con el atributo de moneda |
| `CdtrAgt/FinInstnId/BICFI` | Código BIC del banco acreedor |
| `Cdtr/Nm` | Nombre del acreedor (administrador concursal) |
| `CdtrAcct/Id/IBAN` | IBAN del acreedor |
| `RmtInf/Ustrd` | Información no estructurada sobre las remesas (referencia de factura, etc.) |

## Generación de XML a partir de CSV

Una invocación de «minimal pain001»:

```python
from pain001 import create_xml_v9

create_xml_v9(
    data_file="payments.csv",
    data_file_type="csv",
    xml_file_path="output/pain001.xml"
)
```

El archivo CSV asigna los nombres de las columnas a los campos del mensaje. Un ejemplo sencillo:

```csv
id,date,nb_of_txs,ctrl_sum,initiating_party_name,debtor_name,debtor_account_IBAN,debtor_agent_BIC,creditor_name,creditor_account_IBAN,creditor_agent_BIC,instd_amt,instd_amt_ccy,end_to_end_id,remittance_info
1,2024-01-15,1,1000.00,Acme Corp,Acme Corp,GB29NWBK60161331926819,NWBKGB2L,Supplier Ltd,DE89370400440532013000,COBADEFFXXX,1000.00,EUR,ACME20240115001,INV-2024-0042
```

La biblioteca lee `ctrl_sum` y `nb_of_txs` de la fila del archivo CSV en el caso de los archivos de una sola fila. En el caso de los archivos de varias filas (varias transacciones en un mismo lote), pain001 calcula estos valores a partir del conjunto de transacciones en lugar de basarse en los valores introducidos, lo que evita discrepancias.

La interfaz de SQLite utiliza la misma convención para los nombres de las columnas. Introduzca `data_file_type="sqlite"` y la ruta de acceso a un archivo de base de datos SQLite `data_file`; pain001 lee la tabla `payment` de forma predeterminada.

## Estructura XML generada

Un documento «pain.001.001.09» correctamente generado para la fila del archivo CSV anterior:

```xml
<Document xmlns="urn:iso:std:iso:20022:tech:xsd:pain.001.001.09">
  <CstmrCdtTrfInitn>
    <GrpHdr>
      <MsgId>ACME20240115-001</MsgId>
      <CreDtTm>2024-01-15T09:00:00</CreDtTm>
      <NbOfTxs>1</NbOfTxs>
      <CtrlSum>1000.00</CtrlSum>
      <InitgPty><Nm>Acme Corp</Nm></InitgPty>
    </GrpHdr>
    <PmtInf>
      <PmtInfId>ACME20240115-PMT-001</PmtInfId>
      <PmtMtd>TRF</PmtMtd>
      <ReqdExctnDt><Dt>2024-01-16</Dt></ReqdExctnDt>
      <Dbtr><Nm>Acme Corp</Nm></Dbtr>
      <DbtrAcct><Id><IBAN>GB29NWBK60161331926819</IBAN></Id></DbtrAcct>
      <DbtrAgt><FinInstnId><BICFI>NWBKGB2L</BICFI></FinInstnId></DbtrAgt>
      <CdtTrfTxInf>
        <PmtId><EndToEndId>ACME20240115001</EndToEndId></PmtId>
        <Amt><InstdAmt Ccy="EUR">1000.00</InstdAmt></Amt>
        <CdtrAgt><FinInstnId><BICFI>COBADEFFXXX</BICFI></FinInstnId></CdtrAgt>
        <Cdtr><Nm>Supplier Ltd</Nm></Cdtr>
        <CdtrAcct><Id><IBAN>DE89370400440532013000</IBAN></Id></CdtrAcct>
        <RmtInf><Ustrd>INV-2024-0042</Ustrd></RmtInf>
      </CdtTrfTxInf>
    </PmtInf>
  </CstmrCdtTrfInitn>
</Document>
```

## Proceso de validación XSD

Tras la generación, pain001 valida el resultado según el esquema XSD ISO 20022 pain.001.001.09. Las comprobaciones de validación son las siguientes:

- **Presencia obligatoria de elementos**: GrpHdr/MsgId, GrpHdr/CreDtTm, GrpHdr/NbOfTxs y GrpHdr/CtrlSum son todos obligatorios; la ausencia de cualquiera de ellos da lugar a un error de validación.
- **Restricciones de formato**: formato IBAN, formato BIC (8 u 11 caracteres), precisión del importe (máximo 18 dígitos, 5 decimales).
- **Cardinalidad**: al menos un `CdtTrfTxInf` por cada `PmtInf`; al menos un `PmtInf` por cada documento.
- **Valores de enumeración**: `PmtMtd` debe ser `TRF` para las transferencias bancarias; `Ccy` debe ser un código de divisa válido según la norma ISO 4217.

Cuando falla la validación, pain001 genera un `ValidationError` con el mensaje de error de lxml en el que se identifican la expresión XPath errónea, el nombre del elemento y la restricción. De este modo, se detectan los errores de configuración en el momento de la generación, en lugar de en el momento del envío al banco, donde los códigos de rechazo suelen ser menos descriptivos.

## Configuración SEPA frente a CBPR+

La transferencia bancaria SEPA (ISO 20022, pain.001.001.09, según el reglamento EPC SCT) y el CBPR+ (norma «Cross-Border Payments and Reporting Plus» de SWIFT) utilizan el mismo esquema de mensaje, pero difieren en los conjuntos de campos obligatorios y en las restricciones de valores:

| Aspecto | SEPA SCT | CBPR+ |
|---|---|---|
| Moneda | Solo en euros | Multidivisa |
| El IBAN es obligatorio | Sí | Sí (acreedor) |
| Es obligatorio indicar el código BIC | No (código de ruta de la zona SEPA) | Sí |
| Portador de carga (`ChrgBr`) | `SLEV` | `DEBT`, `CRED` o `SHAR` |
| Ámbito de aplicación | Zona SEPA (36 países) | Red global de bancos corresponsales |

Configure el tipo de mensaje mediante el parámetro `payment_initiation_message_type`:

```python
create_xml_v9(
    data_file="payments.csv",
    data_file_type="csv",
    xml_file_path="output/pain001.xml",
    payment_initiation_message_type="pain.001.001.09"  # default; also accepts "pain.001.001.03" for legacy SEPA
)
```

El cumplimiento de la norma CBPR+ pasó a ser obligatorio para la banca corresponsal de SWIFT en noviembre de 2023 en el caso de los mensajes entrantes y en noviembre de 2025 en el de los mensajes salientes. Para generar archivos «pain.001» conformes con la norma CBPR+, es necesario que se rellene el campo BIC y que esté presente el elemento `ChrgBr`.

## Preguntas frecuentes

**¿Cuál es la diferencia entre pain.001 y pain.008?** «pain.001» (CustomerCreditTransferInitiation) inicia una transferencia de crédito: el banco del remitente realiza un cargo en la cuenta de este y abona el importe en la cuenta del destinatario. pain.008 (CustomerDirectDebitInitiation) inicia un adeudo directo: el banco del acreedor cobra los fondos al deudor. pain001: la biblioteca genera únicamente archivos pain.001.

**¿A qué versión de la norma ISO 20022 se refiere pain001?** La versión principal a la que se refiere es «pain.001.001.09», la versión requerida para CBPR+ y exigida por el EPC para las nuevas implementaciones de la SEPA. La biblioteca también es compatible con pain.001.001.03 (la versión heredada de la SEPA) a través del parámetro `payment_initiation_message_type`, para aquellas organizaciones que aún utilicen interfaces bancarias más antiguas.

**¿Puede pain001 gestionar varias cuentas de deudores en un único archivo?** Sí. Se pueden generar varios bloques `PmtInf` con diferentes IBAN de deudores agrupando las filas del CSV con distintos valores de cuentas de deudores. pain001 crea un bloque `PmtInf` por cada combinación única (IBAN del deudor, fecha de ejecución), con todas las transacciones correspondientes anidadas como elementos secundarios `CdtTrfTxInf`.

**¿Qué ocurre cuando falla la validación XSD?** pain001 genera un elemento `pain001.exceptions.ValidationError` con el mensaje de validación de lxml. El archivo XML no se guarda en el disco cuando falla la validación, por lo que solo los archivos válidos llegan a la ruta de salida. Las causas más comunes de fallo son: un IBAN con formato incorrecto, un BIC que no tiene 8 u 11 caracteres, un código de moneda que no cumple con la norma ISO 4217 o la falta de elementos obligatorios cuando falta una columna CSV requerida.

## Referencias

1. Consejo Europeo de Pagos. *Directrices de implementación del esquema de transferencias de crédito de la SEPA de cliente a banco (v1.1)*. EPC, 2023. https://www.europeanpaymentscouncil.eu/sites/default/files/kb/file/2025-10/EPC132-08%20SCT%20C2PSP%20IG%202025%20V1.0.pdf
2. SWIFT. *Directrices de uso de CBPR+: Iniciación de transferencias de crédito por parte del cliente (pain.001)*. Normas SWIFT, 2023. https://www.swift.com/standards/iso-20022/cbpr-plus-usage-guidelines
3. ISO. *ISO 20022, Servicios financieros, Esquema universal de mensajes para el sector financiero*. ISO.org, 2023. https://www.iso20022.org/
4. Rousseau, S. *pain001: Generador de archivos de pago ISO 20022*. GitHub, 2023. https://github.com/sebastienrousseau/pain001

[00]: https://pain001.com/ "pain001: Automate ISO 20022-Compliant Payment File Creation"
[01]: https://www.iso20022.org/ "ISO 20022: Universal financial industry message scheme"
