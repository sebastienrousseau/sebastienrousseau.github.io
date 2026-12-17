---
title: "Análisis, traducción e insights de audio impulsados por IA"
subtitle: "Revolucionar el tratamiento de los datos de audio con Azure AI Platform"
description: "Cómo Audio Analyser, impulsado por Azure AI, transforma la conversión speech-to-text, el análisis de texto y las traducciones para insights accionables."
date: "January 29, 2024"
language: "es-ES"
locale: "es_ES"
banner: "https://cloudcdn.pro/stocks/images/modern-corporate-office-with-technological-displays.webp"
banner_alt: "Oficina corporativa moderna y minimalista"
keywords: "audio analyser, azure ai, speech-to-text, análisis de datos de audio, análisis de texto, traducciones IA, insights de audio, transcripción automatizada, tratamiento de datos de audio, aprendizaje automático"
---


> **Resumen ejecutivo / Puntos clave**
>
> - **La API de transcripción por lotes de Azure** admite archivos de audio de hasta 2,5 horas de duración (WAV/MP3/OGG/FLAC), los procesa de forma asíncrona y devuelve una matriz JSON `recognizedPhrases` con candidatos por frase `nBest`, puntuaciones de confianza, resultados normalizados por texto inverso (ITN) y diarización opcional de hablantes; no se requiere conexión de streaming (Microsoft Azure, 2024).
> - **Los modelos acústicos neuronales de Microsoft** redujeron la tasa de error de palabras en aproximadamente un 50 % en comparación con los modelos de referencia anteriores basados en modelos de Markov ocultos (HMM) en el banco de pruebas conversacional Switchboard, alcanzando la paridad con los transcriptores humanos profesionales en ese conjunto de datos, con una tasa de error de palabras (WER) de aproximadamente el 5,1 % (Xiong et al., Microsoft Research, actualización de 2016/2021).
> - **Azure Text Analytics** (que ahora forma parte de Azure AI Language) procesa el texto de las transcripciones mediante la extracción de frases clave, el reconocimiento de entidades nombradas (NER), el análisis de opiniones con extracción de opiniones y la detección de idiomas, todo ello en una sola llamada a `analyze_sentiment` o `begin_analyze_actions` mediante el SDK de Python.
> - **CherryPy** proporciona la capa web: enrutamiento de URL, gestión de subidas multiparte, gestión de sesiones y renderización de plantillas Jinja2 en un proceso mínimo de Python que puede ejecutarse en una única máquina virtual de bajo coste sin la sobrecarga que supone la orquestación.
> - **Azure Translator NMT** detecta automáticamente el idioma de origen y traduce las transcripciones a cualquiera de los 135 idiomas de destino, lo que permite realizar análisis de PLN posteriores tanto sobre el texto original como sobre el traducido en una misma ejecución del flujo de trabajo.

[**Audio Analyser ⧉**][00] es una aplicación de código abierto escrita en Python que integra tres servicios de Azure Cognitive Services en un único flujo de trabajo: «Batch Transcription» para la conversión de voz a texto, «Azure AI Language (Text Analytics)» para el procesamiento del lenguaje natural (NLP) y «Azure Translator» para la salida multilingüe. La interfaz web funciona con CherryPy, y los resultados pueden guardarse en formato JSON, texto sin formato o en una base de datos SQLite local.

En este artículo se describe la arquitectura técnica de cada etapa del proceso, los contratos de API de Azure y las decisiones de diseño adoptadas en la capa de CherryPy.

## Cómo funciona el analizador de audio: descripción general de la arquitectura

El proceso consta de cinco fases diferenciadas:

1. **Carga**: el usuario envía un archivo de audio a través de la interfaz web de CherryPy. CherryPy almacena el archivo en un directorio temporal y devuelve un identificador de tarea.
2. **Transcripción**: Audio Analyser envía el archivo a la API REST de transcripción por lotes de Azure. Dado que la transcripción por lotes es asíncrona, la aplicación consulta el punto final de estado del trabajo a intervalos regulares y espera a que se alcance el estado `Succeeded` antes de continuar.
3. **PNL**: el texto de la transcripción sin editar se envía a Azure AI Language para la extracción de frases clave, el reconocimiento de entidades (NER), el análisis de opiniones y la detección del idioma.
4. **Traducción** (opcional): si se especifica un idioma de destino, la transcripción se envía a Azure Translator y se vuelve a ejecutar el análisis de PLN sobre el texto traducido.
5. **Salida**: los resultados se guardan en el formato de salida seleccionado (JSON, TXT o SQLite) y se muestran en la interfaz de usuario web de CherryPy.

Las únicas dependencias de tiempo de ejecución ajenas a la biblioteca estándar de Python son `azure-cognitiveservices-speech`, `azure-ai-textanalytics`, `azure-ai-translation-text` y `cherrypy`. Todas las credenciales de Azure se leen a partir de variables de entorno.

