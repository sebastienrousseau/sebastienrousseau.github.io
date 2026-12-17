---
title: "Àkàndé: asistente de voz impulsado por GPT para directivos"
subtitle: "Permitir interacciones fluidas con una tecnología IA puntera"
description: "Cómo Àkàndé aprovecha la comprensión del lenguaje natural de OpenAI GPT, los resúmenes en PDF y una caché eficiente para redefinir la asistencia personal y ejecutiva."
date: "February 12, 2024"
language: "es-ES"
locale: "es_ES"
banner: "https://cloudcdn.pro/stocks/images/akande-voice-assistant.webp"
banner_alt: "Un dispositivo esférico blanco, moderno"
keywords: "Àkàndé, asistente de voz, comprensión del lenguaje natural, resúmenes en PDF, caché eficiente, OpenAI GPT, asistencia ejecutiva, asistencia personal, asistentes digitales, innovación tecnológica"
---


> **Resumen ejecutivo / Puntos clave**
>
> - **[Àkàndé ⧉][00]** es un asistente de voz en Python de código abierto que combina el reconocimiento de voz a texto de OpenAI Whisper, las sugerencias de chat de GPT-4, una caché de respuestas SQLite local y la exportación a PDF mediante fpdf2 en un único flujo de trabajo controlado por voz que no requiere almacenamiento en la nube ni pesos de modelos de IA locales.
> - **La caché de SQLite** almacena los hash SHA-256 de cadenas de consulta normalizadas, asociadas al texto sin procesar de la respuesta de la API; las consultas que dan acierto en la caché no consumen ningún token y se resuelven en menos de 10 ms, lo que hace que las consultas repetidas (como revisar una decisión tomada anteriormente en una reunión) sean prácticamente gratuitas.
> - **La conversación de varios turnos** se mantiene creando en memoria la lista `messages` y transmitiéndola en cada llamada a la API de «Chat Completions»: el modelo recibe el historial completo de la sesión, lo que le permite consultar intercambios anteriores, a costa de un aumento gradual del uso de tokens por turno.
> - **La generación del resumen en PDF** convierte la lista de la sesión `messages` en un documento fpdf2 formateado: se etiquetan los turnos de los usuarios y los del asistente, se insertan marcas de tiempo y la paginación automática se adapta a sesiones de cualquier duración; el archivo se guarda en el sistema de archivos local, no se sube a la nube.
> - **Límites de privacidad:** solo la consulta en tiempo real (y el historial de la sesión hasta el límite de la ventana de contexto) sale del dispositivo; no se envían grabaciones de audio, transcripciones ni respuestas almacenadas en caché a ningún servicio remoto que no sea la API de OpenAI.

[**Àkàndé ⧉**][00] es un asistente de voz en Python de código abierto basado en tres componentes combinables: OpenAI Whisper para el reconocimiento de voz, la API GPT-4 Chat Completions para la comprensión y generación del lenguaje, y una base de datos SQLite local para el almacenamiento en caché de respuestas y la persistencia de sesiones. El resultado es un flujo de trabajo controlado por voz que puede ejecutarse en un ordenador portátil sin necesidad de pesos de modelos locales, infraestructura de almacenamiento sin conexión ni una pila de contenedores.

En este artículo se describe la arquitectura técnica de cada componente, las decisiones de diseño relativas al almacenamiento en caché y al contexto de varias vueltas, así como el proceso de exportación a PDF.

## Resumen de la cartera de proyectos

Una interacción de Àkàndé sigue esta secuencia:

1. **Captura de audio**: el usuario habla; la aplicación graba el audio en un archivo WAV temporal mediante `sounddevice` o una biblioteca de audio compatible.
2. **Conversión de voz a texto**: el archivo WAV se envía a `openai.audio.transcriptions.create()` (API de Whisper); la transcripción se devuelve como una cadena de texto sin formato.
3. **Búsqueda en la caché**: la transcripción se normaliza (se pone en minúsculas y se eliminan los espacios en blanco) y se le aplica un hash SHA-256; a continuación, se busca el hash en la tabla local de SQLite `response_cache`.
4. **Llamada a la API o acierto en la caché**: en caso de fallo, la transcripción se añade a la lista de la sesión `messages` y se envía a `openai.chat.completions.create()`; el texto de la respuesta se almacena en la caché.
5. **Sintesis de voz**: el texto de la respuesta se convierte en audio mediante el punto final `openai.audio.speech.create()` (TTS) o una biblioteca local de TTS, y se reproduce.
6. **Exportación a PDF** (bajo demanda): la lista completa `messages` se serializa en un documento fpdf2 formateado y se guarda en el disco.

