---
title: "Die Entstehung der Express Transaction Credits Plattform"
subtitle: "Ein umfassendes Framework für die nächste Generation von ERC-223-Tokens"
description: "Ein umfassendes Framework für die nächste Generation Ethereum-Request-for-Comment-konformer Tokens auf Basis des ERC-223-Standards entwickeln."
date: "February 15, 2018"
language: "de"
locale: "de_DE"
banner: "https://cloudcdn.pro/stocks/images/tarik-haiga-3637943.webp"
banner_alt: "Große weiße Säulen"
keywords: "Ethereum, ERC-223, ERC-20, EXTC, Express Transaction Credits, Blockchain, Zahlungen, Tokens, Kredite, dezentrale Finanzen"
---


![Riesige weiße Säulen](https://cloudcdn.pro/stocks/images/tarik-haiga-3637943.webp).class=\"img-fluid clearfix\"

> **Zusammenfassung / Wichtigste Erkenntnisse**
>
> - **Das Grundproblem.** ERC-20, der im Jahr 2018 vorherrschende Token-Standard von Ethereum, wies einen strukturellen Mangel auf: Token, die direkt an eine Smart-Contract-Adresse übertragen wurden, wurden stillschweigend vernichtet, wenn der Vertrag keinen Handler enthielt. Jede auf ERC-20 basierende Zahlungsplattform übernahm dieses Risiko ([Ethereum EIPs](https://eips.ethereum.org/EIPS/eip-20 "EIP-20: Token Standard")).
> - **ERC-223 als Lösung.** ERC-223 schrieb vor, dass Empfängerverträge eine Funktion `tokenFallback(address, uint, bytes)` implementieren mussten. Fehlt diese, wurde die Übertragung atomar rückgängig gemacht. Es konnten keine Token unbemerkt verloren gehen ([Ethereum EIPs GitHub](https://github.com/ethereum/EIPs/issues/223 "ERC-223 Token Standard Proposal")).
> - **Die fünf Vertragsgrundelemente von EXTC:** Token-Identität (Name, Symbol, 18-stellige Dezimalgenauigkeit), festgelegtes Angebot, ERC-223-konforme Übertragung, Auszahlung an Unternehmen mittels Mehrfachsignatur sowie zeitgesteuerte Daueraufträge, die an die Blockhöhe gebunden sind.
> - **Der Mechanismus für besicherte Kredite.** Die Kreditnehmer hinterlegten EXTC-Token in einem Treuhandvertrag; der Vertrag gab die Kreditmittel nach Erhalt der Sicherheiten atomar frei, ohne Verzögerungen durch die Bonitätsprüfung oder die Genehmigung durch einen Kreditausschuss.
> - **Was das Experiment über die Grenzen von Ethereum aufgedeckt hat.** Bei einem Mainnet-Durchsatz von ca. 15 TPS und Gasgebühren von 0,10 bis 1,00 US-Dollar pro Transaktion auf dem Höchststand im Januar 2018 war ein Zahlungsnetzwerk, das selbst Volumina im Überweisungsmaßstab verarbeitet, auf dem öffentlichen Ethereum ohne Layer-2-Infrastruktur weder wirtschaftlich noch technisch realisierbar.

---

## Das Designproblem: Warum ERC-20 nicht ausreichte

Der ERC-20-Standard, der 2015 vorgeschlagen und im Ethereum Improvement Proposal 20 formalisiert wurde, definierte die kanonische Schnittstelle für fungible Token, die den ICO-Boom der Jahre 2017–2018 befeuerte. Seine sechs Kernfunktionen – `totalSupply`, `balanceOf`, `transfer`, `transferFrom`, `approve` und `allowance` – reichten für die einfache Ausgabe und den Austausch von Token aus.

Für eine Zahlungsplattform wies ERC-20 jedoch einen produktionskritischen Fehler auf. Die Funktion `transfer(address _to, uint256 _value)` verschob Token an beliebige Adressen, einschließlich Vertragsadressen, ohne dabei Code im empfangenden Vertrag auszulösen. Ein Vertrag, der nicht ausdrücklich darauf programmiert war, eingehende ERC-20-Übertragungen zu verfolgen, hatte keine Möglichkeit, diese zu erkennen. Auf diese Weise gesendete Token waren dauerhaft verloren, da es keinen Mechanismus zur Wiederherstellung gab.

Die Ethereum-Community schätzte, dass bis Mitte 2018 durch diesen Mechanismus ERC-20-Token im Wert von mehreren zehn Millionen Dollar unwiederbringlich verloren gegangen waren. Der Aufbau einer Zahlungsplattform, auf der Überweisungen unbemerkt fehlschlagen und die Guthaben der Nutzer vernichten konnten, war nicht akzeptabel.

## Die ERC-223-Lösung: Atomtransfer mit Benachrichtigung

ERC-223, das auf dem GitHub-Issue-Tracker für Ethereum-EIPs vorgeschlagen wurde, löste das Problem der „Silent Losses“, indem es die Anforderungen an eine Token-Übertragung änderte. Gemäß ERC-223 wurde geprüft, ob die Empfängeradresse Vertrags-Code enthielt (`transfer(address _to, uint256 _value, bytes _data)`). War dies der Fall, rief die Übertragung `_to.tokenFallback(address _from, uint256 _value, bytes _data)` auf.

Die entscheidende Eigenschaft: Sollte der Empfängervertrag `tokenFallback` nicht implementieren, wurde die gesamte Übertragungstransaktion rückgängig gemacht. Es wurden keine Token vom Guthaben des Absenders abgebucht. Es wurden keine Token „eingeschlossen“. Die Übertragung war atomar – sie wurde entweder mit der Ausführung des Codes des Empfängers abgeschlossen oder schlug vollständig fehl, wobei der Zustand unverändert blieb.

Für EXTC bedeutete dies:

- **Zahlungen an Smart Contracts waren aufgrund ihrer Konzeption sicher.** Treuhandverträge, Multi-Sig-Wallets und Kreditverträge konnten EXTC-Token empfangen, ohne dass das Risiko bestand, dass Gelder unwiederbringlich verloren gingen.
- **Das Feld `_data` ermöglichte umfangreiche Zahlungsmetadaten.** Die Byte-Nutzlast konnte Rechnungsreferenzen, Routing-Codes oder Konformitätsbescheinigungen enthalten – Informationen, die bei einer einfachen ERC-20-Überweisung nicht übermittelt werden konnten.
- **Die Gas-Kosten waren geringfügig höher.** Der Aufruf von `tokenFallback` verursachte pro Übertragung etwa 2.000–5.000 Gas – ein geringer Mehraufwand bei den Gaspreisen des Jahres 2018.

## Die EXTC-Vertragsarchitektur

Der EXTC-Token-Vertrag war eine Solidity-Implementierung, die sich aus fünf Modulen zusammensetzte:

### 1. Token-Identität

```
string public name = "Express Transaction Credits";
string public symbol = "EXTC";
uint8 public decimals = 18;
```

Achtzehn Dezimalstellen ermöglichten EXTC eine Genauigkeit im Sub-Cent-Bereich, was der für Anwendungsfälle im Bereich von Mikrozahlungen und Mikrokrediten erforderlichen Granularität entsprach. Das Symbol `EXTC` war die im Token-Vertrag registrierte On-Chain-Kennung.

### 2. Festgelegtes Gesamtangebot

Das Gesamtangebot wurde bei Vertragsabschluss festgelegt und konnte durch spätere Prägungen nicht erhöht werden. Diese Gestaltungsentscheidung machte EXTC deflationär: Alle Token, die – durch irreversible Vernichtungsvorgänge – dauerhaft aus dem Umlauf genommen wurden, verringerten das Angebot, ohne dass ein Ersatz geschaffen wurde. Das Modell mit festem Angebot war 2018 bei der Gestaltung von Zahlungstoken Standard und spiegelte die von Bitcoin beeinflusste Annahme wider, dass deflationärer Druck ein Merkmal eines Tauschmittels sei.

### 3. ERC-223-konforme Kontostandsabfrage und Überweisung

Die zentrale Transferfunktion implementierte die vollständige ERC-223-Schnittstelle. Interne Saldenzuordnungen erfassten die Bestände jeder Adresse. Das Hilfselement `isContract(address)` unterschied zwischen EOA-Adressen (extern geführte Konten) und Vertragsadressen, um festzustellen, ob `tokenFallback` aufgerufen werden musste.

### 4. Unternehmensauszahlungen mit Mehrfachunterschrift

Die Zahlungsabläufe des Unternehmens erforderten eine gemeinsame Autorisierung: Kein einzelner Unterzeichner konnte einseitig eine Auszahlung über einem festgelegten Schwellenwert veranlassen. Der EXTC-Vertrag setzte ein „Zwei-von-N“-Mehrfachsignaturverfahren um:

1. Ein benannter Initiator schlug eine Überweisung vor und gab dabei den Empfänger, den Betrag und einen Nonce an.
2. Ein Mitunterzeichner hat den Nonce bestätigt.
3. Erst nachdem beide Signaturen in der Blockchain erfasst worden waren, wurde die Überweisung ausgeführt.

Dadurch wurde das Risiko eines Single-Point-of-Failure für Unternehmenskonten beseitigt, während der gesamte Autorisierungsablauf auf der Blockchain verblieb und ohne die Vermittlung einer Clearingstelle nachprüfbar blieb.

### 5. Zeitgebundene Daueraufträge mit Blockhöhe

Für wiederkehrende Zahlungen – Gehälter, Abonnements, planmäßige Kreditrückzahlungen – war eine Funktion für Daueraufträge erforderlich. EXTC implementierte dies als zeitgesteuerte Sperre: Ein Überweisungsdatensatz wurde im Vertrag mit dem Parameter `releaseBlock` gespeichert. Die Überweisung konnte erst ausgeführt werden, wenn die Blockhöhe von Ethereum den Wert `releaseBlock` erreicht hatte.

Die Blockhöhe als Zeitindikator war im Jahr 2018 eine pragmatische Entscheidung. Ethereum strebte ein Blockintervall von 15 Sekunden an, wodurch die Blockhöhe innerhalb eines Zeitraums von wenigen Minuten zu einem recht zuverlässigen Indikator für die reale Zeit wurde. Absolute Zeitstempel (`block.timestamp`) standen zwar zur Verfügung, waren jedoch innerhalb eines Zeitfensters von ±900 Sekunden anfällig für Manipulationen durch Miner, sodass die Blockhöhe die sicherere Referenz für Finanzkontrakte darstellte.

## Der Mechanismus für besicherte Sofortkredite

Die EXTC-Verleihprimitive war die komplexeste Komponente. Der Aufbau:

1. **Der Kreditnehmer sperrt Sicherheiten.** Der Kreditnehmer rief `lockCollateral(uint256 _collateralAmount)` auf und übertrug EXTC-Token über einen ERC-223-`tokenFallback` an das Treuhandkonto des Kreditvertrags.
2. **Prüfung der Beleihungsquote.** Der Vertrag übernahm eine voreingestellte Beleihungsquote (z. B. 50 %) und berechnete den maximalen Kreditbetrag auf der Grundlage der hinterlegten Sicherheiten.
3. **Sofortige Auszahlung des Kredits.** Sofern die Sicherheiten den Mindestschwellenwert erfüllten, wurde der Kreditbetrag im Rahmen des Vertrags unverzüglich an die Adresse des Kreditnehmers überwiesen. Keine Warteschlange bei der Kreditprüfung, kein Kreditausschuss, keine Verzögerung bei der Abwicklung.
4. **Rückzahlung und Freigabe.** Bei Rückzahlung – Kapitalbetrag zuzüglich eines festen Zinssatzes – gab der Vertrag die Sicherheiten an den Kreditnehmer zurück. Bei Nichtrückzahlung durch `releaseBlock` wurde eine automatische Verwertung ausgelöst: Der Vertrag übertrug die Sicherheiten an die vom Kreditgeber angegebene Adresse.

Der gesamte Ablauf wurde durch den Vertragscode geregelt. Keine der beiden Parteien musste der anderen vertrauen oder sich auf einen Vermittler verlassen, um die Bedingungen durchzusetzen.

## Was das Experiment ergab

Die Vertragsarchitektur von EXTC war technisch schlüssig. ERC-223 behob die schwerwiegendste Sicherheitslücke von ERC-20. Die Primitive für Mehrfachsignaturen und Zeitverriegelungen ließen sich direkt auf reale Zahlungsabläufe in Unternehmen übertragen. Der Mechanismus für besicherte Kredite zeigte, dass besicherte Kreditvergabe vollständig automatisiert und auf der Blockchain selbstdurchsetzbar sein kann.

In der Praxis zeigten sich zwei Einschränkungen:

**Gasgebühren.** Auf ihrem Höchststand im Januar 2018 erreichten die Gasgebühren bei Ethereum 50–100 Gwei, wodurch eine einzelne Übertragung eines ERC-223-Tokens 0,50–2,00 US-Dollar kostete. Für Mikrozahlungen oder Überweisungen im Wert von 10 bis 50 US-Dollar waren diese Gebühren unerschwinglich.

**Durchsatz.** Das Gaslimit pro Block im Ethereum-Mainnet lag Anfang 2018 bei etwa 8 Millionen Gas. Eine ERC-223-Übertragung verbrauchte etwa 50.000 bis 80.000 Gas. Das Netzwerk konnte daher etwa 100–160 EXTC-Token-Transfers pro Block verarbeiten, was bei einem Blockintervall von 15 Sekunden etwa 7–11 Transfers pro Sekunde entspricht. Eine solche Skalierung des Zahlungsnetzwerks – Hunderte oder Tausende von Transaktionen pro Sekunde – war auf dem öffentlichen Ethereum-Netzwerk ohne eine Layer-2-Infrastruktur nicht realisierbar, die zu diesem Zeitpunkt noch nicht in produktionsreifer Form vorlag.

Es handelte sich hierbei um infrastrukturelle Einschränkungen und nicht um Konstruktionsfehler in EXTC. Die Vertragslogik war korrekt. Die zugrunde liegende Blockchain war noch nicht in der Lage, ein Zahlungsvolumen im Umfang der Finanzbranche zu bewältigen.

## Die Ideen, die in die Produktion gelangten

Mehrere Entwurfsmuster aus EXTC wurden im Rahmen der anschließenden Entwicklung validiert:

**Die Übertragung von Atomic-Token mit Benachrichtigung des Empfängers** – das Kernmerkmal von ERC-223 – bildete die Grundlage für ERC-777 (2019), das das Benachrichtigungsmodell erweiterte und später in DeFi-Kreditprotokolle integriert wurde. Das Muster `tokenFallback` taucht in der gesamten modernen DeFi-Architektur auf.

**Die Mehrfachsignatur-Autorisierung für Unternehmensauszahlungen** – das Verfahren, bei dem vor der Ausführung mehrere On-Chain-Signaturen erforderlich sind – entwickelte sich zum Standardmodell für das DAO-Finanzmanagement und institutionelle Verwahrungslösungen. Gnosis Safe, das 2018 eingeführt wurde, hat dieses Verfahren in großem Maßstab populär gemacht.

**Durch Sicherheiten besicherte Sofortkredite ohne Zwischenhändler** – der Mechanismus, bei dem Sicherheiten in einem Treuhandkonto hinterlegt und die Kreditmittel automatisch freigegeben werden – bildet das grundlegende Konzept von DeFi-Kreditprotokollen wie Compound (2018) und Aave (2020).

**Zeitverriegelungen auf Blockhöhe für geplante Zahlungen** – also das Verfahren, den Zeitpunkt der zukünftigen Ausführung im Vertrag festzulegen – kommen in Verträgen zur Token-Freigabe, bei verzögerten Governance-Anträgen sowie bei der Gestaltung von TWAP-Orakeln (Time-Weighted Average Price) im gesamten DeFi-Ökosystem zum Einsatz.

Das EXTC-Experiment erreichte keinen Serienreife-Stand. Die für die Realisierbarkeit des Entwurfs erforderliche Infrastruktur benötigte noch drei bis fünf Jahre, um ausgereift zu sein. Die im Rahmen des Experiments aufgeworfenen gestalterischen Fragen waren für das Jahr 2018 genau die richtigen.

## Häufig gestellte Fragen

**Warum wurde ERC-223 nie als vorherrschender Token-Standard eingeführt, obwohl er die Schwachstelle von ERC-20 behoben hat?**

ERC-223 verlangte von Empfänger-Verträgen die Implementierung von `tokenFallback`, wodurch die Abwärtskompatibilität mit den Tausenden von Verträgen, die bereits für ERC-20-Token bereitgestellt worden waren, unterbrochen wurde. Das bestehende ERC-20-Ökosystem war zu groß, um migriert zu werden. Nachfolgende Vorschläge – insbesondere ERC-777 und ERC-1363 – gingen dasselbe Problem mit unterschiedlichen Kompromissen hinsichtlich der Kompatibilität an, doch ERC-20 blieb durch eine Kombination aus Netzwerkeffekten und der Einführung von „Wrapped-Token“-Mustern, die das Szenario eines „Silent Loss“ vermieden, weiterhin dominant.

**Was ist mit dem EXTC-Token und der Plattform geschehen?**

EXTC war ein Proof-of-Concept- und Frühphasen-Forschungsprojekt aus dem Jahr 2018. Der breitere ICO- und Zahlungstoken-Markt schrumpfte im Zeitraum 2018–2019 drastisch, als die Skalierbarkeitsgrenzen von Ethereum und die regulatorische Unsicherheit deutlich wurden. Die im EXTC-Design verankerten Ideen tauchten später in anderen Protokollen wieder auf, die Zugang zu Layer-2-Infrastruktur, besseren Werkzeugen und klareren regulatorischen Rahmenbedingungen hatten.

**Inwiefern unterscheidet sich das Modell der besicherten Kredite von EXTC von modernen DeFi-Protokollen wie Aave?**

Der Kernmechanismus ist derselbe: Sicherheiten hinterlegen, einen Kredit in Höhe des LTV-Verhältnisses erhalten, zurückzahlen oder eine Liquidation riskieren. Die Unterschiede bestehen darin, dass: (1) moderne DeFi-Protokolle Orakel-Preis-Feeds für einen dynamischen LTV anstelle fester Verhältnisse verwenden; (2) sie algorithmische Zinssätze nutzen, die auf die Auslastung des Pools reagieren; (3) sie laufen auf Layer-2-Netzwerken, deren Gasgebühren 10- bis 100-mal niedriger sind als im Mainnet von 2018; (4) Aave und Compound haben formelle Sicherheitsaudits durchlaufen und verfügen über Liquidität in Milliardenhöhe, was empirisch belegt, dass das Grundmodell solide ist.

**Welche Einschränkungen gab es hinsichtlich der Solidity-Version Anfang 2018?**

Der EXTC-Vertrag wurde für Solidity 0.4.x geschrieben, die Anfang 2018 vorherrschende Version. Solidity 0.4 verfügte nicht über viele Sicherheitsfunktionen, die in späteren Versionen eingeführt wurden: Überprüfung auf Ganzzahlüberlauf (in 0.8.0 automatisch hinzugefügt), `require`/`revert` mit Fehlermeldungen (in 0.4 eingeschränkt) sowie explizite Funktionssichtbarkeit (Standard war in 0.4 „public“). Der Vertrag stützte sich auf die SafeMath-Bibliothek von OpenZeppelin, um Überläufe zu verhindern – ein gängiges Verfahren, bevor der Compiler dies nativ durchsetzte.

## Literaturverzeichnis

- Ethereum Foundation (2015). [EIP-20: Token-Standard ⧉](https://eips.ethereum.org/EIPS/eip-20 "EIP-20 Token Standard").
- Dexaran, Ethereum GitHub, (2017). [Vorschlag für den ERC-223-Token-Standard ⧉](https://github.com/ethereum/EIPs/issues/223 "ERC-223 discussion").
- OpenZeppelin (2018). [OpenZeppelin-Verträge – SafeMath ⧉](https://github.com/OpenZeppelin/openzeppelin-contracts "OpenZeppelin Contracts").
- Ethereum Foundation (2014). [Ethereum-Whitepaper ⧉](https://ethereum.org/whitepaper "Ethereum Whitepaper").