## Azure Cognitive Services: el motor de transcripción por lotes

La API de transcripción por lotes del servicio Azure Speech (`/speechtotext/v3.0/transcriptions`) acepta una referencia a un archivo de audio en Azure Blob Storage y un cuerpo JSON de configuración. Audio Analyser carga el archivo local en Blob Storage mediante una URL SAS prefirmada y, a continuación, envía el trabajo de transcripción.

Una carga útil mínima para el envío de un trabajo:

```json
{
  "contentUrls": ["https://<account>.blob.core.windows.net/<container>/<file>.wav?<sas>"],
  "locale": "en-US",
  "displayName": "audio-analyser-job-001",
  "properties": {
    "diarizationEnabled": true,
    "wordLevelTimestampsEnabled": true,
    "punctuationMode": "DictatedAndAutomatic",
    "profanityFilterMode": "Masked"
  }
}
```

La matriz de respuesta `recognizedPhrases` contiene un objeto por cada expresión oral reconocida. Cada entrada incluye:

- `nBest[0].confidence`: un número flotante comprendido entre 0 y 1
- `nBest[0].lexical`: palabras tal y como se pronuncian
- `nBest[0].itn`: forma normalizada con texto inverso (números, fechas y divisas expresados en forma completa)
- `nBest[0].display`: formateado para facilitar la lectura, con signos de puntuación
- `speaker`: identificador entero del hablante cuando la diarización está activada

El ajuste fino de **Custom Speech** está disponible para vocabulario específico de un ámbito. Al cargar un léxico de pronunciación o un corpus de adaptación (un conjunto de frases de texto representativas de dicho ámbito), se ajusta el modelo de lenguaje y se puede reducir considerablemente la tasa de error de reconocimiento (WER) en contenidos especializados, como términos financieros o jerga médica.

## Procesamiento del lenguaje natural con Azure AI Language

Tras la transcripción, Audio Analyser envía la transcripción en formato de visualización a Azure AI Language a través del SDK de Python de `azure-ai-textanalytics`:

```python
from azure.ai.textanalytics import TextAnalyticsClient
from azure.core.credentials import AzureKeyCredential

client = TextAnalyticsClient(
    endpoint=os.environ["AZURE_LANGUAGE_ENDPOINT"],
    credential=AzureKeyCredential(os.environ["AZURE_LANGUAGE_KEY"])
)

documents = [{"id": "1", "language": detected_lang, "text": transcript}]

sentiment_result = client.analyze_sentiment(documents, show_opinion_mining=True)
for doc in sentiment_result:
    print(f"Sentiment: {doc.sentiment}")
    print(f"Scores: pos={doc.confidence_scores.positive:.2f} "
          f"neg={doc.confidence_scores.negative:.2f} "
          f"neu={doc.confidence_scores.neutral:.2f}")
    for sentence in doc.sentences:
        for opinion in sentence.mined_opinions:
            print(f"  Target: {opinion.target.text}, "
                  f"Assessment: {[a.text for a in opinion.assessments]}")

keyphrases_result = client.extract_key_phrases(documents)
entities_result  = client.recognize_entities(documents)
```

