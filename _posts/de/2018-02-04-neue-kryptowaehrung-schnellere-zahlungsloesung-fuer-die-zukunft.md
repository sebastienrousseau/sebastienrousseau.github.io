---
title: "Eine neue Kryptowährung und eine schnellere Zahlungslösung für die Zukunft"
subtitle: "EXTC Network: eine Vision für sofortige Zahlungen auf der Blockchain"
description: "Ein bedeutendes Kapitel in der Entwicklung der globalen Finanzlandschaft, geprägt von technologischer Innovation, geopolitischen Verschiebungen und nachhaltiger Finanzwirtschaft."
date: "February 4, 2018"
language: "de"
locale: "de_DE"
banner: "https://cloudcdn.pro/stocks/images/laureen-missaire-DBbuhMbAIsQ.webp"
banner_alt: "Ausgeschalteter Laptop auf einem braunen Holztisch"
keywords: "EXTC Network, Kryptowährung, schnellere Zahlungen, Ethereum, EIP20, Smart Contracts, Blockchain, grenzüberschreitende Zahlungen, finanzielle Inklusion"
---


![Ein sehr hohes Gebäude, das viele Löcher aufweist](https://cloudcdn.pro/stocks/images/laureen-missaire-DBbuhMbAIsQ.webp).class=\"img-fluid clearfix\"

> **Zusammenfassung / Wichtigste Erkenntnisse**
>
> - **Die Kernhypothese:** Smart Contracts auf der Ethereum-Plattform könnten den „Staffellauf“ der Korrespondenzbanken bei grenzüberschreitenden Zahlungen ersetzen, wodurch die Abwicklung innerhalb von Sekunden statt Tagen erfolgen und die Gebührenstruktur von 3–7 % entfallen würde ([Weltbank, 2018](https://www.worldbank.org/en/topic/migrationremittancesdiasporaissues/brief/migration-remittances-data "World Bank Remittance Prices")).
> - **Der spezifische Beitrag von ERC-223.** Der Standard behob die Schwachstelle des „Silent Token Loss“ in ERC-20, indem er vorschrieb, dass Smart Contracts eine Funktion `tokenFallback` bereitstellen müssen, wodurch fehlgeschlagene Übertragungen rückgängig gemacht werden, anstatt die Token unwiderruflich zu verbrennen ([Ethereum-EIPs](https://eips.ethereum.org/EIPS/eip-20 "EIP-20: Token Standard")).
> - **Die Zahlungsprimitive von EXTC.** Das Token-Design ermöglichte einzelne atomare Überweisungen, zeitgesteuerte Daueraufträge, Auszahlungen an Unternehmen mit Mehrfachsignatur sowie sofortige, durch Sicherheiten gedeckte Mikrokredite – und das alles ohne Clearingstelle.
> - **Was das Experiment ergab:** Das technische Konzept war schlüssig, doch das Ethereum-Mainnet verarbeitete im Jahr 2018 lediglich etwa 15 Transaktionen pro Sekunde. Für ein Zahlungsvolumen in großem Maßstab waren Layer-2-Lösungen erforderlich, die zu diesem Zeitpunkt noch nicht produktionsreif waren.
> - **Erbe.** Die architektonischen Konzepte von EXTC – programmierbares Geld, atomare Abwicklung, in die Compliance integrierte Token-Logik – fanden ihren Weg in spätere DeFi-Protokolle, CBDC-Konzepte und Rahmenwerke für tokenisierte Einlagen.

---

## Das Problem: Grenzüberschreitende Zahlungen im Jahr 2018

Internationale Zahlungen waren Anfang 2018 von Natur aus langsam, teuer und undurchsichtig. Eine Privatkundenüberweisung vom Vereinigten Königreich nach Südostasien erforderte in der Regel zwei bis vier Korrespondenzbanken, von denen jede eine Gebühr berechnete und die Abwicklungskette um einen Tag verlängerte. Die Datenbank „Remittance Prices Worldwide“ der Weltbank verzeichnete im ersten Quartal 2018 weltweit durchschnittliche Kosten von 6,9 % für eine Überweisung in Höhe von 200 US-Dollar.

Kryptowährungen hatten bereits gezeigt, dass digitales Peer-to-Peer-Bargeld technisch machbar war. Bitcoin wickelte Transaktionen weltweit in etwa zehn Minuten ab, und die programmierbare Ebene von Ethereum fügte Smart Contracts hinzu – selbstausführenden Code, mit dem Zahlungsregeln direkt in die Überweisung selbst kodiert werden konnten. Die Lücke zwischen dem, was auf der Blockchain technisch möglich war, und dem, was das herkömmliche Korrespondenzbankwesen leistete, war der Gestaltungsraum, in den EXTC vordrang.

## Die technische Grundlage: ERC-20 und seine Schwachstelle

Der ERC-20-Standard, der im Ethereum Improvement Proposal 20 formalisiert wurde, definierte die kanonische Schnittstelle für fungible Token: `balanceOf`, `transfer`, `transferFrom`, `approve` und `allowance`. Anfang 2018 war ERC-20 der vorherrschende Token-Standard, wobei Hunderte von Token im Mainnet bereitgestellt wurden.

Allerdings wies ERC-20 ein strukturelles Problem auf. Wenn Token mithilfe der Standardfunktion `transfer` direkt an eine Smart-Contract-Adresse gesendet wurden, hatte der Vertrag keine Möglichkeit, die eingehende Überweisung zu erkennen oder darauf zu reagieren. Auf diese Weise gesendete Token waren dauerhaft blockiert. Die Ethereum-Community schätzte, dass bis Mitte 2018 ERC-20-Token im Wert von mehreren Millionen Dollar auf diese Weise verloren gegangen waren.

ERC-223, vorgeschlagen von Dexaran im Ethereum-GitHub-Issue-Tracker, behob dieses Problem durch die Einführung einer Anforderung an empfangende Kontrakte, die Funktion `tokenFallback(address _from, uint _value, bytes _data)` zu implementieren. Wenn der empfangende Vertrag `tokenFallback` nicht implementierte, wurde die Übertragung rückgängig gemacht und die Token wurden an den Absender zurückgegeben. Dadurch wurden ERC-223-Übertragungen atomar: Entweder akzeptierte der Vertrag die Token und führte seine Logik aus, oder die Transaktion schlug sauber fehl.

## Das Design des EXTC-Tokens

Der „Express Transaction Credits“-Token wurde auf der Grundlage von fünf Kernmerkmalen konzipiert:

- **Name, Symbol und Dezimalstellen.** Standard-Identitätsfelder gemäß ERC-223 mit 18 Dezimalstellen für eine Genauigkeit im Sub-Cent-Bereich.
- **Gesamtangebot. Dieses** wird bei der Ausgabe festgelegt, wodurch EXTC zu einem deflationären Vermögenswert wird, da verlorene oder nicht beanspruchte Token nicht erneut ausgegeben werden können.
- **Guthaben und Überweisung.** Standardmäßige Lese- und Schreibfunktionen, erweitert um die Anforderungen von ERC-223 `tokenFallback`.
- **Unterstützung von Mehrfachsignaturen.** Für Unternehmensauszahlungen war vor der Ausführung die Mitunterzeichnung durch mehrere autorisierte Adressen erforderlich, wodurch Prüfpfade ohne eine zentrale Clearingstelle gewährleistet wurden.
- **Zeitgesteuerte Überweisungen.** Dank einer Funktion für Daueraufträge konnte EXTC zukünftige Zahlungen einplanen – eine Funktion, für die bei herkömmlichen Banküberweisungen externe Anweisungen erforderlich waren.

## Zahlungsprimitive, auf die die Plattform abzielt

Die Architektur von EXTC wurde entwickelt, um vier bestimmte Zahlungsabläufe zu ersetzen, die von den Altsystemen ineffizient abgewickelt wurden:

**Einzelatom-Zahlungen** – eine einmalige Überweisung, die in einer einzigen Ethereum-Transaktion abgewickelt wurde, im Mainnet von 2018 in der Regel innerhalb von 15 bis 30 Sekunden.

**Zeitgesteuerte Daueraufträge** – wiederkehrende Überweisungen, die als zeitgesteuerte Smart-Contract-Aufrufe kodiert sind, wodurch die Notwendigkeit entfällt, dass eine Bank regelmäßige Anweisungen entgegennimmt und erneut ausführt.

**Massenauszahlungen für Unternehmen** – Sammelzahlungen an mehrere Empfänger in einer einzigen Transaktion, wobei jede einzelne Überweisung eine Autorisierung durch mehrere Signaturen erfordert, wodurch Kosten und das Gegenparteirisiko reduziert werden.

**Durch Sicherheiten gedeckte Sofortkredite** – Die Kreditnehmer hinterlegten EXTC-Token als Sicherheit in einem Smart Contract; der Vertrag gab die Kreditmittel nach Eingang automatisch frei, ohne dass es zu Verzögerungen durch einen Kreditausschuss oder eine Bonitätsprüfung kam.

## Was das Experiment ergab

Das EXTC-Konzept war technisch schlüssig. Die ERC-223-Grundlage beseitigte die gravierendste Sicherheitslücke des vorherrschenden Token-Standards, und die Zahlungsprimitive ließen sich direkt auf reale Arbeitsabläufe abbilden, die im Korrespondenzbankgeschäft ineffizient abgewickelt wurden.

Die praktische Einschränkung war der Durchsatz von Ethereum. Im ersten Quartal 2018 verzeichnete das Mainnet durchschnittlich 15 Transaktionen pro Sekunde bei einem Gaslimit von etwa 8 Millionen pro Block. Ein Zahlungsnetzwerk, das auch nur einen kleinen Bruchteil des weltweiten Überweisungsvolumens abwickeln würde – die Weltbank schätzte für das Jahr 2017, dass 270 Millionen Migranten Geld in ihre Heimatländer überwiesen –, hätte das Mainnet innerhalb weniger Minuten überlastet.

Layer-2-Skalierungslösungen, insbesondere State Channels und die frühen Versionen der späteren Rollup-Technologie, waren im Jahr 2018 Gegenstand intensiver Forschung, waren jedoch noch nicht einsatzbereit. Das Lightning-Netzwerk war erst im Januar 2018 im Bitcoin-Mainnet gestartet, allerdings mit erheblichen Einschränkungen. Die technischen Voraussetzungen für den Betrieb eines blockchainbasierten Zahlungsnetzwerks im Umfang einer Korrespondenzbank waren noch nicht gegeben.

## Die Ideen, die überlebt haben

Mehrere architektonische Konzepte von EXTC und zeitgleichen Zahlungstoken-Projekten wurden durch die anschließende Entwicklung validiert:

**Programmierbares Geld** – also die direkte Verankerung von Zahlungsregeln in der Überweisungslogik – wurde zu einem zentralen Merkmal von DeFi-Kreditprotokollen wie Compound und Aave, die 2018 bzw. 2020 eingeführt wurden.

**Die atomare Abwicklung ohne Clearingstellen** – das Prinzip, dass eine Übertragung entweder vollständig gelingt oder rückgängig wird – ist mittlerweile eine grundlegende Anforderung in den Rahmenwerken für tokenisierte Einlagen und in den CBDC-Architekturen für den Großhandel, die von Zentralbanken wie der Bank of England und der Europäischen Zentralbank untersucht werden.

**Compliance-integrierte Token** – bei denen Übertragungsbeschränkungen und Meldepflichten direkt im Token-Vertrag selbst verankert sind – finden sich in regulierten Token-Standards wie ERC-1400 (Wertpapier-Token) sowie in den Entwürfen der Compliance-Ebene für das Projekt Agorá und ähnliche Tokenisierungsversuche unter Beteiligung mehrerer Zentralbanken.

Das EXTC-Experiment erreichte zwar nicht den Produktionsmaßstab, doch die darin aufgeworfenen Fragen – zu programmierbarer Abwicklung, atomaren Übertragungen und sich selbst durchsetzenden Zahlungsregeln – waren genau die richtigen Fragen für das Jahr 2018. Es dauerte weitere fünf Jahre, bis die zur Beantwortung dieser Fragen erforderliche Infrastruktur ausgereift war.

## Häufig gestellte Fragen

**Was war ERC-223 und warum hat EXTC diesen Standard anstelle von ERC-20 verwendet?**

ERC-20-Token, die direkt an Smart-Contract-Adressen gesendet wurden, gingen unbemerkt verloren, da die Smart Contracts keine Möglichkeit hatten, die eingehende Übertragung zu erkennen. ERC-223 behob dieses Problem, indem es vorschrieb, dass Empfänger-Verträge eine Funktion `tokenFallback` implementieren müssen; fehlte diese Funktion, wurde die Übertragung rückgängig gemacht, anstatt die Token zu verbrennen. EXTC übernahm ERC-223, um alle On-Chain-Übertragungen atomar und sicher zu gestalten.

**Warum konnten frühe Projekte im Bereich der Zahlungstoken nicht in einem Umfang skalieren, der es ermöglicht hätte, das Korrespondenzbankwesen zu ersetzen?**

Das Ethereum-Mainnet verarbeitete im Jahr 2018 etwa 15 Transaktionen pro Sekunde. Allein das weltweite Überweisungsvolumen – ohne Berücksichtigung von Handelsfinanzierungen oder Unternehmenszahlungen – würde Zehntausende von Transaktionen pro Sekunde erfordern. Die zur Erreichung dieses Durchsatzes erforderliche Layer-2-Skalierungsinfrastruktur war erst zwischen 2021 und 2023 produktionsreif.

**Was ist aus den Ideen geworden, die hinter EXTC standen?**

Die Kernkonzepte – programmierbare Zahlungsregeln, atomare Abwicklung, in Compliance-Vorgaben eingebettete Token-Logik – wurden von DeFi-Protokollen, regulierten Standards für Wertpapier-Token (ERC-1400) sowie in der Forschung zu digitalen Zentralbankwährungen übernommen. Die Rahmenwerke für tokenisierte Einlagen, die derzeit von Geschäftsbanken erprobt werden, gehen direkt auf die gestalterischen Fragen zurück, die frühe Experimente mit Zahlungstoken wie EXTC erstmals aufgeworfen haben.

**Inwiefern unterscheidet sich das EXTC-Konzept von 2018 von den Vorschlägen für tokenisierte Einlagen aus dem Jahr 2026?**

Das Abwicklungsmodell ist ähnlich – Token, die Geldforderungen repräsentieren und atomar in einem verteilten Hauptbuch übertragen werden. Die wesentlichen Unterschiede sind: (1) Die tokenisierten Einlagen von 2026 sind Verbindlichkeiten von Geschäftsbanken und keine Inhabertoken; (2) sie werden in genehmigungsbasierten oder hybriden Ledgern unter behördlicher Aufsicht und nicht im öffentlichen Mainnet abgewickelt; (3) die Einhaltung von Vorschriften und die Identitätsprüfung werden auf Protokollebene durchgesetzt und nicht den Teilnehmern überlassen.

## Literaturverzeichnis

- Ethereum Foundation (2018). [EIP-20: Token-Standard ⧉](https://eips.ethereum.org/EIPS/eip-20 "EIP-20 Token Standard").
- Dexaran, Ethereum GitHub, (2017). [Vorschlag für den ERC-223-Token-Standard ⧉](https://github.com/ethereum/EIPs/issues/223 "ERC-223 discussion").
- Weltbank, (2018). [Überweisungskosten weltweit – 1. Quartal 2018 ⧉](https://www.worldbank.org/en/topic/migrationremittancesdiasporaissues/brief/migration-remittances-data "World Bank Remittance Prices").
- Buterin, V., (2014). [Ethereum: Eine Plattform der nächsten Generation für Smart Contracts und dezentrale Anwendungen ⧉](https://ethereum.org/whitepaper "Ethereum Whitepaper").
