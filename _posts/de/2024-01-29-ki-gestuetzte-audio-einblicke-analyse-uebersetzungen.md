---
title: "KI-gestützte Sprachanalyse, Übersetzung und Insights-Tool"
subtitle: "Verarbeitung von Audiodaten mit Azure AI Platform revolutionieren"
description: "Wie Audio Analyser, angetrieben durch Azure AI, Speech-to-Text-Konvertierung, Textanalyse und Übersetzungen für umsetzbare Insights transformiert."
date: "January 29, 2024"
language: "de"
locale: "de_DE"
banner: "https://cloudcdn.pro/stocks/images/modern-corporate-office-with-technological-displays.webp"
banner_alt: "Modernes, minimalistisches Unternehmensbüro"
keywords: "Audio Analyser, Azure AI, Speech-to-Text, Audiodatenanalyse, Textanalyse, KI-Übersetzungen, Audio-Insights, automatisierte Transkription, Audiodatenverarbeitung, maschinelles Lernen"
---


> **Zusammenfassung / Wichtigste Erkenntnisse**
>
> - **Die Azure Batch Transcription API** akzeptiert Audiodateien mit einer Länge von bis zu 2,5 Stunden (WAV/MP3/OGG/FLAC), verarbeitet diese asynchron und gibt ein JSON-Array `recognizedPhrases` mit phrasenspezifischen `nBest` Kandidaten, Konfidenzwerten, eine ITN-Ausgabe (Inverse Text Normalization) sowie optionale Sprecher-Diarisierung – eine Streaming-Verbindung ist nicht erforderlich (Microsoft Azure, 2024).
> - **Die neuronalen Akustikmodelle von Microsoft** reduzierten die Wortfehlerrate im Vergleich zu früheren Baseline-Modellen auf Basis versteckter Markov-Modelle (HMM) im „Switchboard“-Konversations-Benchmark um etwa 50 % und erreichten bei diesem Datensatz mit einer Wortfehlerrate (WER) von ca. 5,1 % das Niveau professioneller menschlicher Transkribenten (Xiong et al., Microsoft Research, Aktualisierung 2016/2021).
> - **Azure Text Analytics** (jetzt Teil von Azure AI Language) verarbeitet Transkripttexte durch die Extraktion von Schlüsselphrasen, die Erkennung benannter Entitäten (NER), die Stimmungsanalyse mit Opinion Mining sowie die Spracherkennung – und das alles in einem einzigen `analyze_sentiment`- oder `begin_analyze_actions`-Aufruf mithilfe des Python-SDK.
> - **CherryPy** stellt die Webschicht bereit: URL-Routing, Verarbeitung von Multipart-Uploads, Sitzungsverwaltung und Jinja2-Template-Rendering in einem minimalen Python-Prozess, der auf einer einzigen kostengünstigen VM ohne Orchestrierungsaufwand ausgeführt werden kann.
> - **Azure Translator NMT** erkennt die Ausgangssprache automatisch und übersetzt Transkripte in eine von 135 Zielsprachen, wodurch eine nachgelagerte NLP-Analyse sowohl des Originaltextes als auch des übersetzten Textes innerhalb desselben Pipeline-Durchlaufs ermöglicht wird.

[**Audio Analyser ⧉**][00] ist eine Open-Source-Anwendung in Python, die drei Azure Cognitive Services zu einem einzigen Workflow verbindet: „Batch Transcription“ für die Sprach-zu-Text-Umwandlung, „Azure AI Language“ (Textanalyse) für NLP und „Azure Translator“ für die mehrsprachige Ausgabe. Die Weboberfläche wird von CherryPy bereitgestellt, und die Ergebnisse können in JSON, als Klartext oder in einer lokalen SQLite-Datenbank gespeichert werden.

In diesem Artikel werden die technische Architektur der einzelnen Pipeline-Stufen, die Azure-API-Verträge sowie die in der CherryPy-Schicht getroffenen Entwurfsentscheidungen beschrieben.

## So funktioniert der Audio-Analysator: Überblick über die Architektur

Die Pipeline umfasst fünf einzelne Phasen:

1. **Hochladen** – Der Benutzer übermittelt eine Audiodatei über die CherryPy-Weboberfläche. CherryPy speichert die Datei in einem temporären Verzeichnis und gibt eine Auftrags-ID zurück.
2. **Transkription** – Der Audio-Analysator übermittelt die Datei an die Azure Batch Transcription REST-API. Da die Batch-Transkription asynchron abläuft, fragt die Anwendung in regelmäßigen Abständen den Endpunkt für den Auftragsstatus ab und wartet auf den Status `Succeeded`, bevor sie fortfährt.
3. **NLP** – Der Rohtext des Transkripts wird an Azure AI Language weitergeleitet, um Schlüsselphrasen zu extrahieren, NER durchzuführen, eine Stimmungsanalyse vorzunehmen und die Sprache zu erkennen.
4. **Übersetzung** (optional) – Wenn eine Zielsprache angegeben wird, wird das Transkript an Azure Translator gesendet, und die NLP-Analyse wird für den übersetzten Text erneut durchgeführt.
5. **Ausgabe** – Die Ergebnisse werden im ausgewählten Ausgabeformat (JSON, TXT oder SQLite) gespeichert und in der CherryPy-Weboberfläche dargestellt.

Die einzigen Laufzeitabhängigkeiten außerhalb der Python-Standardbibliothek sind `azure-cognitiveservices-speech`, `azure-ai-textanalytics`, `azure-ai-translation-text` und `cherrypy`. Alle Azure-Anmeldedaten werden aus Umgebungsvariablen gelesen.

## Azure Cognitive Services: Die Batch-Transkriptions-Engine

Die Batch-Transkriptions-API des Azure Speech-Dienstes (`/speechtotext/v3.0/transcriptions`) akzeptiert einen Verweis auf eine Audiodatei im Azure Blob Storage sowie einen JSON-Konfigurationstext. Der Audio Analyser lädt die lokale Datei mithilfe einer vorab signierten SAS-URL in den Blob Storage hoch und übermittelt anschließend den Transkriptionsauftrag.

Eine minimale Nutzlast für die Übermittlung eines Auftrags:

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

Das Antwort-Array `recognizedPhrases` enthält ein Objekt pro erkannter Äußerung. Jeder Eintrag umfasst:

- `nBest[0].confidence`: eine Fließkommazahl zwischen 0 und 1
- `nBest[0].lexical`: unverfälschte Worte, so wie sie gesprochen wurden
- `nBest[0].itn`: inverse-text-normalisierte Form (Zahlen, Datumsangaben und Währungen ausgeschrieben)
- `nBest[0].display`: zum Lesen formatiert, mit Satzzeichen
- `speaker`: ganzzahlige Sprecher-ID, wenn die Diarisierung aktiviert ist

Für fachspezifisches Vokabular steht eine **individuelle** Feinabstimmung **der Sprachausgabe** zur Verfügung. Durch das Hochladen eines Aussprachelexikons oder eines Anpassungskorpus (einer Sammlung von für den Fachbereich repräsentativen Textsätzen) wird das Sprachmodell angepasst, wodurch sich die WER bei spezialisierten Inhalten wie Finanzbegriffen oder medizinischer Fachsprache erheblich senken lässt.

## Verarbeitung natürlicher Sprache mit Azure AI Language

Nach der Transkription übermittelt Audio Analyser das anzeigegerechte Transkript über das Python-SDK `azure-ai-textanalytics` an Azure AI Language:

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

`show_opinion_mining=True` ermöglicht eine Stimmungsanalyse auf Aspekt-Ebene: Die API gibt nicht nur die Polarität auf Dokumentebene zurück, sondern auch spezifische Ziel-Bewertungs-Paare (z. B. target="Audioqualität", assessment="mangelhaft"). Dadurch eignet sich die Ausgabe besonders gut zur Identifizierung konkreter Probleme bei der Analyse von Kundendienstgesprächen.

Bei der Erkennung benannter Entitäten werden Textabschnitte einer der folgenden Kategorien zugeordnet: `Person`, `Organization`, `Location`, `Event`, `Product`, `DateTime`, `Quantity`, `IP`, `URL`, `Email`, `PersonType`, `Skill`, `Address`, `PhoneNumber`.

## Mehrsprachige Unterstützung über Azure Translator

Azure Translator wird nach der Spracherkennung aufgerufen, wenn der Benutzer eine Zielsprache anfordert. Der Dienst unterstützt 135 Sprachen und Dialekte mithilfe neuronaler maschineller Übersetzung (NMT). Der Audio-Analysator verwendet den REST-Endpunkt `/translate` mit `autodetect` als Parameter `from`, sodass keine Angabe der Ausgangssprache erforderlich ist:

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

Nach der Übersetzung führt der Audio Analyser optional den NLP-Durchlauf der Textanalyse erneut für den übersetzten Text durch, sodass die Ergebnisse zu Schlüsselphrasen und Stimmungsanalysen sowohl in der Ausgangs- als auch in der Zielsprache verfügbar sind.