`show_opinion_mining=True` permite analizar el sentimiento a nivel de aspecto: la API no solo devuelve la polaridad a nivel de documento, sino también pares específicos de «objetivo» y «evaluación» (por ejemplo, «objetivo="calidad del audio"», «evaluación="deficiente»»). Esto hace que los resultados resulten útiles para identificar problemas concretos en el análisis de las llamadas de atención al cliente.

El reconocimiento de entidades nombradas clasifica los fragmentos en una de las siguientes categorías: `Person`, `Organization`, `Location`, `Event`, `Product`, `DateTime`, `Quantity`, `IP`, `URL`, `Email`, `PersonType`, `Skill`, `Address`, `PhoneNumber`.

## Asistencia multilingüe a través de Azure Translator

Azure Translator se activa tras la detección del idioma, cuando el usuario solicita un idioma de destino. El servicio admite 135 idiomas y dialectos mediante traducción automática neuronal (NMT). Audio Analyser utiliza el punto final REST `/translate` con `autodetect` como parámetro `from`, por lo que no es necesario especificar el idioma de origen:

```python
import requests, uuid

url = "https://api.cognitive.microsofttranslator.com/translate"
params = {"api-version": "3.0", "to": target_lang}
headers = {
    "Ocp-Apim-Subscription-Key": os.environ["AZURE_TRANSLATOR_KEY"],
    "Ocp-Apim-Subscription-Region": os.environ["AZURE_TRANSLATOR_REGION"],
    "Content-type": "application/json",
    "X-ClientTraceId": str(uuid.uuid4())
}
body = [{"text": transcript}]
response = requests.post(url, params=params, headers=headers, json=body)
translated_text = response.json()[0]["translations"][0]["text"]
detected_language = response.json()[0]["detectedLanguage"]["language"]
```

Tras la traducción, Audio Analyser vuelve a ejecutar, de forma opcional, la fase de análisis de texto basada en el procesamiento del lenguaje natural (NLP) sobre el texto traducido, de modo que los resultados relativos a las frases clave y al sentimiento estén disponibles tanto en el idioma de origen como en el de destino.

La selección del formato de salida (JSON, TXT, SQLite) se configura al iniciar el programa. La salida en formato SQLite almacena cada sesión de análisis como una fila con columnas para el ID del trabajo, la marca de tiempo, el idioma de origen, la transcripción, la transcripción traducida, las puntuaciones de sentimiento y las frases clave en forma de blob JSON, lo que permite realizar consultas SQL entre sesiones.

## CherryPy como capa web

CherryPy asigna rutas URL a métodos de Python mediante controladores basados en clases. Audio Analyser utiliza tres rutas:

| Ruta | Método | Descripción |
|---|---|---|
| `GET /` | `index()` | Muestra el formulario de carga de archivos |
| `POST /analyse` | `analyse()` | Admite la carga en varias partes, activa el proceso de trabajo y devuelve el ID del trabajo |
| `GET /results/<job_id>` | `results()` | Consulta el estado de la tarea; muestra la página de resultados una vez finalizada |

La configuración mínima permite que el servidor ocupe poco espacio:

```python
import cherrypy

cherrypy.config.update({
    "server.socket_host": "0.0.0.0",
    "server.socket_port": 8080,
    "tools.sessions.on": True,
    "tools.sessions.timeout": 60
})
cherrypy.quickstart(AudioAnalyserApp(), "/", conf)
```

El estado de la sesión contiene el ID del trabajo actual, el formato de salida seleccionado y el idioma de traducción de destino. El almacenamiento de sesiones integrado en CherryPy se basa en archivos de forma predeterminada, por lo que no requiere ninguna capa de caché externa.

## Preguntas frecuentes

**¿Qué formatos de audio y tamaños de archivo admite Audio Analyser?** La API de transcripción de Azure Batch admite archivos WAV, MP3, OGG y FLAC de hasta 2,5 horas de duración. Los archivos que superen este límite deben dividirse antes de subirlos. Se admiten archivos estéreo; no es necesario convertirlos a mono.

**¿Cómo funciona la identificación de hablantes?** Al establecer `diarizationEnabled: true` en la solicitud de transcripción por lotes, se activa el modelo de separación de hablantes de Azure. Cada `recognizedPhrase` de la respuesta incluye un campo entero `speaker`. El modelo identifica a los hablantes mediante características acústicas y les asigna identificadores coherentes dentro de una sesión, pero no identifica quiénes son los hablantes sin un paso independiente de registro del perfil de voz.

**¿Se conservan los archivos de audio tras la transcripción?** Los archivos de audio se suben a Azure Blob Storage con una URL SAS de corta duración y se eliminan del directorio local temporal una vez finalizada la subida. La retención de los blobs en Azure Blob Storage depende de la política de ciclo de vida del contenedor; de forma predeterminada, Audio Analyser no establece una política de eliminación explícita, por lo que se recomienda configurar una regla de TTL breve (por ejemplo, eliminar los blobs con más de un día de antigüedad) en el portal de Azure para las implementaciones en producción.

**¿Se puede ejecutar el análisis de PLN sin traducción?** Sí. La traducción es una etapa opcional del proceso que se controla mediante el indicador de la CLI `--target-lang` o el menú desplegable de idioma de destino de la interfaz de usuario web. Cuando no se selecciona ningún idioma de destino, el proceso ejecuta únicamente la conversión de voz a texto y el análisis de texto.

## Referencias

1. Microsoft. *Descripción general de la transcripción por lotes: Servicios de IA de Azure*. Microsoft Learn, 2024. <https://learn.microsoft.com/en-us/azure/ai-services/speech-service/batch-transcription>
2. Xiong, W. et al. «Achieving Human Parity in Conversational Speech Recognition». *Informe técnico de Microsoft Research*, 2016; actualizado en 2021. <https://arxiv.org/abs/1610.05256>
3. Microsoft. *¿Qué es Azure AI Language?* Microsoft Learn, 2024. <https://learn.microsoft.com/en-us/azure/ai-services/language-service/overview>
4. Microsoft. *Azure AI Translator: Idiomas compatibles*. Microsoft Learn, 2024. <https://learn.microsoft.com/en-us/azure/ai-services/translator/language-support>

[00]: https://github.com/sebastienrousseau/audioanalyser.github.io "Audio Analyser: Azure-backed speech analytics tool"
