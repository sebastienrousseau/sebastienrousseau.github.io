---
title: "Generative KI im Jahr 2023: Funktionsweise und Einsatzfelder"
subtitle: "Künstliche Intelligenz im Einsatz für Banken und Finanzdienstleistungen"
description: "Generative KI im Jahr 2023: Wie sie funktioniert, wo sie in Finanzdienstleistungen zuerst Fuß fasst und welche ethischen und architektonischen Fragen es zu stellen gilt."
date: "November 12, 2023"
language: "de"
locale: "de_DE"
banner: "https://cloudcdn.pro/stocks/images/getty-images-aTWKwJllPOA.webp"
banner_alt: "KI-Konzept, 3D-Rendering, konzeptionelles Bild"
keywords: "generative KI, Technologie, Zukunft, Wirkung, Ethik, Synergien, Innovation, Kreativität, Transformation, Entwicklung"
---


![Abstrakte Visualisierung eines neuronalen Netzwerks in Blau- und Violetttönen, die die KI-Verarbeitung darstellen](https://cloudcdn.pro/stocks/images/getty-images-aTWKwJllPOA.webp).class=\"img-fluid clearfix\"

> **Zusammenfassung / Wichtigste Erkenntnisse**
>
> - **Die Architektur, die alles verändert hat. In** der 2017 veröffentlichten Transformer-Veröffentlichung wurde „Self-Attention“ eingeführt: ein Mechanismus, der Relevanzgewichte zwischen jedem Token-Paar in der Eingabe berechnet und dabei die sequenzielle Verarbeitung von RNNs durch parallelisierbare Matrixoperationen ersetzt. Jedes bedeutende Sprachmodell im Jahr 2023 ist eine Transformer-Variante ([Vaswani et al., 2017](https://arxiv.org/abs/1706.03762 "Attention Is All You Need")).
> - **GPT-4 als Maßstab für das Jahr 2023.** GPT-4 wurde im März 2023 veröffentlicht und erzielte bei der US-Anwaltsprüfung ein Ergebnis im 90. Perzentil, beim GRE-Verbal-Test im 99. Perzentil und bewies die Fähigkeit zu mehrstufigem logischem Denken bei der Analyse umfangreicher Dokumente. Damit setzte es den Leistungsmaßstab, den nachfolgende Modelle erreichen oder übertreffen wollten ([OpenAI, 2023](https://arxiv.org/abs/2303.08774 "GPT-4 Technical Report")).
> - **Modelle mit offenem Gewicht haben den Zugang demokratisiert.** „Llama 2“ von Meta (Juli 2023) und „Mistral 7B“ von Mistral AI (September 2023) haben gezeigt, dass Modelle, die in ihrer Leistungsfähigkeit mit der GPT-3.5-Klasse konkurrieren können, auf privater Infrastruktur betrieben werden können – und damit den Anforderungen an den Datenstandort in regulierten Branchen gerecht werden.
> - **Pilotprojekte im Finanzdienstleistungssektor im Jahr 2023.** Zu den bis Ende 2023 in großem Umfang eingeführten Anwendungen gehörten die Prüfung von Rechtsverträgen (DocLLM-Forschungsprojekt von JPMorgan), die Überwachung regulatorischer Änderungen sowie Tools zur Steigerung der Entwicklerproduktivität. Goldman Sachs berichtete über den internen Einsatz von KI-Codierungsassistenten bei 10.000 Entwicklern.
> - **Halluzinationen stellen ein Hindernis für die Produktion dar.** Große Sprachmodelle (LLMs) erzeugen mit nicht unerheblicher Häufigkeit plausibel klingende, aber sachlich falsche Ergebnisse. In regulierten Anwendungsfällen – Kreditentscheidungen, Compliance-Gutachten, Kundeninformationen – stellen Halluzinationen keinen bloßen Schönheitsfehler dar; sie sind ein regulatorisches und haftungsrechtliches Risiko, das architektonische Abhilfemaßnahmen wie die „Retrieval-Augmented Generation“ (RAG) erfordert.

---

## So funktioniert die Transformer-Architektur

Jedes bedeutende Sprachmodell, das im Jahr 2023 zum Einsatz kam – GPT-4, Claude 2, Llama 2, Mistral, Falcon –, basiert auf der Transformer-Architektur, die in der Veröffentlichung „Attention Is All You Need“ aus dem Jahr 2017 vorgestellt wurde. Das Verständnis des Kernmechanismus erklärt sowohl, warum diese Modelle funktionieren, als auch, wo sie versagen.

**Token und Einbettungen.** Das Modell beginnt damit, den Eingabetext in Subwort-Token aufzuteilen (in der Regel mithilfe der Byte-Pair-Kodierung). Jedes Token wird einem hochdimensionalen Vektor (einer Einbettung) zugeordnet, der seine semantischen Beziehungen zu anderen Token kodiert, die während des Vortrainings erlernt wurden.

**Selbstaufmerksamkeit.** Für jedes Token berechnet das Modell drei Vektoren: eine Abfrage (Query) (wonach dieses Token sucht), einen Schlüssel (Key) (was dieses Token bietet) und einen Wert (Value) (was dieses Token beiträgt). Die Attention-Werte werden berechnet, indem das Skalarprodukt jeder „Query“ mit allen „Keys“ gebildet, mittels Softmax Gewichte ermittelt und die mit diesen Gewichten gewichteten „Values“ summiert werden. Das bedeutet, dass jedes Token gleichzeitig auf jedes andere Token im Kontextfenster achtet – ein Mechanismus, der Transformern die Fähigkeit verleiht, weitreichende Abhängigkeiten zu verarbeiten.

**Multi-Head-Attention.** Mehrere Attention-Heads laufen parallel und lernen jeweils unterschiedliche Arten von Beziehungen (syntaktische, semantische, positionale). Ihre Ergebnisse werden verkettet und linear projiziert.

**Feed-Forward-Schichten.** Nach der Attention durchläuft jede Position zwei lineare Transformationen mit einer nichtlinearen Aktivierung. Diese Schicht führt die Berechnung tokenweise unabhängig durch und erfasst dabei lokale Merkmalstransformationen.

**Größe.** GPT-4 wird auf über eine Billion Parameter geschätzt (von OpenAI nicht bestätigt). Llama 2 70B verwendet 70 Milliarden. Mistral 7B verwendet 7 Milliarden, wobei zur Steigerung der Effizienz „Grouped-Query-Attention“ und „Sliding-Window-Attention“ zum Einsatz kommen. Größere Modelle weisen im Allgemeinen eine bessere „Zero-Shot“- und „Few-Shot“-Schlussfolgerungsfähigkeit auf – jene emergenten Fähigkeiten, die sie für Aufgaben nützlich machen, für die sie nicht explizit trainiert wurden.

## Die Modelllandschaft 2023

Im Jahr 2023 wurden mehr bedeutende Modellneueinführungen verzeichnet als in jedem Jahr zuvor:

**GPT-4 (OpenAI, März 2023).** Multimodal (Text- und Bildeingabe), Kontextfenster von bis zu 128.000 Token in der späteren Variante „GPT-4 Turbo“, ausgeprägte Fähigkeit zum mehrstufigen logischen Schlussfolgern. Setzt den Maßstab für Aufgaben in Fachbereichen.

**Claude 2 (Anthropic, Juli 2023).** Kontextfenster mit 100.000 Token (das längste zum Zeitpunkt der Markteinführung), starke Leistung bei Aufgaben mit langen Dokumenten wie Vertragsprüfung und regulatorischer Analyse. „Constitutional AI“-Training zur Reduzierung schädlicher Ausgaben.

**Llama 2 (Meta, Juli 2023).** Veröffentlichung mit offener Modellgröße in den Varianten mit 7B, 13B, 34B und 70B Parametern. Kommerzielle Nutzung gestattet. On-Premise-Bereitstellung für regulierte Branchen ermöglicht. Hunderte feinabgestimmter Varianten hervorgebracht (Code Llama, Vicuna, WizardLM).

**Mistral 7B (Mistral AI, September 2023).** Mit 7 Milliarden Parametern übertrifft es Llama 2 13B bei den meisten Benchmarks. „Grouped-Query-Attention“ und „Sliding-Window-Attention“ reduzieren den Rechenaufwand bei der Inferenz. Das erste bedeutende europäische Pioniermodell, das vor dem Hintergrund der DSGVO und des EU-KI-Gesetzes von Bedeutung ist.

**Falcon 180B (TII, September 2023).** Ein Modell mit offenem Gewicht und 180 Milliarden Parametern, das anhand von 3,5 Billionen Tokens aus dem RefinedWeb-Datensatz trainiert wurde. Es wurde gezeigt, dass Modelle mit offenem Gewicht eine Größenordnung erreichen können, die der von GPT-4 nahekommt.

## Wo generative KI im Finanzdienstleistungssektor erstmals Einzug hielt

Bis Ende 2023 waren Finanzinstitute von internen Versuchen zu strukturierten Pilotprogrammen in mehreren unterschiedlichen Anwendungsfällen übergegangen:

**Entwicklerproduktivität.** Tools zur Codegenerierung (GitHub Copilot, Amazon CodeWhisperer, intern optimierte Modelle) wurden zur am weitesten verbreiteten Kategorie. Goldman Sachs berichtete, dass 10.000 Entwickler Zugang zu KI-gestützter Programmierunterstützung hatten. Morgan Stanley setzte GPT-4 intern ein, um Finanzberatern dabei zu helfen, Informationen aus einer Wissensdatenbank mit 100.000 Dokumenten abzurufen.

**Bearbeitung von Rechts- und Regulierungsdokumenten.** Die Extraktion von Vertragsklauseln, die Überwachung von regulatorischen Änderungen und die Compliance-Zuordnung waren die Pilotprojekte mit dem höchsten Nutzen. Die Untersuchungen von JPMorgan zu DocLLM zeigten, dass sprachliche Modelle, die das Dokumentlayout berücksichtigen, bei Aufgaben zum Verständnis von Finanzdokumenten bessere Ergebnisse erzielten als generische LLMs.

**Erweiterung des Kundenservices.** Banken setzten LLM-gestützte Assistenten für Kundenanfragen der ersten Ebene ein, wobei bei regulierten Beratungsfragen eine Eskalation an menschliche Mitarbeiter erfolgte. Wesentliche Einschränkungen: Das Modell darf keine regulierte Beratung erteilen, darf keine falschen Produktbedingungen angeben und muss überprüfbar sein.

**Erstellung von KYC- und AML-Berichten.** Die Zusammenfassung komplexer Transaktionsmuster und Kundenprofile zur Überprüfung durch Analysten – als Ersatz für die bisher manuell durchgeführte Dokumentationsarbeit – erwies sich als glaubwürdiger Anwendungsfall mit geringerem Risiko für „Halluzinationen“, da das Modell die bereitgestellten Daten zusammenfasst, anstatt neue Aussagen zu generieren.

## Die Risiken, die die Produktion offenlegte

Der Übergang von der Demo- zur Produktionsumgebung im Finanzdienstleistungsbereich brachte eine Reihe von Risiken zutage, die architektonische Lösungen erforderten:

**Halluzinationen.** Große Sprachmodelle (LLMs) erzeugen falsch klingende, aber überzeugend wirkende Ergebnisse in einem Umfang, der je nach Aufgabentyp und Modell variiert. Bei Aufgaben zur Wiedergabe von Fakten neigt sogar GPT-4 zu Halluzinationen in einem Ausmaß, das für Compliance-Gutachten oder Kreditangaben inakzeptabel ist. Die wichtigste Abhilfemaßnahme ist die „Retrieval-Augmented Generation“ (RAG): Die Ausgabe des Modells soll auf abgerufenen, überprüfbaren Dokumenten basieren, anstatt sich allein auf parametrisches Wissen zu stützen.

**Prompt-Injection.** In Dokumenten oder Benutzernachrichten eingebettete böswillige Eingaben können das Verhalten des Modells beeinflussen. Im Finanzdienstleistungssektor, wo große Sprachmodelle (LLMs) nicht vertrauenswürdige Dokumente (Verträge, E-Mails, Kundeneingaben) verarbeiten, stellt die Prompt-Injection ein tatsächliches Sicherheitsrisiko im Produktivbetrieb dar und ist keineswegs nur ein theoretisches Risiko.

**Datenlecks.** Modelle, die anhand vertraulicher Daten feinabgestimmt oder mit diesen trainiert wurden, können diese Daten in ihren Ausgaben reproduzieren – ein erhebliches Risiko für personenbezogene Daten, Handelspositionen und Kundeninformationen. Architektonische Kontrollmaßnahmen (private Bereitstellung, Verwaltung von Daten im Kontext, Filterung der Ausgaben) sind erforderlich und nicht optional.

**Modellherkunft und Nachprüfbarkeit.** Die Aufsichtsbehörden erwarten von Finanzinstituten, dass sie automatisierte Entscheidungen erläutern. Ein LLM, das eine Bonitätsbewertung ohne nachprüfbaren Entscheidungsweg liefert, erfüllt nicht die Anforderungen an die Erklärbarkeit gemäß Artikel 22 der DSGVO, den Bestimmungen des EU-KI-Gesetzes zu KI mit hohem Risiko sowie den bestehenden Leitlinien der FCA zu Modellrisiken.

**Veraltetes Wissen.** LLMs unterliegen zeitlichen Begrenzungen beim Training. Ein Modell, das auf Daten bis Anfang 2023 trainiert wurde, verfügt über keine Kenntnisse zu regulatorischen Änderungen, Zinsentscheidungen oder Marktereignissen nach diesem Datum – eine erhebliche Einschränkung für Anwendungsfälle im Bereich der Echtzeit-Compliance oder der Marktkommentare, bei denen keine RAG-Funktionen oder Echtzeit-Abfragen zum Einsatz kommen.

## Anforderungen an die Unternehmensführung vor der Einführung

Die im Jahr 2023 tätigen Finanzdienstleister warteten nicht auf regulatorische Klarheit, bevor sie entsprechende Maßnahmen ergriffen – doch führende Institute führten Rahmenwerke für das Modellrisikomanagement (MRM) ein, die an die Leitlinien SR 11-7 und SS3/18 angelehnt waren:

**Modellinventar und Dokumentation.** Für geschäftliche Zwecke eingesetzte große Sprachmodelle (LLMs) erfordern eine Dokumentation hinsichtlich der Herkunft der Trainingsdaten, der Methodik der Feinabstimmung, bekannter Fehlermodi sowie der Leistung bei domänenspezifischen Validierungsdatensätzen.

**Human-in-the-Loop-Kontrollpunkte.** Bei regulierten Ergebnissen (Kreditentscheidungen, Compliance-Stellungnahmen, Kundeninformationen) war auch im Jahr 2023 eine Überprüfung durch einen Menschen weiterhin zwingend vorgeschrieben. Die Automatisierung kam beim Verfassen von Entwürfen und bei der Zusammenfassung zum Einsatz; die endgültige Freigabe erfolgte weiterhin durch einen Menschen.

**Anbieterrisiko.** Die Nutzung einer Modell-API eines Drittanbieters (OpenAI, Anthropic, Google) birgt das Risiko einer Anbieterkonzentration, das Risiko der Datenstandortbindung sowie das Risiko von Modelländerungen (Anbieter können Modelle ohne Vorankündigung aktualisieren). Unternehmensvereinbarungen und private Bereitstellungen mindern diese Risiken teilweise.

**Zusammenarbeit mit den Aufsichtsbehörden.** Die FCA, die PRA, die EZB und die FINRA haben im Jahr 2023 jeweils Veröffentlichungen oder Reden zum Thema KI-Governance herausgegeben. Die einheitliche Botschaft lautete: Die bestehenden Rahmenwerke für Modellrisiken gelten auch für KI, und Unternehmen sollten ihren Governance-Ansatz bereits vor dem Erscheinen offizieller Leitlinien proaktiv dokumentieren.

## Häufig gestellte Fragen

**Was ist der Unterschied zwischen einem großen Sprachmodell und einem Basismodell?**

Ein großes Sprachmodell (LLM) ist ein Modell, das anhand umfangreicher Textdaten trainiert wurde, um Sprache vorherzusagen und zu generieren. Ein Basismodell ist ein weiter gefasster Begriff für jedes große, vortrainierte Modell, das für verschiedene nachgelagerte Aufgaben angepasst (feingestimmt oder mit Eingabeaufforderungen versehen) werden kann – darunter LLMs, aber auch Bildverarbeitungsmodelle, Codemodelle und multimodale Modelle. GPT-4 ist sowohl ein LLM als auch ein Basismodell. DALL-E 3 ist ein Basismodell, jedoch kein LLM. In der Praxis werden die Begriffe häufig synonym verwendet, wenn es um Systeme zur Textgenerierung geht.

**Was versteht man unter „Retrieval-Augmented Generation“ und warum ist dies für die Finanzdienstleistungsbranche von Bedeutung?**

RAG kombiniert ein Sprachmodell mit einem Abrufsystem: Anstatt sich ausschließlich auf das parametrische Wissen des Modells zu stützen (das, was es während des Trainings gelernt hat), ruft RAG zum Zeitpunkt der Inferenz relevante Dokumente ab und stellt diese als Kontext bereit. Dies reduziert Halluzinationen bei faktenbezogenen Aufgaben erheblich, da das Modell den bereitgestellten Text synthetisiert, anstatt gelernte Fakten abzurufen. Im Finanzdienstleistungsbereich ermöglicht RAG Anwendungsfälle wie die Überwachung regulatorischer Änderungen (es werden stets die aktuellen Vorschriften abgerufen) und die Vertragsprüfung (das Modell wird auf den tatsächlichen Vertragstext gestützt), die bei einem reinen Generierungsansatz zu anfällig für Halluzinationen wären.

**Wie sollten Finanzinstitute im Jahr 2023 im Zusammenhang mit dem Einsatz generativer KI mit dem EU-KI-Gesetz umgehen?**

Das EU-KI-Gesetz befand sich im Jahr 2023 noch im Gesetzgebungsverfahren (im März 2024 vom Europäischen Parlament verabschiedet, im August 2024 in Kraft getreten). Allerdings führten Unternehmen mit Geschäftstätigkeit in der EU oder mit Kunden in der EU bereits eine Bestandsaufnahme ihrer Projekte durch. Risikoreiche KI-Systeme in den Bereichen Bonitätsbewertung, Einstellungsentscheidungen und kritische Infrastruktur erfordern Konformitätsbewertungen, Mechanismen zur menschlichen Aufsicht sowie ein Audit-Protokoll. Modelle der Allzweck-KI (GPAI) – zu denen auch Grundmodelle wie GPT-4 gehören – unterliegen eigenen Anforderungen hinsichtlich Transparenz und systemischer Risiken. Unternehmen, die bereits 2023 mit der Dokumentation und der Einrichtung von Governance-Strukturen begonnen hatten, waren für die Umsetzungsfristen besser aufgestellt.

**Worin besteht der praktische Unterschied zwischen Feinabstimmung und Prompt-Engineering bei der Bereitstellung von LLM-Modellen in Unternehmen?**

Durch das Fine-Tuning werden die Gewichte des Modells angepasst, indem das Training anhand domänenspezifischer Daten fortgesetzt wird – dadurch werden dem Modell neues Wissen und neue Verhaltensmuster vermittelt. Dies erfordert beschriftete Trainingsdaten, Rechenressourcen sowie eine fortlaufende Wartung, da die Basismodelle aktualisiert werden. Prompt-Engineering (einschließlich „Few-Shot“-Beispielen und System-Prompts) prägt das Verhalten zum Zeitpunkt der Inferenz, ohne die Gewichte zu verändern – es lässt sich schneller implementieren und aktualisieren, ist jedoch durch das bereits vorhandene Wissen des Basismodells begrenzt. Für die meisten Implementierungen im Finanzdienstleistungsbereich im Jahr 2023 war die Kombination aus RAG und Prompt-Engineering der bevorzugte Ausgangspunkt; das Fine-Tuning wurde für Fälle vorbehalten, in denen das Modell firmeneigene Terminologie erlernen oder strenge Ausgabeformate einhalten musste.

## Literaturverzeichnis

- Vaswani, A. et al. (2017). [Attention Is All You Need ⧉](https://arxiv.org/abs/1706.03762 "Attention Is All You Need").
- OpenAI (2023). [Technischer Bericht zu GPT-4 ⧉](https://arxiv.org/abs/2303.08774 "GPT-4 Technical Report").
- Touvron, H. et al., Meta AI, (2023). [Llama 2: Offene Basis- und feinabgestimmte Chat-Modelle ⧉](https://arxiv.org/abs/2307.09288 "Llama 2").
- Jiang, A. et al., Mistral AI (2023). [Mistral 7B ⧉](https://arxiv.org/abs/2310.06825 "Mistral 7B").