Die Auswahl des Ausgabeformats (JSON, TXT, SQLite) erfolgt beim Start. Bei der SQLite-Ausgabe wird jede Analysesitzung als Zeile gespeichert, die Spalten für Auftrags-ID, Zeitstempel, Ausgangssprache, Transkript, übersetztes Transkript, Sentiment-Werte und Schlüsselphrasen als JSON-Blob enthält – wodurch SQL-Abfragen über mehrere Sitzungen hinweg möglich sind.

## CherryPy als Web-Schicht

CherryPy ordnet URL-Routen mithilfe klassenbasierter Controller Python-Methoden zu. Der Audio-Analysator verwendet drei Routen:

| Route | Methode | Beschreibung |
|---|---|---|
| `GET /` | `index()` | Zeigt das Upload-Formular an |
| `POST /analyse` | `analyse()` | Akzeptiert mehrteilige Uploads, löst die Pipeline aus und gibt die Auftrags-ID zurück |
| `GET /results/<job_id>` | `results()` | Fragt den Status der Aufgabe ab; zeigt nach Abschluss die Ergebnisseite an |

Durch die minimale Konfiguration bleibt der Platzbedarf des Servers gering:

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

Der Sitzungsstatus enthält die aktuelle Auftrags-ID, das ausgewählte Ausgabeformat und die Zielsprache der Übersetzung. Der in CherryPy integrierte Sitzungsspeicher erfolgt standardmäßig dateibasiert und erfordert keine externe Cache-Ebene.

## Häufig gestellte Fragen

**Welche Audioformate und Dateigrößen akzeptiert der Audio Analyser?** Die Azure Batch Transcription API unterstützt WAV-, MP3-, OGG- und FLAC-Dateien mit einer Länge von bis zu 2,5 Stunden. Dateien, die diesen Bereich überschreiten, sollten vor dem Hochladen aufgeteilt werden. Stereodateien werden akzeptiert; eine Mono-Konvertierung ist nicht erforderlich.

**Wie funktioniert die Sprecher-Diarisierung?** Durch die Angabe von `diarizationEnabled: true` in der Anfrage zur Stapeltranskription wird das Sprecher-Trennungsmodell von Azure aktiviert. Jedes `recognizedPhrase` in der Antwort enthält ein Ganzzahlfeld `speaker`. Das Modell identifiziert Sprecher anhand akustischer Merkmale und weist ihnen innerhalb einer Sitzung konsistente IDs zu; ohne einen separaten Schritt zur Registrierung von Sprachprofilen lässt sich jedoch nicht feststellen, um wen es sich bei den Sprechern handelt.

**Werden Audiodateien nach der Transkription aufbewahrt?** Audiodateien werden mit einer kurzlebigen SAS-URL in den Azure Blob Storage hochgeladen und nach Abschluss des Uploads aus dem temporären lokalen Verzeichnis gelöscht. Die Aufbewahrungsdauer von Blobs im Azure Blob Storage hängt von der Lebenszyklusrichtlinie des Containers ab; standardmäßig legt der Audio Analyser keine explizite Löschrichtlinie fest, daher wird für Produktionsumgebungen empfohlen, im Azure-Portal eine Regel mit kurzer TTL (z. B. „Blobs löschen, die älter als 1 Tag sind“) zu konfigurieren.

**Kann die NLP-Analyse ohne Übersetzung durchgeführt werden?** Ja. Die Übersetzung ist ein optionaler Schritt in der Pipeline, der über das CLI-Flag `--target-lang` oder das Dropdown-Menü für die Zielsprache in der Web-Benutzeroberfläche gesteuert wird. Wenn keine Zielsprache ausgewählt ist, führt die Pipeline lediglich die Sprach-zu-Text-Umwandlung und die Textanalyse durch.

## Literaturverzeichnis

1. Microsoft. *Überblick über die Batch-Transkription – Azure-KI-Dienste*. Microsoft Learn, 2024. <https://learn.microsoft.com/en-us/azure/ai-services/speech-service/batch-transcription>
2. Xiong, W. et al. „Achieving Human Parity in Conversational Speech Recognition.“ *Technischer Bericht von Microsoft Research*, 2016; aktualisiert 2021. <https://arxiv.org/abs/1610.05256>
3. Microsoft. *Was ist Azure AI Language?* Microsoft Learn, 2024. <https://learn.microsoft.com/en-us/azure/ai-services/language-service/overview>
4. Microsoft. *Azure AI Translator – Unterstützte Sprachen*. Microsoft Learn, 2024. <https://learn.microsoft.com/en-us/azure/ai-services/translator/language-support>

[00]: https://github.com/sebastienrousseau/audioanalyser.github.io "Audio Analyser: Azure-backed speech analytics tool"
