---
title: "Àkàndé: GPT-gestützter Sprachassistent für Führungskräfte"
subtitle: "Nahtlose Interaktionen mit hochmoderner KI-Technologie ermöglichen"
description: "Wie Àkàndé das natürliche Sprachverständnis von OpenAI GPT, PDF-Zusammenfassungen und effizientes Caching nutzt, um persönliche und exekutive Assistenz neu zu definieren."
date: "February 12, 2024"
language: "de"
locale: "de_DE"
banner: "https://cloudcdn.pro/stocks/images/akande-voice-assistant.webp"
banner_alt: "Ein weißes, kugelförmiges modernes Gerät"
keywords: "Àkàndé, Sprachassistent, natürliches Sprachverständnis, PDF-Zusammenfassungen, effizientes Caching, OpenAI GPT, exekutive Assistenz, persönliche Assistenz, digitale Assistenten, Technologieinnovation"
---


> **Zusammenfassung / Wichtigste Erkenntnisse**
>
> - **[Àkàndé ⧉][00]** ist ein Open-Source-Sprachassistent in Python, der die OpenAI-Whisper-Sprach-zu-Text-Funktion, GPT-4-Chat-Vervollständigungen, einen lokalen SQLite-Antwort-Cache und den fpdf2-PDF-Export zu einem einzigen sprachgesteuerten Arbeitsablauf verknüpft, der weder Cloud-Speicher noch lokale KI-Modellgewichte erfordert.
> - **Der SQLite-Cache** speichert SHA-256-Hashes normalisierter Abfragezeichenfolgen, die dem Rohtext der API-Antwort zugeordnet sind; Cache-Treffer kosten keine Token und werden in weniger als 10 ms zurückgegeben, wodurch wiederholte Abfragen (wie beispielsweise die Überprüfung einer zuvor in einer Besprechung getroffenen Entscheidung) praktisch kostenlos sind.
> - Um **einen mehrrundigen Dialog** aufrechtzuerhalten, wird die Liste `messages` im Speicher angelegt und bei jedem Aufruf der Chat-Completions-API weitergeleitet – das Modell erhält den vollständigen Sitzungsverlauf, sodass es auf frühere Austauschrunden zurückgreifen kann, was jedoch mit einem schrittweisen Anstieg des Tokenverbrauchs pro Runde einhergeht.
> - **Bei der Erstellung einer PDF-Zusammenfassung** wird die Sitzungsliste `messages` in ein formatiertes fpdf2-Dokument umgewandelt: Die Redebeiträge der Benutzer und der Assistenten werden gekennzeichnet, Zeitstempel werden eingefügt, und die automatische Paginierung ermöglicht die Verarbeitung von Sitzungen beliebiger Länge; die Datei wird auf das lokale Dateisystem geschrieben und nicht hochgeladen.
> - **Datenschutzgrenze:** Nur die aktuelle Abfrage (sowie der Sitzungsverlauf bis zur Grenze des Kontextfensters) verlässt das Gerät – es werden keine Audioaufzeichnungen, keine Transkripte und keine zwischengespeicherten Antworten an andere Remote-Dienste als die API von OpenAI gesendet.

[**Àkàndé ⧉**][00] ist ein Open-Source-Sprachassistent in Python, der auf drei miteinander kombinierbaren Komponenten basiert: OpenAI Whisper für die Spracherkennung, die GPT-4 Chat Completions API für das Sprachverständnis und die Sprachgenerierung sowie eine lokale SQLite-Datenbank für das Zwischenspeichern von Antworten und die Persistenz von Sitzungen. Das Ergebnis ist ein sprachgesteuerter Workflow, der auf einem Laptop ausgeführt werden kann, ohne dass lokale Modellgewichte, eine Offline-Speicherinfrastruktur oder ein Container-Stack erforderlich sind.

In diesem Artikel werden die technische Architektur der einzelnen Komponenten, die Entwurfsentscheidungen hinsichtlich Caching und Multi-Turn-Kontext sowie die PDF-Export-Pipeline beschrieben.

## Pipeline-Übersicht

Eine einzelne Àkàndé-Interaktion verläuft nach folgendem Ablauf:

1. **Audioaufnahme** – Der Benutzer spricht; die Anwendung zeichnet den Ton mithilfe von `sounddevice` oder einer kompatiblen Audiobibliothek in einer temporären WAV-Datei auf.
2. **Sprach-zu-Text**, Die WAV-Datei wird an `openai.audio.transcriptions.create()` (Whisper-API) übermittelt; das Transkript wird als einfacher Textstring zurückgegeben.
3. **Cache-Abfrage** – der Transkripttext wird normalisiert (in Kleinbuchstaben umgewandelt, Leerzeichen werden zusammengefasst) und mit einem SHA-256-Hash versehen; der Hash wird in der lokalen SQLite-Tabelle `response_cache` nachgeschlagen.
4. **API-Aufruf oder Cache-Treffer** – bei einem Cache-Fehltreffer wird das Transkript an die Liste der Sitzungselemente `messages` angehängt und an `openai.chat.completions.create()` gesendet; der Antworttext wird im Cache gespeichert.
5. **Text-to-Speech** – Der Antworttext wird mithilfe des Endpunkts `openai.audio.speech.create()` (TTS) oder einer lokalen TTS-Bibliothek in Audio umgewandelt und wiedergegeben.
6. **PDF-Export** (auf Anfrage) – Die vollständige Liste `messages` wird in ein formatiertes fpdf2-Dokument serialisiert und auf die Festplatte geschrieben.

## OpenAI-Integration: Chat-Vervollständigungen und Whisper

Àkàndé nutzt das Python-SDK `openai` sowohl für die Spracherkennung als auch für die Textgenerierung. Der Whisper-Aufruf zur Transkription:

```python
with open(audio_file_path, "rb") as f:
    transcript = openai.audio.transcriptions.create(
        model="whisper-1",
        file=f,
        language=None  # auto-detect
    )
user_text = transcript.text
```

Der Aufruf „Chat Completions“ verwaltet eine Liste im Sitzungsbereich mit dem Element `messages`:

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

Die Systemaufforderung wird zu Beginn der Sitzung einmalig vorangestellt und steuert die Persönlichkeit von Àkàndé, das Ausgabeformat sowie etwaige domänenspezifische Einschränkungen:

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

Die Einstellung `temperature=0.2` tauscht kreative Variation gegen Determinismus ein – was für sachbezogene Abfragen wichtig ist, wie beispielsweise das Abrufen einer Entscheidung aus einem früheren Zeitpunkt der Sitzung.

## SQLite-Antwort-Cache

Das Cache-Schema ist minimal:

```sql
CREATE TABLE IF NOT EXISTS response_cache (
    query_hash  TEXT PRIMARY KEY,
    response    TEXT NOT NULL,
    created_at  INTEGER NOT NULL  -- Unix timestamp
);
```

Der Lese- und Schreibpfad:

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

Das `INSERT OR REPLACE` stellt sicher, dass eine zwischengespeicherte Antwort aktualisiert wird, falls nach einem Modell-Upgrade dieselbe Abfrage erneut übermittelt wird. Eine TTL-basierte Eviction-Abfrage (`DELETE WHERE created_at < ?`) kann beim Systemstart geplant werden, um die Cache-Größe zu begrenzen.

Cache-Trefferleistung: Ein SQLite-Abfragezugriff auf einer lokalen SSD dauert bei Tabellen mit bis zu ca. 100.000 Zeilen weniger als 1 ms. Die Round-Trip-Latenz für einen Live-Aufruf der GPT-4-API beträgt bei kurzen Antworten in der Regel 600–900 ms. Bei einem täglichen Briefing mit einer Handvoll wiederholter Abfragen entfallen dank des Caches die meisten API-Aufrufe bereits nach der ersten Sitzung.

## Erstellung einer PDF-Zusammenfassung

