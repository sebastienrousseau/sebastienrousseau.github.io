---
title: "Presentación de una nueva criptomoneda y una solución de pago más rápida"
subtitle: "EXTC Network: una visión para pagos instantáneos sobre blockchain"
description: "Un capítulo significativo en la evolución del panorama financiero mundial, configurado por la innovación tecnológica, los cambios geopolíticos y las finanzas sostenibles."
date: "February 4, 2018"
language: "es-ES"
locale: "es_ES"
banner: "https://cloudcdn.pro/stocks/images/laureen-missaire-DBbuhMbAIsQ.webp"
banner_alt: "Ordenador portátil apagado sobre una mesa de madera marrón"
keywords: "EXTC Network, criptomoneda, pagos más rápidos, Ethereum, EIP20, smart contracts, blockchain, pagos transfronterizos, inclusión financiera"
---


![Un edificio muy alto que tiene muchos agujeros](https://cloudcdn.pro/stocks/images/laureen-missaire-DBbuhMbAIsQ.webp).class=\"img-fluid clearfix\"

> **Resumen ejecutivo / Puntos clave**
>
> - **La hipótesis principal.** Los contratos inteligentes de Ethereum podrían sustituir el proceso de traspaso entre bancos corresponsales en los pagos transfronterizos, permitiéndoles liquidarse en segundos en lugar de días y eliminando la comisión del 3-7 % ([Banco Mundial, 2018](https://www.worldbank.org/en/topic/migrationremittancesdiasporaissues/brief/migration-remittances-data "World Bank Remittance Prices")).
> - **La contribución específica del ERC-223.** Este estándar solucionó el fallo de «pérdida silenciosa de tokens» del ERC-20 al exigir que los contratos inteligentes expusieran una función `tokenFallback`, lo que hace que las transferencias fallidas se reviertan en lugar de quemar los tokens de forma irreversible ([EIP de Ethereum](https://eips.ethereum.org/EIPS/eip-20 "EIP-20: Token Standard")).
> - **Las primitivas de pago de EXTC.** El diseño del token permitía realizar transferencias atómicas individuales, órdenes permanentes activadas por tiempo, desembolsos corporativos con múltiples firmas y microcréditos instantáneos respaldados por garantías, todo ello sin necesidad de una entidad de compensación.
> - **Lo que reveló el experimento.** El diseño técnico era coherente, pero la red principal de Ethereum procesaba en 2018 aproximadamente 15 transacciones por segundo. El volumen de pagos a gran escala requería soluciones de Capa 2 que aún no estaban listas para su implementación en producción.
> - **Legado.** Las ideas arquitectónicas de EXTC (dinero programable, liquidación atómica, lógica de tokens con cumplimiento normativo integrado) reaparecieron en protocolos posteriores de DeFi, diseños de CBDC y marcos de depósitos tokenizados.

---

## El problema: los pagos transfronterizos en 2018

A principios de 2018, los pagos internacionales eran lentos, costosos y opacos por naturaleza. Una transferencia minorista desde el Reino Unido al sudeste asiático solía implicar entre dos y cuatro bancos corresponsales, cada uno de los cuales cobraba una comisión y añadía un día a la cadena de liquidación. La base de datos «Remittance Prices Worldwide» del Banco Mundial registró un coste medio global del 6,9 % para una remesa de 200 dólares estadounidenses en el primer trimestre de 2018.

Las criptomonedas ya habían demostrado que el dinero digital entre pares era técnicamente viable. Bitcoin liquidaba transacciones a nivel mundial en unos diez minutos, y la capa programable de Ethereum incorporó los contratos inteligentes, código de ejecución automática capaz de codificar las reglas de pago directamente en la propia transferencia. La brecha entre lo que era técnicamente posible en la cadena de bloques y lo que ofrecía el sistema bancario corresponsal tradicional fue el espacio de diseño en el que se introdujo EXTC.

## Los fundamentos técnicos: el estándar ERC-20 y su deficiencia

El estándar ERC-20, formalizado en la Propuesta de Mejora de Ethereum n.º 20, definió la interfaz canónica para los tokens fungibles: `balanceOf`, `transfer`, `transferFrom`, `approve` y `allowance`. A principios de 2018, el ERC-20 era el estándar de tokens dominante, con cientos de tokens implementados en la red principal.

Sin embargo, el estándar ERC-20 presentaba un problema estructural. Cuando los tokens se enviaban directamente a la dirección de un contrato inteligente mediante la función estándar `transfer`, el contrato no tenía forma de detectar la transferencia entrante ni de actuar en consecuencia. Los tokens enviados de esta forma quedaban atrapados de forma permanente. La comunidad de Ethereum estimó que, a mediados de 2018, se habían perdido de esta forma millones de dólares en tokens ERC-20.

El estándar ERC-223, propuesto por Dexaran en el gestor de incidencias de GitHub de Ethereum, abordó este problema añadiendo un requisito de función `tokenFallback(address _from, uint _value, bytes _data)` en los contratos receptores. Si el contrato receptor no implementaba `tokenFallback`, la transferencia se revertía y los tokens se devolvían al remitente. Esto hizo que las transferencias ERC-223 fueran atómicas: o bien el contrato aceptaba los tokens y ejecutaba su lógica, o bien la transacción fallaba de forma limpia.

## El diseño del token EXTC

El token «Express Transaction Credits» se diseñó en torno a cinco características fundamentales:

- **Nombre, símbolo y decimales.** Campos de identidad estándar del ERC-223, con 18 decimales para una precisión inferior al céntimo.
- **Oferta total.** Se fija en el momento de la emisión, lo que convierte a EXTC en un activo deflacionario, ya que los tokens perdidos o no reclamados no pueden volver a emitirse.
- **Saldo y transferencia.** Funciones estándar de lectura y escritura, ampliadas con el requisito de ERC-223 relativo a `tokenFallback`.
- **Compatibilidad con la firma múltiple.** Los pagos corporativos requerían la firma conjunta de varias direcciones autorizadas antes de su ejecución, lo que permitía disponer de registros de auditoría sin necesidad de una cámara de compensación centralizada.
- **Transferencias programadas.** Una función básica de orden permanente permitía a EXTC programar pagos futuros, una capacidad que, en el caso de las transferencias bancarias tradicionales, requería una orden externa para llevarse a cabo.

## Primitivas de pago: la plataforma a la que se dirigen

La arquitectura de EXTC se diseñó para sustituir cuatro flujos de trabajo de pago concretos que los sistemas heredados gestionaban de forma ineficaz:

**Pagos atómicos únicos**: una transferencia única que se liquida en una sola transacción de Ethereum, normalmente en un plazo de entre 15 y 30 segundos en la red principal de 2018.

**Órdenes permanentes basadas en el tiempo**: transferencias periódicas codificadas como llamadas a contratos inteligentes con bloqueo temporal, lo que elimina la necesidad de que un banco reciba y vuelva a ejecutar instrucciones periódicas.

**Pagos masivos corporativos**: pagos por lotes a múltiples destinatarios en una sola transacción, en los que cada transferencia individual requiere una autorización mediante múltiples firmas, lo que reduce los costes y el riesgo de contraparte.

**Préstamos instantáneos garantizados**: los prestatarios bloqueaban tokens EXTC como garantía en un contrato inteligente; el contrato liberaba los fondos del préstamo automáticamente tras su recepción, sin necesidad de un comité de crédito ni retrasos en la evaluación del riesgo.

## Lo que reveló el experimento

El diseño de EXTC era técnicamente coherente. La base ERC-223 resolvía el fallo de seguridad más importante del estándar de tokens dominante, y las primitivas de pago se correspondían directamente con flujos de trabajo reales que la banca corresponsal gestionaba de forma ineficiente.

La limitación práctica era el rendimiento de Ethereum. En el primer trimestre de 2018, la red principal registraba una media de 15 transacciones por segundo, con un límite de gas de aproximadamente 8 millones por bloque. Una red de pagos que procesara siquiera una pequeña fracción del volumen global de remesas, el Banco Mundial estimó que 270 millones de migrantes enviaron dinero a sus países de origen en 2017, habría saturado la red principal en cuestión de minutos.

Las soluciones de escalabilidad de capa 2, en particular los canales de estado y las primeras versiones de lo que más tarde se convertiría en la tecnología «rollup», eran objeto de una intensa investigación en 2018, pero aún no estaban listas para su implementación en producción. La Red Lightning acababa de ponerse en marcha en la red principal de Bitcoin en enero de 2018, con importantes salvedades. Aún no existían las condiciones técnicas previas para que una red de pagos basada en blockchain funcionara a escala de bancos corresponsales.

## Las ideas que sobrevivieron

Varios conceptos arquitectónicos de EXTC y de proyectos contemporáneos de tokens de pago quedaron validados gracias al desarrollo posterior:

**El dinero programable**, que consiste en codificar las reglas de pago directamente en la lógica de las transferencias, se convirtió en una característica fundamental de los protocolos de préstamos DeFi, como Compound y Aave, lanzados en 2018 y 2020, respectivamente.

**La liquidación atómica sin cámaras de compensación**, la característica según la cual una transferencia se completa con éxito o se revierte en su totalidad, es ahora un requisito de diseño en los marcos de depósitos tokenizados y en las arquitecturas de CBDC mayoristas que están estudiando bancos centrales como el Banco de Inglaterra y el Banco Central Europeo.

**Los tokens con cumplimiento normativo integrado** (es decir, aquellos en los que las restricciones de transferencia y las obligaciones de información están codificadas en el propio contrato del token) aparecen en estándares de tokens regulados, como el ERC-1400 (tokens de valores), así como en los diseños de la capa de cumplimiento normativo del Proyecto Agorá y en experimentos similares de tokenización en los que participan varios bancos centrales.

El experimento EXTC no alcanzó la escala de producción, pero las cuestiones que planteó (sobre la liquidación programable, las transferencias atómicas y las normas de pago de cumplimiento automático) eran las adecuadas para el año 2018. La infraestructura necesaria para responder a ellas tardó cinco años más en madurar.

## Preguntas frecuentes

**¿Qué era el ERC-223 y por qué lo utilizó EXTC en lugar del ERC-20?**

Los tokens ERC-20 enviados directamente a direcciones de contratos inteligentes se perdían sin previo aviso, ya que los contratos no tenían forma de detectar la transferencia entrante. El estándar ERC-223 solucionó este problema exigiendo que los contratos destinatarios implementaran una función `tokenFallback`; si dicha función no existía, la transferencia se revertía en lugar de quemarse los tokens. EXTC adoptó el estándar ERC-223 para garantizar que todas las transferencias en cadena fueran atómicas y seguras.

**¿Por qué los primeros proyectos de tokens de pago no lograron escalar lo suficiente como para sustituir a la banca corresponsal?**

La red principal de Ethereum procesó en 2018 aproximadamente 15 transacciones por segundo. Solo el volumen global de remesas, sin contar la financiación comercial ni los pagos corporativos, requeriría decenas de miles de transacciones por segundo. La infraestructura de escalabilidad de Capa 2 necesaria para alcanzar ese rendimiento no estuvo lista para su uso en producción hasta 2021-2023.

**¿Qué ha sido de las ideas en las que se basaba EXTC?**

Los conceptos fundamentales (reglas de pago programables, liquidación atómica y lógica de tokens con cumplimiento normativo integrado) han sido adoptados por los protocolos DeFi, las normas reguladas sobre tokens de valores (ERC-1400) y la investigación sobre monedas digitales de los bancos centrales. Los marcos de depósitos tokenizados que actualmente están probando los bancos comerciales se remontan directamente a las cuestiones de diseño que plantearon por primera vez los primeros experimentos con tokens de pago, como EXTC.

**¿En qué se diferencia el diseño del EXTC de 2018 de las propuestas de depósitos tokenizados de 2026?**

El modelo de liquidación es similar: tokens que representan derechos de crédito monetarios, transferidos de forma atómica en un libro mayor distribuido. Las diferencias clave son las siguientes: (1) los depósitos tokenizados de 2026 son pasivos de bancos comerciales, en lugar de tokens al portador; (2) operan en libros de contabilidad autorizados o híbridos, sujetos a supervisión regulatoria, en lugar de en una red principal pública; (3) el cumplimiento normativo y la verificación de identidad se aplican en la capa del protocolo, en lugar de dejarse en manos de los participantes.

## Referencias

- Fundación Ethereum (2018). [EIP-20: Estándar de tokens ⧉](https://eips.ethereum.org/EIPS/eip-20 "EIP-20 Token Standard").
- Dexaran, GitHub de Ethereum, (2017). [Propuesta del estándar de tokens ERC-223 ⧉](https://github.com/ethereum/EIPs/issues/223 "ERC-223 discussion").
- Banco Mundial, (2018). [Precios de las remesas en todo el mundo: 1.º trimestre de 2018 ⧉](https://www.worldbank.org/en/topic/migrationremittancesdiasporaissues/brief/migration-remittances-data "World Bank Remittance Prices").
- Buterin, V., (2014). [Ethereum: una plataforma de contratos inteligentes y aplicaciones descentralizadas de última generación ⧉](https://ethereum.org/whitepaper "Ethereum Whitepaper").
