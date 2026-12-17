---
title: "ISO 20022-konforme Zahlungsdateien automatisieren mit Pain001"
subtitle: "Pain001: die Open-Source-Python-Bibliothek, die ISO-20022-Compliance vereinfacht"
description: "Automatisieren Sie die Erstellung ISO-20022-konformer pain.001-Zahlungsdateien aus CSV- oder SQLite-Quellen mit Pain001, der quelloffenen Python-Bibliothek."
date: "September 29, 2023"
language: "de"
locale: "de_DE"
banner: "https://cloudcdn.pro/stocks/images/andrea-de-santis-T3Qen8vVgRc.webp"
banner_alt: "Ein sehr hohes Gebäude mit zahlreichen Öffnungen"
keywords: "ISO 20022, pain.001, Pain001, Python, Zahlungen, Automatisierung, CBPR+, HVPS+, SEPA, Compliance, Überweisungen"
---


> **Zusammenfassung / Wichtigste Erkenntnisse**
>
> - **ISO 20022 pain.001** (CustomerCreditTransferInitiation) ist das strukturierte XML-Nachrichtenformat, das zur Einleitung von Überweisungen im Rahmen von SEPA (EPC-SCT-Regelwerk) und CBPR+ (SWIFTs Standard für grenzüberschreitende Nachrichtenübermittlung, der ab November 2025 für Korrespondenzbanken verbindlich ist) verwendet wird.
> - **[pain001 ⧉][00]** liest Zahlungsdaten aus CSV- oder SQLite-Dateien ein, ordnet die Zeilen der Nachrichtenhierarchie „pain.001.001.09“ zu (GrpHdr → PmtInf → CdtTrfTxInf), und generiert mithilfe eines Vorlagengenerators eine konforme XML-Datei – drei Zeilen Python-Code von den Daten bis zum validierten XML.
> - Vor dem Schreiben der Ausgabe wird für jede generierte Datei **eine XSD-Validierung** durchgeführt; die Bibliothek löst eine aussagekräftige Ausnahme aus, in der das fehlerhafte Element, die Kardinalität oder die Typinkongruenz angegeben wird, sodass Fehler bereits bei der Generierung und nicht erst bei der Übermittlung an die Bank erkannt werden.
> - **CtrlSum und NbOfTxs** werden aus dem Transaktionssatz berechnet und nicht manuell eingegeben – wodurch der häufigste Grund für die Ablehnung von Zahlungsdateien bei SEPA- und CBPR+-Verarbeitungsgateways beseitigt wird.
> - Sowohl die Nachrichtenvarianten **SEPA-Überweisung** (EUR, innerhalb des SEPA-Raums) als auch **CBPR+** (grenzüberschreitend, mehrere Währungen) werden über den Parameter `message_type` unterstützt, wobei Unterschiede bei der Validierung auf Feldebene intern abgewickelt werden.

[**pain001 ⧉**][00] ist eine Open-Source-Python-Bibliothek zur Erstellung von ISO 20022-Zahlungsauslösungsdateien. Sie liest Zahlungsdaten aus einer strukturierten Eingabe (CSV oder SQLite) aus, validiert die Daten, erstellt ein konformes XML-Dokument im Format „pain.001.001.09“ und validiert die Ausgabe anhand des ISO 20022-XSD-Schemas – und das alles mit einem einzigen Funktionsaufruf.

In diesem Artikel werden die Nachrichtenstruktur „pain.001“ gemäß ISO 20022, die Zuordnung von Eingabedaten zu Nachrichtenelementen durch „pain001“, die Validierungspipeline sowie die Konfigurationsoptionen „SEPA“ und „CBPR+“ beschrieben.

## ISO 20022 pain.001 – Nachrichtenstruktur

Die ISO 20022-Nachricht „pain.001.001.09“ (CustomerCreditTransferInitiation) umfasst drei Ebenen:

**GrpHdr** (Gruppenkopf) – einer pro Datei:

| Element | Beschreibung | Beispiel |
|---|---|---|
| `MsgId` | Eindeutige Nachrichtenkennung | `ACME20240115-001` |
| `CreDtTm` | Erstellungsdatum und -uhrzeit | `2024-01-15T09:00:00` |
| `NbOfTxs` | Gesamtzahl der Transaktionen | `3` |
| `CtrlSum` | Summe aller in Auftrag gegebenen Beträge | `15000.00` |
| `InitgPty/Nm` | Name der antragstellenden Partei | `Acme Corp` |

**PmtInf** (Zahlungsinformationen) – eine oder mehrere pro Datei; gruppiert Transaktionen nach Schuldnerkonto und Zahlungsdatum:

| Element | Beschreibung |
|---|---|
| `PmtInfId` | Identifikationscode für Zahlungsinformationen |
| `PmtMtd` | Zahlungsart – bei Überweisung stets `TRF` |
| `ReqdExctnDt/Dt` | Gewünschter Ausführungstermin |
| `Dbtr/Nm` | Name des Schuldners (Absenders) |
| `DbtrAcct/Id/IBAN` | IBAN des Zahlungspflichtigen |
| `DbtrAgt/FinInstnId/BICFI` | BIC der Debitorenbank |

**CdtTrfTxInf** (Informationen zur Gutschriftsüberweisung) – eine oder mehrere pro PmtInf-Block:

| Element | Beschreibung |
|---|---|
| `PmtId/EndToEndId` | End-to-End-Referenz (wird über die gesamte Kette hinweg beibehalten) |
| `Amt/InstdAmt` | Auftragssumme mit Währungsangabe |
| `CdtrAgt/FinInstnId/BICFI` | BIC der Gläubigerbank |
| `Cdtr/Nm` | Name des Gläubigers (Insolvenzverwalters) |
| `CdtrAcct/Id/IBAN` | IBAN des Zahlungsempfängers |
| `RmtInf/Ustrd` | Unstrukturierte Angaben zu Überweisungen (Rechnungsnummer usw.) |

## XML aus CSV generieren

Ein minimaler Aufruf von „pain001“:

```python
from pain001 import create_xml_v9

create_xml_v9(
    data_file="payments.csv",
    data_file_type="csv",
    xml_file_path="output/pain001.xml"
)
```

In der CSV-Datei werden Spaltennamen den Nachrichtenfeldern zugeordnet. Ein einfaches Beispiel:

```csv
id,date,nb_of_txs,ctrl_sum,initiating_party_name,debtor_name,debtor_account_IBAN,debtor_agent_BIC,creditor_name,creditor_account_IBAN,creditor_agent_BIC,instd_amt,instd_amt_ccy,end_to_end_id,remittance_info
1,2024-01-15,1,1000.00,Acme Corp,Acme Corp,GB29NWBK60161331926819,NWBKGB2L,Supplier Ltd,DE89370400440532013000,COBADEFFXXX,1000.00,EUR,ACME20240115001,INV-2024-0042
```

Bei einzeiligen Dateien liest die Bibliothek die Werte `ctrl_sum` und `nb_of_txs` aus der CSV-Zeile aus. Bei mehrzeiligen Dateien (mehrere Transaktionen in einem Stapel) berechnet „pain001“ diese Werte anhand des Transaktionssatzes, anstatt sich auf die Eingabewerte zu verlassen, wodurch Unstimmigkeiten vermieden werden.

Die SQLite-Schnittstelle verwendet dieselbe Konvention für Spaltennamen. Übergeben Sie `data_file_type="sqlite"` und den Pfad `data_file` zu einer SQLite-Datenbankdatei; pain001 liest standardmäßig die Tabelle `payment`.

## Generierte XML-Struktur

Ein korrekt gerendertes „pain.001.001.09“-Dokument für die obige CSV-Zeile:

```xml
<Document xmlns="urn:iso:std:iso:20022:tech:xsd:pain.001.001.09">
  <CstmrCdtTrfInitn>
    <GrpHdr>
      <MsgId>ACME20240115-001</MsgId>
      <CreDtTm>2024-01-15T09:00:00</CreDtTm>
      <NbOfTxs>1</NbOfTxs>
      <CtrlSum>1000.00</CtrlSum>
      <InitgPty><Nm>Acme Corp</Nm></InitgPty>
    </GrpHdr>
    <PmtInf>
      <PmtInfId>ACME20240115-PMT-001</PmtInfId>
      <PmtMtd>TRF</PmtMtd>
      <ReqdExctnDt><Dt>2024-01-16</Dt></ReqdExctnDt>
      <Dbtr><Nm>Acme Corp</Nm></Dbtr>
      <DbtrAcct><Id><IBAN>GB29NWBK60161331926819</IBAN></Id></DbtrAcct>
      <DbtrAgt><FinInstnId><BICFI>NWBKGB2L</BICFI></FinInstnId></DbtrAgt>
      <CdtTrfTxInf>
        <PmtId><EndToEndId>ACME20240115001</EndToEndId></PmtId>
        <Amt><InstdAmt Ccy="EUR">1000.00</InstdAmt></Amt>
        <CdtrAgt><FinInstnId><BICFI>COBADEFFXXX</BICFI></FinInstnId></CdtrAgt>
        <Cdtr><Nm>Supplier Ltd</Nm></Cdtr>
        <CdtrAcct><Id><IBAN>DE89370400440532013000</IBAN></Id></CdtrAcct>
        <RmtInf><Ustrd>INV-2024-0042</Ustrd></RmtInf>
      </CdtTrfTxInf>
    </PmtInf>
  </CstmrCdtTrfInitn>
</Document>
```

## XSD-Validierungspipeline

Nach der Darstellung überprüft „pain001“ die Ausgabe anhand des XSD-Schemas ISO 20022 pain.001.001.09. Die Validierungsprüfungen umfassen:

- **Erforderliche Elemente**: GrpHdr/MsgId, GrpHdr/CreDtTm, GrpHdr/NbOfTxs und GrpHdr/CtrlSum sind alle erforderlich; das Fehlen eines dieser Elemente führt zu einem Validierungsfehler.
- **Eingabebeschränkungen**: IBAN-Format, BIC-Format (8 oder 11 Zeichen), Genauigkeit des Betrags (maximal 18 Ziffern, 5 Dezimalstellen).
- **Kardinalität**: mindestens ein `CdtTrfTxInf` pro `PmtInf`; mindestens ein `PmtInf` pro Dokument.
- **Aufzählungswerte**: `PmtMtd` muss bei Überweisungen `TRF` lauten; `Ccy` muss ein gültiger ISO-4217-Währungscode sein.

Wenn die Validierung fehlschlägt, löst „pain001“ ein `ValidationError` aus, das die LXML-Fehlermeldung enthält, in der der fehlerhafte XPath-Ausdruck, der Elementname und die Einschränkung angegeben sind. Dadurch werden Fehlkonfigurationen bereits bei der Generierung erkannt und nicht erst bei der Übermittlung an die Bank, wo Ablehnungscodes in der Regel weniger aussagekräftig sind.

## SEPA-Konfiguration im Vergleich zur CBPR+-Konfiguration

SEPA-Überweisungen (ISO 20022, Pain.001.001.09 gemäß dem EPC-SCT-Regelwerk) und CBPR+ (der SWIFT-Standard „Cross-Border Payments and Reporting Plus“) verwenden zwar dasselbe Nachrichtenschema, unterscheiden sich jedoch hinsichtlich der Pflichtfeldgruppen und der Wertebeschränkungen:

| Aspekt | SEPA-SCT | CBPR+ |
|---|---|---|
| Währung | Nur in Euro | Mehrere Währungen |
| IBAN ist obligatorisch | Ja | Ja (Gläubiger) |
| BIC ist obligatorisch | Nein (SEPA-Zonen-Routing) | Ja |
| Ladungsträger (`ChrgBr`) | `SLEV` | `DEBT`, `CRED` oder `SHAR` |
| Geltungsbereich | SEPA-Raum (36 Länder) | Globales Korrespondenzbankwesen |

Konfigurieren Sie den Nachrichtentyp über den Parameter `payment_initiation_message_type`:

```python
create_xml_v9(
    data_file="payments.csv",
    data_file_type="csv",
    xml_file_path="output/pain001.xml",
    payment_initiation_message_type="pain.001.001.09"  # default; also accepts "pain.001.001.03" for legacy SEPA
)
```

Die Einhaltung der CBPR+-Vorgaben wurde für das SWIFT-Korrespondenzbankgeschäft im November 2023 für eingehende Nachrichten und im November 2025 für ausgehende Nachrichten verbindlich vorgeschrieben. Zur Erstellung von CBPR+-konformen „pain.001“-Dateien muss das BIC-Feld ausgefüllt sein und das Element `ChrgBr` vorhanden sein.

## Häufig gestellte Fragen

**Was ist der Unterschied zwischen pain.001 und pain.008?** „pain.001“ (CustomerCreditTransferInitiation) leitet eine Überweisung ein – die Bank des Absenders belastet das Konto des Absenders und schreibt den Betrag dem Empfänger gut. pain.008 (CustomerDirectDebitInitiation) leitet eine Lastschrift ein – die Bank des Gläubigers zieht den Betrag vom Konto des Schuldners ein. pain001: Die Bibliothek generiert ausschließlich pain.001-Dateien.

**Auf welche ISO 20022-Version ist pain001 ausgerichtet?** Das primäre Ziel ist pain.001.001.09, die für CBPR+ erforderliche Version, die vom EPC für neue SEPA-Implementierungen vorgeschrieben ist. Die Bibliothek unterstützt zudem pain.001.001.03 (die ältere SEPA-Version) über den Parameter `payment_initiation_message_type` für Organisationen, die weiterhin ältere Bankschnittstellen nutzen.

**Kann pain001 mehrere Debitorenkonten in einer einzigen Datei verarbeiten?** Ja. Es können mehrere `PmtInf`-Blöcke mit unterschiedlichen Debitoren-IBANs erstellt werden, indem CSV-Zeilen mit unterschiedlichen Debitorenkonto-Werten gruppiert werden. pain001 erstellt einen `PmtInf`-Block pro eindeutiger Kombination aus (Debitoren-IBAN, Ausführungsdatum), wobei alle zugehörigen Transaktionen als `CdtTrfTxInf`-Unterelemente verschachtelt werden.

**Was geschieht, wenn die XSD-Validierung fehlschlägt?** pain001 löst ein `pain001.exceptions.ValidationError` mit der lxml-Validierungsmeldung aus. Die XML-Datei wird bei fehlgeschlagener Validierung nicht auf die Festplatte geschrieben, sodass nur gültige Dateien den Ausgabepfad erreichen. Häufige Fehlerursachen sind: IBAN im falschen Format, BIC mit weniger als 8 oder mehr als 11 Zeichen, Währungscode nicht gemäß ISO 4217 oder fehlende Pflichtelemente, wenn eine erforderliche CSV-Spalte fehlt.

## Literaturverzeichnis

1. Europäischer Zahlungsverkehrsrat. *SEPA-Überweisungsschema*: *Implementierungsrichtlinien für den Zahlungsverkehr vom Kunden zur Bank (v1.1)*. EPC, 2023. https://www.europeanpaymentscouncil.eu/sites/default/files/kb/file/2025-10/EPC132-08%20SCT%20C2PSP%20IG%202025%20V1.0.pdf
2. SWIFT. *CBPR+-Anwendungsrichtlinien – Einleitung einer Überweisung durch den Kunden (pain.001)*. SWIFT-Standards, 2023. https://www.swift.com/standards/iso-20022/cbpr-plus-usage-guidelines
3. ISO. *ISO 20022 – Finanzdienstleistungen – Universelles Nachrichtenformat für die Finanzbranche*. ISO.org, 2023. https://www.iso20022.org/
4. Rousseau, S. *pain001 – Generator für ISO 20022-Zahlungsdateien*. GitHub, 2023. https://github.com/sebastienrousseau/pain001

[00]: https://pain001.com/ "pain001: Automate ISO 20022-Compliant Payment File Creation"
[01]: https://www.iso20022.org/ "ISO 20022: Universal financial industry message scheme"