Für den PDF-Export wird [fpdf2](https://py-pdf.github.io/fpdf2/) verwendet, eine aktiv weiterentwickelte Python-PDF-Bibliothek ohne binäre Abhängigkeiten:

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

`multi_cell()` übernimmt den Zeilenumbruch und die automatischen Seitenumbrüche, sodass Sitzungen beliebiger Länge zu einem gut formatierten Dokument führen, ohne dass eine manuelle Paginierungslogik erforderlich ist. Das Ergebnis ist eine PDF/A-kompatible Datei, die keine eingebetteten Schriftarten enthält, die über die Standard-Metriken von Helvetica hinausgehen.

## Datenschutzmodell

Die Grenzen der Privatsphäre in Àkàndé werden durch drei Tatsachen bestimmt:

1. Die Audiodaten werden über HTTPS an die Whisper-API übermittelt und von OpenAI nach dem API-Aufruf nicht weiter gespeichert (gemäß den Richtlinien von OpenAI zur Nutzung von API-Daten vom Februar 2024).
2. API-Aufrufe der Chat-Completions-API übermitteln die Sitzungsliste `messages` – die bei mehrstufigen Sitzungen den vollständigen Konversationsverlauf enthalten kann.
3. Die SQLite-Datenbank und die PDF-Dateien befinden sich vollständig auf dem lokalen Dateisystem; es findet keine Synchronisierung im Hintergrund mit einem Cloud-Dienst statt.

Bei Anwendungsfällen auf Führungsebene, die sensible Themen betreffen – M&A-Gespräche, Personalangelegenheiten, Regulierungsstrategie –, sollte der an die API übermittelte Sitzungsverlauf vor der Bereitstellung anhand der KI-Nutzungsrichtlinie des Unternehmens überprüft werden. Die Begrenzung `max_tokens` für die Systemaufforderung kann genutzt werden, um eine versehentliche Übermittlung von Kontext zu verhindern, der über den beabsichtigten Offenlegungsumfang hinausgeht.

## Häufig gestellte Fragen

**Wird der Konversationsverlauf in Àkàndé nach Beendigung der Sitzung beibehalten?** Die im Arbeitsspeicher befindliche Liste `messages` wird beim Beenden des Prozesses gelöscht. Der Konversationsverlauf bleibt nur erhalten, wenn der Benutzer einen PDF-Export auslöst oder wenn eine benutzerdefinierte Persistenzschicht hinzugefügt wird. Der SQLite-Cache speichert Abfrage-Hashes und Antworttexte, nicht jedoch den vollständigen Konversationskontext.

**Wie geht der Cache mit Abfragen um, die ähnlich, aber nicht identisch sind?** Der Cache verwendet Exact-Match-Hashing für die normalisierte Abfragezeichenfolge. Zwei Abfragen, die sich durch ein einziges Wort unterscheiden, erzeugen unterschiedliche Hashes und führen zu separaten API-Aufrufen. Semantisches Caching (bei dem die Ähnlichkeit von Embeddings genutzt wird, um nahezu identische Abfragen abzugleichen) würde einen zusätzlichen Schritt zur Vektorsuche erfordern und ist nicht Teil der Basisimplementierung.

**Welches GPT-Modell verwendet Àkàndé standardmäßig?** Der Standardwert ist seit Februar 2024 `gpt-4-turbo-preview`. Da der Modellname ein Konfigurationsparameter ist, kann jedes OpenAI-Modell zur Chat-Ergänzung eingesetzt werden. Ein Wechsel zu `gpt-3.5-turbo` senkt die API-Kosten pro Token um etwa das 20-Fache, beeinträchtigt jedoch die Qualität der Schlussfolgerungen bei komplexen, mehrstufigen Abfragen.

**Kann das PDF-Exportformat angepasst werden?** Ja. Die Exportfunktion „fpdf2“ akzeptiert die Liste `messages` als einzige erforderliche Eingabe, sodass Schriftart, Ränder, Seitengröße, Kopfzeileninhalt und Beschriftungen durch Bearbeiten der Exportfunktion geändert werden können. „fpdf2“ unterstützt zudem das Einfügen von Bildern, Tabellen und Unicode-Schriftarten, was Organisationen mit spezifischen Branding-Anforderungen ein reichhaltigeres Dokumentlayout ermöglicht.

## Literaturverzeichnis

1. OpenAI. *Audio-Transkriptionen – Whisper-API*. Dokumentation zur OpenAI-Plattform, 2024. https://platform.openai.com/docs/api-reference/audio/createTranscription
2. OpenAI. *Chat Completions API*. Dokumentation zur OpenAI-Plattform, 2024. https://platform.openai.com/docs/api-reference/chat/create
3. Voss, J. et al. *fpdf2: Moderne PDF-Erstellung für Python*. GitHub, 2024. https://github.com/py-pdf/fpdf2
4. SQLite-Konsortium. *SQLite-Dokumentation*. sqlite.org, 2024. https://www.sqlite.org/docs.html

[00]: https://akande.co "Àkàndé Voice Assistant"