## Integración con OpenAI: Autocompletado de chat y Whisper

Àkàndé utiliza el SDK de Python de `openai` tanto para el reconocimiento de voz como para la generación de texto. La llamada de transcripción de Whisper:

```python
with open(audio_file_path, "rb") as f:
    transcript = openai.audio.transcriptions.create(
        model="whisper-1",
        file=f,
        language=None  # auto-detect
    )
user_text = transcript.text
```

La llamada «Chat Completions» mantiene una lista `messages` con ámbito de sesión:

```python
messages.append({"role": "user", "content": user_text})

response = openai.chat.completions.create(
    model="gpt-4-turbo-preview",
    messages=messages,
    temperature=0.2,
    max_tokens=1024
)

assistant_text = response.choices[0].message.content
messages.append({"role": "assistant", "content": assistant_text})
```

La indicación del sistema se introduce una sola vez al inicio de la sesión y controla la personalidad de Àkàndé, el formato de salida y cualquier restricción específica del ámbito:

```python
messages = [
    {
        "role": "system",
        "content": (
            "You are Àkàndé, a concise executive assistant. "
            "Respond in plain prose. Do not use markdown. "
            "If asked to summarise, produce three bullet points maximum."
        )
    }
]
```

La configuración `temperature=0.2` sustituye la variación creativa por el determinismo, lo cual resulta importante para consultas de carácter factual, como recordar una decisión tomada anteriormente en la sesión.

## Caché de respuestas de SQLite

El esquema de la caché es muy sencillo:

```sql
CREATE TABLE IF NOT EXISTS response_cache (
    query_hash  TEXT PRIMARY KEY,
    response    TEXT NOT NULL,
    created_at  INTEGER NOT NULL  -- Unix timestamp
);
```

La ruta de consulta y escritura:

```python
import hashlib, sqlite3, time

def _normalise(text: str) -> str:
    return " ".join(text.lower().split())

def cache_get(conn: sqlite3.Connection, query: str) -> str | None:
    h = hashlib.sha256(_normalise(query).encode()).hexdigest()
    row = conn.execute(
        "SELECT response FROM response_cache WHERE query_hash = ?", (h,)
    ).fetchone()
    return row[0] if row else None

def cache_set(conn: sqlite3.Connection, query: str, response: str) -> None:
    h = hashlib.sha256(_normalise(query).encode()).hexdigest()
    conn.execute(
        "INSERT OR REPLACE INTO response_cache VALUES (?, ?, ?)",
        (h, response, int(time.time()))
    )
    conn.commit()
```

La etiqueta `INSERT OR REPLACE` garantiza que una respuesta almacenada en caché se actualice si se envía la misma consulta tras una actualización del modelo. Se puede programar una consulta de eliminación basada en el TTL (`DELETE WHERE created_at < ?`) al inicio del sistema para limitar el tamaño de la caché.

Rendimiento de aciertos en caché: una consulta SQLite en un SSD local se resuelve en menos de 1 ms para tablas de hasta unas 100 000 filas. La latencia de ida y vuelta para una llamada a la API de GPT-4 en tiempo real suele ser de entre 600 y 900 ms para respuestas breves. En el caso de un resumen diario con unas pocas consultas repetidas, la caché elimina la mayoría de las llamadas a la API tras la primera sesión.

## Generación de resúmenes en formato PDF

