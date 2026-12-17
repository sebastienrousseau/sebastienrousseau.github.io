---
title: "IA generativa en 2023: cómo funciona, dónde aterriza"
subtitle: "Inteligencia artificial aplicada a la banca y los servicios financieros"
description: "Explore la IA generativa en 2023: cómo funciona, dónde se implanta primero en los servicios financieros, y las cuestiones éticas y arquitectónicas a plantearse."
date: "November 12, 2023"
language: "es-ES"
locale: "es_ES"
banner: "https://cloudcdn.pro/stocks/images/getty-images-aTWKwJllPOA.webp"
banner_alt: "Concepto de IA, renderizado 3D, imagen conceptual"
keywords: "IA generativa, tecnología, futuro, impacto, ética, sinergias, innovación, creatividad, transformación, evolución"
---


![Visualización abstracta de una red neuronal en tonos azules y morados que representan el procesamiento de la inteligencia artificial](https://cloudcdn.pro/stocks/images/getty-images-aTWKwJllPOA.webp).class=\"img-fluid clearfix\"

> **Resumen ejecutivo / Puntos clave**
>
> - **La arquitectura que lo cambió todo.** El artículo sobre el modelo Transformer de 2017 introdujo la «autoatención»: un mecanismo que calcula los pesos de relevancia entre cada par de tokens de la entrada, sustituyendo el procesamiento secuencial de las RNN por operaciones matriciales que pueden realizarse en paralelo. Todos los modelos de lenguaje importantes en 2023 son variantes del Transformer ([Vaswani et al., 2017](https://arxiv.org/abs/1706.03762 "Attention Is All You Need")).
> - **GPT-4 como referente de 2023.** Lanzado en marzo de 2023, GPT-4 obtuvo una puntuación en el percentil 90 en el examen de acceso al Colegio de Abogados de EE. UU., en el 99 en la parte verbal del GRE, y demostró capacidad de razonamiento en varios pasos a lo largo de documentos extensos. Estableció el punto de referencia de capacidad que los modelos posteriores se propusieron alcanzar o superar ([OpenAI, 2023](https://arxiv.org/abs/2303.08774 "GPT-4 Technical Report")).
> - **Los modelos de peso abierto han democratizado el acceso.** Llama 2 de Meta (julio de 2023) y Mistral 7B de Mistral AI (septiembre de 2023) demostraron que los modelos con una capacidad comparable a la de GPT-3.5 podían ejecutarse en infraestructuras privadas, lo que permite cumplir los requisitos de residencia de datos de los sectores regulados.
> - **Proyectos piloto en el sector de los servicios financieros en 2023. Entre** los despliegues a gran escala realizados a finales de 2023 se incluían la revisión de contratos legales (investigación «DocLLM» de JPMorgan), el seguimiento de los cambios normativos y las herramientas de productividad para desarrolladores. Goldman Sachs informó del uso interno de asistentes de programación basados en IA por parte de 10 000 desarrolladores.
> - **Las alucinaciones suponen un obstáculo para la producción.** Los modelos de lenguaje grande (LLM) generan resultados que parecen plausibles, pero que son objetivamente incorrectos, con una frecuencia nada desdeñable. En los casos de uso regulados (decisiones crediticias, dictámenes de cumplimiento normativo, información facilitada a los clientes), las alucinaciones no son un defecto superficial, sino un riesgo normativo y de responsabilidad civil que requiere medidas de mitigación a nivel arquitectónico, como la generación aumentada por recuperación (RAG).

---

## Cómo funciona la arquitectura Transformer

Todos los modelos de lenguaje importantes que se han implementado en 2023 (GPT-4, Claude 2, Llama 2, Mistral, Falcon) se basan en la arquitectura «transformer», presentada en el artículo de 2017 titulado «Attention Is All You Need». Comprender su mecanismo fundamental permite explicar tanto por qué funcionan estos modelos como en qué aspectos fallan.

**Tokens y representaciones.** El modelo comienza dividiendo el texto de entrada en tokens de subpalabras (normalmente mediante la codificación por pares de bytes). Cada token se asigna a un vector de alta dimensión (una representación) que codifica sus relaciones semánticas con otros tokens, aprendidas durante el preentrenamiento.

**Autoatención.** Para cada token, el modelo calcula tres vectores: una consulta (lo que busca este token), una clave (lo que ofrece este token) y un valor (lo que aporta este token). Las puntuaciones de atención se calculan tomando el producto escalar de cada «Query» con todas las «Keys», aplicando la función softmax para generar pesos y sumando los «Values» ponderados por dichas puntuaciones. Esto significa que cada token presta atención a todos los demás tokens de la ventana de contexto de forma simultánea; este es el mecanismo que confiere a los transformadores su capacidad para gestionar dependencias de largo alcance.

**Atención multicabezal.** Varios cabezales de atención funcionan en paralelo, y cada uno de ellos aprende diferentes tipos de relaciones (sintácticas, semánticas y posicionales). Sus resultados se concatenan y se proyectan linealmente.

**Capas de propagación hacia adelante.** Tras la atención, cada posición pasa por dos transformaciones lineales con una activación no lineal. Esta capa realiza cálculos por token de forma independiente, captando las transformaciones de las características locales.

**Escala.** Se estima que GPT-4 cuenta con más de un billón de parámetros (dato no confirmado por OpenAI). Llama 2 70B utiliza 70 000 millones. Mistral 7B utiliza 7 000 millones, con atención a consultas agrupadas y atención de ventana deslizante para mejorar la eficiencia. Los modelos de mayor tamaño suelen mostrar un mejor razonamiento «zero-shot» y «few-shot», es decir, las capacidades emergentes que los hacen útiles para tareas para las que no han sido entrenados explícitamente.

## El panorama de los modelos de 2023

El año 2023 trajo consigo más lanzamientos de modelos importantes que cualquier otro año anterior:

**GPT-4 (OpenAI, marzo de 2023).** Multimodal (entrada de texto e imagen), ventana de contexto de hasta 128 000 tokens en la variante posterior GPT-4 Turbo, gran capacidad de razonamiento en varios pasos. Ha establecido el punto de referencia para tareas en ámbitos profesionales.

**Claude 2 (Anthropic, julio de 2023).** Ventana de contexto de 100 000 tokens (la más amplia en el momento de su lanzamiento), con un excelente rendimiento en tareas relacionadas con documentos extensos, como la revisión de contratos y el análisis normativo. Entrenamiento de IA constitucional para reducir los resultados perjudiciales.

**Llama 2 (Meta, julio de 2023).** Lanzamiento con peso abierto en variantes de 7 000 millones, 13 000 millones, 34 000 millones y 70 000 millones de parámetros. Se permite el uso comercial. Se habilitó la implementación local para sectores regulados. Dio lugar a cientos de variantes optimizadas (Code Llama, Vicuna, WizardLM).

**Mistral 7B (Mistral AI, septiembre de 2023). Con** 7 000 millones de parámetros, supera a Llama 2 13B en la mayoría de las pruebas comparativas. La atención por consultas agrupadas y la atención por ventana deslizante reducen el coste de la inferencia. Se trata del primer modelo de vanguardia europeo de importancia, lo cual resulta relevante en el contexto del RGPD y de la Ley de IA de la UE.

**Falcon 180B (TII, septiembre de 2023).** Modelo de peso abierto con 180 000 millones de parámetros, entrenado con 3,5 billones de tokens de datos de RefinedWeb. Demostró que los modelos de peso abierto pueden alcanzar una escala similar a la de GPT-4.

## Dónde se implantó por primera vez la IA generativa en el sector de los servicios financieros

A finales de 2023, las entidades financieras habían pasado de la fase de experimentación interna a programas piloto estructurados en varios casos de uso distintos:

**Productividad de los desarrolladores.** Las herramientas de generación de código (GitHub Copilot, Amazon CodeWhisperer y modelos ajustados internamente) se convirtieron en la categoría más ampliamente implantada. Goldman Sachs informó de que 10 000 desarrolladores tenían acceso a la asistencia de IA para la programación. Morgan Stanley implementó GPT-4 a nivel interno para ayudar a los asesores financieros a recuperar información de una base de conocimientos compuesta por 100 000 documentos.

**Tramitación de documentos jurídicos y normativos.** La extracción de cláusulas contractuales, el seguimiento de los cambios normativos y la evaluación del cumplimiento normativo fueron los proyectos piloto de mayor valor. La investigación de JPMorgan sobre DocLLM demostró que los modelos de lenguaje sensibles al formato de los documentos superaban a los modelos de lenguaje grande (LLM) genéricos en tareas de comprensión de documentos financieros.

**Mejora del servicio de atención al cliente.** Los bancos han implantado asistentes basados en modelos de lenguaje grande (LLM) para atender las consultas de primera línea de los clientes, con derivación a personal humano en caso de que se requiera asesoramiento regulado. Limitaciones clave: el modelo no puede ofrecer asesoramiento regulado, no debe inventarse condiciones de los productos y debe ser auditable.

**Generación de informes sobre KYC y AML.** El resumen de patrones de transacciones complejos y perfiles de clientes para su revisión por parte de los analistas, en sustitución de lo que hasta entonces había sido un trabajo de redacción manual, se reveló como un caso de uso fiable con menor riesgo de «alucinaciones», ya que el modelo resume los datos facilitados en lugar de generar afirmaciones novedosas.

## Los riesgos que puso de manifiesto la producción

El paso del entorno de prueba al de producción en el sector de los servicios financieros puso de manifiesto una serie de riesgos que exigían respuestas a nivel arquitectónico:

**Alucinaciones.** Los modelos de lenguaje grande (LLM) generan resultados incorrectos que parecen fiables a un ritmo que varía según el tipo de tarea y el modelo. En tareas de recuperación de datos objetivos, incluso GPT-4 presenta alucinaciones a un ritmo inaceptable para dictámenes de cumplimiento normativo o información crediticia. La principal medida de mitigación es la generación aumentada por recuperación (RAG): basar el resultado del modelo en documentos recuperados y verificables, en lugar de basarse únicamente en el conocimiento paramétrico.

**Inyección de comandos.** Las entradas maliciosas incrustadas en documentos o mensajes de los usuarios pueden alterar el comportamiento del modelo. En el sector de los servicios financieros, donde los modelos de lenguaje a gran escala (LLM) procesan documentos no fiables (contratos, correos electrónicos, documentos enviados por los clientes), la inyección de comandos constituye un riesgo de seguridad real en entornos de producción, y no uno meramente teórico.

**Fuga de datos.** Los modelos ajustados o entrenados con datos confidenciales pueden reproducir dichos datos en los resultados, lo que supone un riesgo significativo para la información de identificación personal (PII), las posiciones bursátiles y la información de los clientes. Los controles arquitectónicos (implementación privada, gestión de datos en contexto y filtrado de resultados) son obligatorios, no opcionales.

**Procedencia y auditabilidad de los modelos.** Las autoridades reguladoras esperan que las entidades financieras expliquen las decisiones automatizadas. Un modelo de lenguaje grande (LLM) que genere una evaluación crediticia sin un rastro de razonamiento auditable incumple los requisitos de explicabilidad establecidos en el artículo 22 del RGPD, en las disposiciones sobre IA de alto riesgo de la Ley de IA de la UE y en las directrices vigentes de la FCA sobre el riesgo de los modelos.

**Conocimientos obsoletos.** Los modelos de lenguaje grande (LLM) tienen límites en su entrenamiento. Un modelo entrenado con datos hasta principios de 2023 desconoce los cambios normativos, las decisiones sobre tipos de interés o los acontecimientos del mercado posteriores a esa fecha, lo que supone una limitación significativa para los casos de uso relacionados con el cumplimiento normativo en tiempo real o los análisis de mercado que no cuenten con RAG o con recuperación de información en tiempo real.

## Requisitos de gobernanza previos a la implementación

Los profesionales del sector de los servicios financieros que operaban en 2023 no esperaron a que se alcanzara la certeza normativa para poner en marcha estas medidas, pero las instituciones más destacadas adoptaron marcos de gestión del riesgo de modelos (MRM) adaptados a las directrices SR 11-7 y SS3/18:

**Inventario y documentación de los modelos.** Los modelos de lenguaje a gran escala (LLM) implementados para funciones empresariales requieren documentación sobre la procedencia de los datos de entrenamiento, la metodología de ajuste fino, los modos de fallo conocidos y el rendimiento en conjuntos de validación específicos del ámbito.

**Puntos de control con intervención humana.** En el caso de los resultados sujetos a regulación (decisiones crediticias, dictámenes de cumplimiento, información facilitada a los clientes), la revisión humana siguió siendo obligatoria en 2023. Se aplicó la automatización a la redacción y la síntesis; la aprobación final siguió correspondiendo a una persona.

**Riesgo asociado al proveedor.** El uso de una API de modelos de terceros (OpenAI, Anthropic, Google) conlleva un riesgo de concentración de proveedores, un riesgo de residencia de datos y un riesgo de modificación de los modelos (los proveedores pueden actualizar los modelos sin previo aviso). Los acuerdos empresariales y las implementaciones privadas mitigan parcialmente estos riesgos.

**Participación de los organismos reguladores.** La FCA, la PRA, el BCE y la FINRA publicaron documentos o pronunciaron discursos sobre la gobernanza de la IA en 2023. El mensaje fue unánime: los marcos existentes en materia de riesgo de modelos son aplicables a la IA, y las empresas deben actuar de forma proactiva a la hora de documentar su enfoque de gobernanza antes de que se publiquen directrices oficiales.

## Preguntas frecuentes

**¿Cuál es la diferencia entre un modelo de lenguaje a gran escala y un modelo base?**

Un modelo de lenguaje a gran escala (LLM) es un modelo entrenado con datos de texto a gran escala para predecir y generar lenguaje. Un modelo base es un término más amplio que se refiere a cualquier modelo grande preentrenado que pueda adaptarse (mediante ajuste fino o indicaciones) a múltiples tareas posteriores, incluidos los LLM, pero también los modelos de visión, los modelos de código y los modelos multimodales. GPT-4 es tanto un LLM como un modelo base. DALL-E 3 es un modelo base, pero no un LLM. En la práctica, ambos términos suelen utilizarse indistintamente cuando se hace referencia a sistemas de generación de texto.

**¿Qué es la generación asistida por recuperación y por qué es importante para los servicios financieros?**

RAG combina un modelo de lenguaje con un sistema de recuperación: en lugar de basarse únicamente en el conocimiento paramétrico del modelo (lo que ha aprendido durante el entrenamiento), RAG recupera documentos relevantes en el momento de la inferencia y los proporciona como contexto. Esto reduce significativamente las «alucinaciones» en tareas basadas en hechos, ya que el modelo sintetiza el texto proporcionado en lugar de recordar hechos aprendidos. En el ámbito de los servicios financieros, RAG permite casos de uso como el seguimiento de los cambios normativos (siempre recupera las normas vigentes) y la revisión de contratos (basa el modelo en el texto real del contrato), que serían demasiado propensos a las «alucinaciones» con un enfoque de generación pura.

**¿Cómo deberían abordar las entidades financieras la Ley de IA de la UE en lo que respecta a la implantación de la IA generativa en 2023?**

La Ley de IA de la UE aún se encontraba en proceso legislativo en 2023 (aprobada por el Parlamento Europeo en marzo de 2024 y que entró en vigor en agosto de 2024). No obstante, las instituciones con operaciones en la UE o con clientes de la UE ya estaban evaluando sus proyectos en curso. Los sistemas de IA de alto riesgo en la calificación crediticia, las decisiones de contratación y las infraestructuras críticas requieren evaluaciones de conformidad, mecanismos de supervisión humana y registros de auditoría. Los modelos de IA de uso general (GPAI), que incluyen modelos base como el GPT-4, tienen su propio nivel de requisitos en materia de transparencia y riesgo sistémico. Las empresas que comenzaron los trabajos de documentación y gobernanza en 2023 se encontraban en una mejor posición para cumplir los plazos de aplicación.

**¿Cuál es la diferencia práctica entre el ajuste fino y la ingeniería de prompts en las implementaciones de modelos de lenguaje grandes (LLM) para empresas?**

El ajuste fino modifica los pesos del modelo mediante un entrenamiento continuado con datos específicos del dominio; de este modo, se le enseñan al modelo nuevos conocimientos y patrones de comportamiento. Requiere datos de entrenamiento etiquetados, recursos informáticos y un mantenimiento continuo a medida que se actualizan los modelos base. La ingeniería de prompts (que incluye ejemplos «few-shot» y prompts del sistema) configura el comportamiento en el momento de la inferencia sin modificar los pesos: es más rápida de implementar y actualizar, pero está limitada por lo que el modelo base ya conoce. Para la mayoría de las implementaciones en el sector de los servicios financieros en 2023, la combinación de RAG y la ingeniería de prompts fue el punto de partida preferido; el ajuste fino se reservó para los casos en los que el modelo necesitaba aprender terminología propia o adoptar formatos de salida estrictos.

## Referencias

- Vaswani, A., y otros, (2017). [Attention Is All You Need ⧉](https://arxiv.org/abs/1706.03762 "Attention Is All You Need").
- OpenAI, (2023). [Informe técnico sobre GPT-4 ⧉](https://arxiv.org/abs/2303.08774 "GPT-4 Technical Report").
- Touvron, H., y otros, Meta AI, (2023). [Llama 2: modelos de chat de base abierta y ajustados ⧉](https://arxiv.org/abs/2307.09288 "Llama 2").
- Jiang, A., y otros, Mistral AI, (2023). [Mistral 7B ⧉](https://arxiv.org/abs/2310.06825 "Mistral 7B").
