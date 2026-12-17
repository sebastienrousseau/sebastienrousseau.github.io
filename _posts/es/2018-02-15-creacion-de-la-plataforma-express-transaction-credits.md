---
title: "La creación de la plataforma Express Transaction Credits"
subtitle: "Un marco completo para la próxima generación de tokens ERC-223"
description: "Desarrollar un marco completo para la próxima generación de tokens conformes a Ethereum Request for Comment mediante el estándar ERC-223."
date: "February 15, 2018"
language: "es-ES"
locale: "es_ES"
banner: "https://cloudcdn.pro/stocks/images/tarik-haiga-3637943.webp"
banner_alt: "Grandes columnas blancas"
keywords: "Ethereum, ERC-223, ERC-20, EXTC, Express Transaction Credits, blockchain, pagos, tokens, préstamos, finanzas descentralizadas"
---


![Pilares blancos gigantes](https://cloudcdn.pro/stocks/images/tarik-haiga-3637943.webp).class=\"img-fluid clearfix\"

> **Resumen ejecutivo / Puntos clave**
>
> - **El problema de fondo.** El ERC-20, el estándar dominante para tokens de Ethereum en 2018, presentaba un defecto estructural: los tokens transferidos directamente a una dirección de contrato inteligente se destruían de forma silenciosa si el contrato carecía de un gestor. Cualquier plataforma de pago basada en el ERC-20 heredaba ese riesgo ([EIP de Ethereum](https://eips.ethereum.org/EIPS/eip-20 "EIP-20: Token Standard")).
> - **ERC-223 como solución.** La norma ERC-223 exigía que los contratos destinatarios implementaran una función `tokenFallback(address, uint, bytes)`. En caso de que no existiera, la transferencia se revertía de forma atómica. No era posible que se perdieran tokens de forma silenciosa ([EIP de Ethereum en GitHub](https://github.com/ethereum/EIPs/issues/223 "ERC-223 Token Standard Proposal")).
> - **Las cinco primitivas de contrato de EXTC:** identidad del token (nombre, símbolo, precisión de 18 decimales), oferta fija, transferencia conforme al estándar ERC-223, desembolso corporativo con multifirma y órdenes permanentes con bloqueo temporal basado en la altura del bloque.
> - **El mecanismo de préstamo con garantía.** Los prestatarios bloqueaban tokens EXTC en un contrato de depósito en garantía; el contrato liberaba los fondos del préstamo de forma atómica tras la recepción de la garantía, sin retrasos en la evaluación del riesgo ni necesidad de aprobación por parte del comité de crédito.
> - **Lo que reveló el experimento sobre los límites de Ethereum.** Con un rendimiento de la red principal de aproximadamente 15 TPS y unos costes de gas de entre 0,10 y 1,00 dólares por transacción en el pico alcanzado en enero de 2018, una red de pagos que procesara incluso un volumen a escala de remesas resultaba inviable, tanto desde el punto de vista económico como técnico, en la red pública de Ethereum sin una infraestructura de Capa 2.

---

## El problema de diseño: por qué el estándar ERC-20 resultaba insuficiente

El estándar ERC-20, propuesto en 2015 y formalizado en la Propuesta de Mejora de Ethereum n.º 20, definió la interfaz canónica de los tokens fungibles que impulsó el auge de las ICO entre 2017 y 2018. Sus seis funciones principales (`totalSupply`, `balanceOf`, `transfer`, `transferFrom`, `approve` y `allowance`) resultaban suficientes para la emisión y el intercambio de tokens sencillos.

Sin embargo, para una plataforma de pagos, el estándar ERC-20 presentaba un fallo crítico para el funcionamiento en producción. La función `transfer(address _to, uint256 _value)` transfería tokens a cualquier dirección, incluidas las direcciones de los contratos, sin activar ningún código en el contrato receptor. Un contrato que no estuviera programado específicamente para realizar un seguimiento de las transferencias ERC-20 entrantes no tenía forma alguna de detectarlas. Los tokens enviados de esta forma quedaban atrapados de forma permanente, sin ningún mecanismo de recuperación.

La comunidad de Ethereum estimó que, a mediados de 2018, se habían perdido de forma definitiva decenas de millones de dólares en tokens ERC-20 a través de este mecanismo. No resultaba aceptable crear una plataforma de pagos en la que las transferencias pudieran fallar de forma silenciosa y destruir los fondos de los usuarios.

## La solución ERC-223: transferencia atómica con notificación

La norma ERC-223, propuesta en el gestor de incidencias de GitHub de las EIP de Ethereum, abordó el problema de la «pérdida silenciosa» modificando los requisitos que debía cumplir una transferencia de tokens. Según la norma ERC-223, `transfer(address _to, uint256 _value, bytes _data)` comprobaba si la dirección del destinatario contenía código de contrato. En caso afirmativo, la transferencia llamaba a `_to.tokenFallback(address _from, uint256 _value, bytes _data)`.

La propiedad fundamental: si el contrato del destinatario no implementaba `tokenFallback`, toda la transacción de transferencia se revertía. No se deducían tokens del saldo del remitente. No quedaban tokens retenidos. La transferencia era atómica: o bien se completaba con la ejecución del código del destinatario, o bien fallaba por completo sin que el estado se viera alterado.

Para EXTC, esto significaba:

- **Los pagos a los contratos inteligentes eran seguros por su propio diseño.** Los contratos de depósito en garantía, las carteras multifirma y los contratos de préstamo podían recibir tokens EXTC sin ningún riesgo de que los fondos se perdieran de forma irreversible.
- **El campo `_data` permitía incluir metadatos de pago detallados.** La carga útil de bytes podía contener referencias de factura, códigos de ruta o certificados de cumplimiento, información que una simple transferencia ERC-20 no podía transmitir.
- **Los costes de gas fueron ligeramente superiores.** La llamada a `tokenFallback` supuso un aumento de entre 2.000 y 5.000 gas por transferencia, un gasto adicional insignificante a los precios del gas de 2018.

## La arquitectura de contratos de EXTC

El contrato del token EXTC era una implementación en Solidity estructurada en torno a cinco módulos:

### 1. Identidad del token

```
string public name = "Express Transaction Credits";
string public symbol = "EXTC";
uint8 public decimals = 18;
```

Dieciocho decimales proporcionaban a EXTC una precisión inferior al céntimo, lo que se ajustaba al nivel de detalle requerido para los casos de uso de micropagos y microcréditos. El símbolo `EXTC` era el identificador en cadena registrado en el contrato del token.

### 2. Oferta total fija

El suministro total se fijó en el momento de la puesta en marcha del contrato y no podía incrementarse mediante emisiones posteriores. Esta decisión de diseño convirtió a EXTC en una moneda deflacionaria: cualquier token retirado de forma permanente de la circulación, mediante operaciones irreversibles de quema, reducía el suministro sin que se produjera una reposición. El modelo de oferta fija era habitual en los diseños de tokens de pago de 2018, lo que reflejaba la hipótesis, influida por Bitcoin, de que la presión deflacionaria era una característica propia de un medio de intercambio.

### 3. Saldo y transferencia conformes con la norma ERC-223

La función de transferencia principal implementaba la interfaz ERC-223 completa. Las asignaciones de saldos internas realizaban un seguimiento de los saldos de cada dirección. El ayudante `isContract(address)` distinguía las direcciones EOA (cuentas de propiedad externa) de las direcciones de contrato para determinar si era necesario llamar a `tokenFallback`.

### 4. Pagos corporativos con múltiples firmas

Los flujos de trabajo de pagos corporativos exigían una autorización conjunta: ningún firmante podía iniciar de forma unilateral un desembolso que superara un umbral definido. El contrato EXTC implementaba un esquema de multifirma «dos de N»:

1. Un iniciador designado propuso una transferencia, especificando el destinatario, el importe y un código único.
2. Un cofirmante ha confirmado el nonce.
3. La transferencia no se llevó a cabo hasta que ambas firmas quedaron registradas en la cadena de bloques.

De este modo, se eliminó el riesgo de un único punto de fallo para las cuentas corporativas, al tiempo que se mantuvo todo el flujo de autorización en la cadena de bloques y se garantizó su auditabilidad sin necesidad de una cámara de compensación como intermediaria.

### 5. Órdenes permanentes con bloqueo temporal por altura de bloque

Los pagos recurrentes (salarios, suscripciones, cuotas de préstamos programadas) requerían una función de orden permanente. EXTC implementó esto como un bloqueo temporal: se almacenaba un registro de transferencia en el contrato con un parámetro `releaseBlock`. La transferencia no podía ejecutarse hasta que la altura del bloque de Ethereum alcanzara `releaseBlock`.

La altura del bloque como indicador temporal fue una elección pragmática en 2018. Ethereum se fijó como objetivo un intervalo entre bloques de 15 segundos, lo que convertía la altura del bloque en un indicador razonablemente fiable del tiempo real dentro de un margen de minutos. Se disponía de marcas de tiempo absolutas (`block.timestamp`), pero eran susceptibles de ser manipuladas por los mineros dentro de un margen de ±900 segundos, por lo que la altura del bloque resultaba ser la referencia más segura para los contratos financieros.

## El mecanismo de préstamos instantáneos garantizados

La primitiva de préstamo EXTC fue el componente más complejo. El diseño:

1. **El prestatario bloquea la garantía.** El prestatario llamó a `lockCollateral(uint256 _collateralAmount)`, transfiriendo tokens EXTC al depósito en garantía del contrato de préstamo mediante un ERC-223 `tokenFallback`.
2. **Comprobación del coeficiente préstamo-valor.** El contrato tomaba como referencia un coeficiente LTV preestablecido (por ejemplo, el 50 %) y calculaba el importe máximo del préstamo en función de la garantía bloqueada.
3. **Desembolso inmediato del préstamo.** Si la garantía alcanzaba el umbral mínimo, el contrato transfería de inmediato el importe del préstamo a la dirección del prestatario. Sin colas de tramitación, sin comité de crédito, sin retrasos en la liquidación.
4. **Reembolso y liberación.** Tras el reembolso, el capital más un tipo de interés fijo, el contrato liberaba la garantía y la devolvía al prestatario. En caso de impago por parte de `releaseBlock`, se activaba la liquidación automática: el contrato transfería la garantía a la dirección designada por el prestamista.

Todo el proceso se regulaba mediante un código contractual. Ninguna de las partes tenía que confiar en la otra ni recurrir a un intermediario para garantizar el cumplimiento de las condiciones.

## Lo que reveló el experimento

La arquitectura del contrato EXTC era técnicamente coherente. El estándar ERC-223 resolvió el fallo de seguridad más grave del ERC-20. Las primitivas de multifirma y bloqueo temporal se ajustaban directamente a los flujos de trabajo reales de los pagos corporativos. El mecanismo de préstamos con garantía demostró que los préstamos garantizados podían automatizarse por completo y ejecutarse de forma autónoma en la cadena de bloques.

En la práctica se pusieron de manifiesto dos limitaciones:

**Costes del gas.** En el pico alcanzado en enero de 2018, los precios del gas de Ethereum alcanzaron los 50-100 gwei, lo que hacía que una sola transferencia de un token ERC-223 costara entre 0,50 y 2,00 dólares. Para micropagos o remesas de entre 10 y 50 dólares, esas comisiones resultaban prohibitivas.

**Capacidad de procesamiento.** El límite de gas por bloque de la red principal de Ethereum a principios de 2018 era de aproximadamente 8 millones de gas. Una transferencia ERC-223 consumía entre 50 000 y 80 000 gas, aproximadamente. Por lo tanto, la red podía procesar aproximadamente entre 100 y 160 transferencias de tokens EXTC por bloque, lo que supone unas 7 a 11 por segundo con un intervalo de bloque de 15 segundos. La escala de una red de pagos, cientos o miles de transacciones por segundo, no era factible en la red pública de Ethereum sin una infraestructura de Capa 2 que aún no existía en entorno de producción.

Se trataba de limitaciones de infraestructura, no de fallos de diseño en EXTC. La lógica del contrato era correcta. La cadena de bloques subyacente aún no podía soportar un volumen de pagos a escala del sector financiero.

## Las ideas que llegaron a la fase de producción

Varios patrones de diseño de EXTC quedaron validados tras el desarrollo posterior:

**La transferencia de tokens atómicos con notificación al destinatario**, la propiedad fundamental del estándar ERC-223, se convirtió en la base del estándar ERC-777 (2019), que amplió el modelo de notificación y posteriormente se incorporó a los protocolos de préstamos DeFi. El patrón `tokenFallback` está presente en toda la arquitectura DeFi moderna.

**La autorización mediante múltiples firmas para los desembolsos corporativos**, el modelo que exige varias firmas en cadena antes de la ejecución, se convirtió en el modelo estándar para la gestión de tesorería de las DAO y las soluciones de custodia institucional. Gnosis Safe, lanzado en 2018, popularizó este modelo a gran escala.

**Los préstamos instantáneos respaldados por garantías y sin intermediarios**, el mecanismo que consiste en bloquear las garantías en una cuenta de depósito en garantía y liberar los fondos del préstamo de forma simultánea, constituyen el diseño fundamental de los protocolos de préstamo DeFi, como Compound (2018) y Aave (2020).

**Los bloqueos temporales basados en la altura del bloque para pagos programados**, el método de codificar en el contrato el momento de ejecución futura, aparecen en los contratos de devengo de tokens, en las propuestas de gobernanza diferidas y en los diseños de oráculos de precio medio ponderado en el tiempo (TWAP) en todo el ecosistema DeFi.

El experimento EXTC no alcanzó la escala de producción. La infraestructura necesaria para que el diseño fuera viable tardó entre tres y cinco años más en madurar. Las cuestiones de diseño que planteó eran las adecuadas para el año 2018.

## Preguntas frecuentes

**¿Por qué el ERC-223 nunca se impuso como estándar dominante para los tokens, a pesar de que subsanaba el defecto del ERC-20?**

El estándar ERC-223 exigía que los contratos destinatarios implementaran `tokenFallback`, lo que rompía la compatibilidad con versiones anteriores de los miles de contratos ya desplegados para los tokens ERC-20. El ecosistema ERC-20 existente era demasiado extenso como para migrarlo. Las propuestas posteriores (en particular, ERC-777 y ERC-1363) abordaron el mismo problema con diferentes compensaciones en materia de compatibilidad, pero el ERC-20 siguió siendo dominante gracias a una combinación de efectos de red y a la introducción de patrones de tokens «wrapped» que evitaban el escenario de pérdidas silenciosas.

**¿Qué ha ocurrido con el token y la plataforma EXTC?**

EXTC fue un proyecto de prueba de concepto e investigación inicial que se llevó a cabo en 2018. El mercado general de las ICO y los tokens de pago sufrió una fuerte contracción entre 2018 y 2019, a medida que se ponían de manifiesto las limitaciones de escalabilidad de Ethereum y la incertidumbre normativa. Las ideas incorporadas en el diseño de EXTC resurgieron en protocolos posteriores que contaban con acceso a infraestructura de Capa 2, mejores herramientas y marcos normativos más claros.

**¿En qué se diferencia el modelo de préstamos con garantía de EXTC de los protocolos DeFi modernos, como Aave?**

El mecanismo básico es el mismo: bloquear el colateral, recibir un préstamo cuyo importe se calcula en función de un ratio LTV y, a continuación, devolverlo o enfrentarse a la liquidación. Las diferencias son las siguientes: (1) los protocolos modernos de DeFi utilizan fuentes de precios de oráculo para calcular un LTV dinámico, en lugar de ratios fijos; (2) emplean tipos de interés algorítmicos que responden a la utilización del fondo común; (3) operan en redes de Capa 2 con costes de gas entre 10 y 100 veces inferiores a los de la red principal de 2018; (4) Aave y Compound se han sometido a auditorías de seguridad formales y cuentan con miles de millones de dólares en liquidez, lo que proporciona una validación empírica de que el modelo básico es sólido.

**¿Cuáles eran las restricciones relativas a la versión de Solidity a principios de 2018?**

El contrato EXTC se escribió para Solidity 0.4.x, la versión predominante a principios de 2018. Solidity 0.4 carecía de muchas características de seguridad introducidas en versiones posteriores: comprobación de desbordamiento de enteros (añadida automáticamente en la versión 0.8.0), `require`/`revert` con mensajes de error (limitados en la versión 0.4) y visibilidad explícita de las funciones (por defecto era «pública» en la versión 0.4). El contrato se basaba en la biblioteca SafeMath de OpenZeppelin para protegerse contra el desbordamiento, un patrón habitual antes de que el compilador lo aplicara de forma nativa.

## Referencias

- Fundación Ethereum (2015). [EIP-20: Estándar de tokens ⧉](https://eips.ethereum.org/EIPS/eip-20 "EIP-20 Token Standard").
- Dexaran, GitHub de Ethereum, (2017). [Propuesta del estándar de tokens ERC-223 ⧉](https://github.com/ethereum/EIPs/issues/223 "ERC-223 discussion").
- OpenZeppelin, (2018). [Contratos de OpenZeppelin: SafeMath ⧉](https://github.com/OpenZeppelin/openzeppelin-contracts "OpenZeppelin Contracts").
- Fundación Ethereum, (2014). [Libro blanco de Ethereum ⧉](https://ethereum.org/whitepaper "Ethereum Whitepaper").