La exportación a PDF utiliza [fpdf2](https://py-pdf.github.io/fpdf2/), una biblioteca de Python para PDF que se mantiene de forma activa y que no tiene dependencias binarias:

```python
from fpdf import FPDF
from datetime import datetime

def export_session_pdf(messages: list[dict], output_path: str) -> None:
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=11)
    pdf.set_margins(20, 20, 20)

    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 10, f"Àkàndé Session: {datetime.now():%Y-%m-%d %H:%M}", ln=True)
    pdf.ln(4)

    for msg in messages:
        if msg["role"] == "system":
            continue
        label = "You" if msg["role"] == "user" else "Àkàndé"
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(0, 6, label, ln=True)
        pdf.set_font("Helvetica", size=10)
        pdf.multi_cell(0, 5, msg["content"])
        pdf.ln(3)

    pdf.output(output_path)
```

`multi_cell()` gestiona el ajuste de líneas y los saltos de página automáticos, por lo que las sesiones, independientemente de su duración, generan un documento bien formateado sin necesidad de aplicar una lógica de paginación manual. El resultado es un archivo compatible con el formato PDF/A sin fuentes incrustadas, salvo las métricas estándar de Helvetica.

## Modelo de privacidad

El límite de la privacidad en Àkàndé viene determinado por tres hechos:

1. El audio se envía a la API de Whisper a través de HTTPS y OpenAI no lo conserva más allá de la llamada a la API (de acuerdo con la política de uso de datos de la API de OpenAI vigente en febrero de 2024).
2. Las llamadas a la API de «Chat Completions» transmiten la lista de `messages` de la sesión, que puede contener el historial completo de la conversación en el caso de sesiones con múltiples intercambios.
3. La base de datos SQLite y los archivos PDF se almacenan íntegramente en el sistema de archivos local; no se produce ninguna sincronización en segundo plano con ningún servicio en la nube.

En los casos de uso ejecutivo relacionados con temas sensibles (negociaciones de fusiones y adquisiciones, asuntos de personal, estrategia regulatoria), el historial de sesiones transmitido a la API debe revisarse de acuerdo con la política de uso de la IA de la organización antes de su implementación. El límite `max_tokens` en la solicitud del sistema puede utilizarse para evitar la transmisión involuntaria de contexto que exceda el alcance de divulgación previsto.

## Preguntas frecuentes

**¿Conserva Àkàndé el historial de conversaciones una vez finalizada la sesión?** La lista en memoria `messages` se elimina al cerrarse el proceso. El historial de conversaciones solo se conserva si el usuario inicia una exportación a PDF o si se añade una capa de persistencia personalizada. La caché de SQLite almacena los hash de las consultas y el texto de las respuestas, pero no el contexto completo de la conversación.

**¿Cómo gestiona la caché las consultas que son similares, pero no idénticas?** La caché utiliza un hash de coincidencia exacta sobre la cadena de consulta normalizada. Dos consultas que difieran en una sola palabra producirán hashes diferentes y darán lugar a llamadas a la API independientes. El almacenamiento en caché semántico (que utiliza la similitud de incrustaciones para emparejar consultas casi duplicadas) requeriría un paso adicional de búsqueda de vectores y no forma parte de la implementación básica.

**¿Qué modelo GPT utiliza Àkàndé de forma predeterminada?** El valor predeterminado es `gpt-4-turbo-preview` a fecha de febrero de 2024. El nombre del modelo es un parámetro de configuración, por lo que se puede sustituir por cualquier modelo de finalización de chat de OpenAI. Cambiar a `gpt-3.5-turbo` reduce el coste de la API aproximadamente 20 veces por token, pero disminuye la calidad del razonamiento en consultas complejas de varios pasos.

**¿Se puede personalizar el formato de exportación a PDF?** Sí. La función de exportación fpdf2 acepta la lista `messages` como único dato de entrada obligatorio, por lo que la fuente, los márgenes, el tamaño de la página, el contenido del encabezado y el etiquetado pueden modificarse editando la función de exportación. fpdf2 también admite la inserción de imágenes, tablas y fuentes Unicode, lo que permite diseños de documentos más elaborados para organizaciones con requisitos específicos de imagen de marca.

## Referencias

1. OpenAI. *Transcripciones de audio: API de Whisper*. Documentación de OpenAI Platform, 2024. https://platform.openai.com/docs/api-reference/audio/createTranscription
2. OpenAI. *API de autocompletado de chat*. Documentación de OpenAI Platform, 2024. https://platform.openai.com/docs/api-reference/chat/create
3. Voss, J. y otros. *fpdf2: Generación moderna de archivos PDF para Python*. GitHub, 2024. https://github.com/py-pdf/fpdf2
4. Consorcio SQLite. *Documentación de SQLite*. sqlite.org, 2024. https://www.sqlite.org/docs.html

[00]: https://akande.co "Àkàndé Voice Assistant"
