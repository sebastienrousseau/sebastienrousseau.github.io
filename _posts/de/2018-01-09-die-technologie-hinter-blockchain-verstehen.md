---
title: "Die Technologie hinter Blockchain verstehen"
subtitle: "Eine Kryptowährung auf Ethereum aufbauen — Schritt für Schritt"
description: "Eine Kryptowährung auf der Ethereum-Blockchain entwickeln: ein umfassender Leitfaden zur Blockchain-Entwicklung, Tokenisierung und Implementierung einer Kryptowährung."
date: "January 9, 2018"
language: "de"
locale: "de_DE"
banner: "https://cloudcdn.pro/stocks/images/adam-smigielski-K5mPtONmpHM.webp"
banner_alt: "Ausgeschalteter Laptop auf einem braunen Holztisch"
keywords: "Blockchain, Ethereum, Smart Contract, Kryptowährung, Solidity, Geth, dApps, ERC-20, Tokenisierung, Testnet"
---


![Abstrakte Blöcke eines digitalen Hauptbuchs, die durch Lichtspuren auf dunklem Hintergrund miteinander verbunden sind](https://cloudcdn.pro/stocks/images/adam-smigielski-K5mPtONmpHM.webp).class=\"img-fluid clearfix\"

> **Zusammenfassung / Wichtigste Erkenntnisse**
>
> - **Das Problem.** Digitales Geld erfordert eine Lösung für das Problem der doppelten Ausgabe: Es muss verhindert werden, dass dieselbe Einheit zweimal ausgegeben wird, ohne dass eine vertrauenswürdige Clearingstelle vorhanden ist. Das Bitcoin-Whitepaper aus dem Jahr 2008 löste dieses Problem, indem es vertrauenswürdige Vermittler durch kryptografische Nachweise und einen verteilten Konsens ersetzte ([Nakamoto, 2008](https://bitcoin.org/bitcoin.pdf "Bitcoin: A Peer-to-Peer Electronic Cash System")).
> - **Die Datenstruktur.** Eine Blockchain ist eine verkettete Liste von Blöcken, wobei jeder Block-Header den SHA-256-Hash des vorherigen Headers enthält. Durch diese Hash-Kette ist die Historie nur anfügbar: Die Änderung eines beliebigen früheren Blocks macht jeden nachfolgenden Hash ungültig und zwingt einen Angreifer dazu, alle nachfolgenden Proof-of-Work-Berechnungen erneut durchzuführen.
> - **Merkle-Bäume.** Die Transaktionen innerhalb eines Blocks werden zu einem binären Merkle-Baum gehasht. Der im Block-Header gespeicherte Root-Hash ermöglicht eine effiziente Überprüfung jeder einzelnen Transaktion, ohne den gesamten Block herunterladen zu müssen – dies bildet die Grundlage für schlanke SPV-Clients.
> - **Eine Erweiterung von Ethereum.** Im „Yellow Paper“ von Ethereum (2014) wurde die EVM vorgestellt – eine deterministische Stack-Maschine, die auf jedem Full-Node läuft. Smart Contracts sind Bytecode, der in der Blockchain bereitgestellt wird; sie werden auf allen Nodes identisch ausgeführt und atomar abgewickelt, wodurch vertrauenswürdige Vermittler durch selbstdurchsetzenden Code ersetzt werden ([Wood, 2014](https://ethereum.github.io/yellowpaper/paper.pdf "Ethereum Yellow Paper")).
> - **Praktische Bedeutung.** Jeder seit 2017 eingesetzte tokenisierte Vermögenswert, jede Stablecoin und jedes DeFi-Protokoll basiert auf diesen Grundlagen. Das Verständnis der Hash-Kette, des Merkle-Baums und des EVM-Ausführungsmodells ist die Voraussetzung für die Arbeit mit jedem Ethereum-basierten System.

---

## Das Problem, das die Blockchain gelöst hat

Vor der Einführung von Bitcoin erforderten digitale Zahlungen einen vertrauenswürdigen Vermittler – eine Bank, einen Zahlungsabwickler oder eine Clearingstelle –, um Doppelausgaben zu verhindern. Wenn Alice eine digitale Datei im Wert von 10 £ an Bob sendete, hinderte nichts in der Datei selbst sie daran, eine identische Kopie an Carol zu senden. Die Lösung in jedem bestehenden System war eine zentralisierte Buchführung: Da im Hauptbuch der Bank vermerkt war, dass das Geld ausgegeben worden war, konnte es nicht erneut ausgegeben werden.

Der Beitrag von Bitcoin bestand darin, dieses vertrauenswürdige Hauptbuch durch ein dezentrales Hauptbuch zu ersetzen, in dem die Aufzeichnungen aller Transaktionen auf Tausende unabhängiger Knoten verteilt sind. Das gegenseitige Misstrauen zwischen den Knoten wurde durch zwei Mechanismen in Sicherheit umgewandelt:

1. **Kryptografische Verknüpfung.** Jeder Transaktionsblock enthält den Hash des vorhergehenden Blocks. Eine Hash-Funktion ist eine deterministische Einwegabbildung: Bei jeder Eingabe erzeugt die Funktion eine Ausgabe fester Länge, und bereits die Änderung eines einzigen Bits in der Eingabe führt zu einer völlig anderen Ausgabe. Das bedeutet, dass jede Änderung an einem früheren Block alle nachfolgenden Blöcke ungültig macht.

2. **Proof-of-Work-Konsens.** Um einen neuen Block hinzuzufügen, muss ein Nonce-Wert gefunden werden, bei dem der Hash des Blocks unter einen Zielschwellenwert fällt – dessen Ermittlung ist rechenintensiv, dessen Überprüfung hingegen äußerst einfach. Dadurch wird das Umschreiben der Historie proportional zur Tiefe des zu verändernden Blocks aufwendig, da ein Angreifer den gesamten Proof-of-Work von diesem Block bis zur Spitze der Blockchain erneut durchführen muss.

Diese Kombination bedeutet, dass die längste Kette mit dem höchsten kumulativen Proof-of-Work naturgemäß jene ist, die von ehrlichen Teilnehmern gepflegt wird, die echte Ressourcen aufwenden.

## Die kryptografischen Bausteine

Die Blockchain-Technologie vereint drei bereits bestehende kryptografische Grundelemente zu einer neuen Architektur:

### SHA-256-Hash-Funktionen

SHA-256 (Secure Hash Algorithm 256-Bit) gehört zur SHA-2-Familie, die vom NIST standardisiert wurde. Er nimmt Eingaben beliebiger Länge entgegen und erzeugt eine 256-Bit-Ausgabe. Wesentliche Eigenschaften für den Einsatz in der Blockchain:

- **Deterministisch.** Dieselbe Eingabe führt stets zur gleichen Ausgabe.
- **Präbildresistenz.** Bei einer gegebenen Hash-Ausgabe ist es rechnerisch unmöglich, die Eingabe zu rekonstruieren.
- **Lawineneffekt.** Die Änderung eines einzigen Eingabebits bewirkt eine Änderung von etwa der Hälfte der Ausgabebits, wodurch eine Brute-Force-Suche ineffizient wird.
- **Kollisionsresistenz.** Es ist rechnerisch unmöglich, zwei unterschiedliche Eingaben zu finden, die denselben Hashwert ergeben.

Bitcoin wendet SHA-256 zweimal an (SHA-256d), um zusätzlichen Schutz vor Längenausweitungsangriffen zu bieten. Ethereum verwendet Keccak-256, eine Variante, die in die Endauswahl für SHA-3 gekommen war.

### Merkle-Bäume

Ein Merkle-Baum ist ein binärer Baum aus Hash-Werten. Jeder Blattknoten ist der Hash-Wert einer Transaktion. Jeder interne Knoten ist der Hash-Wert seiner beiden Unterknoten. Die Wurzel – die Merkle-Wurzel – fasst alle Transaktionen im Block in einem einzigen 32-Byte-Wert zusammen, der im Block-Header gespeichert ist.

Die praktische Konsequenz: Um zu überprüfen, ob eine bestimmte Transaktion in einem Block enthalten ist, benötigen Sie lediglich `log₂(n)` Hashes und nicht alle `n` Transaktionen. Bei einem Block mit 2.000 Transaktionen sind für die Überprüfung 11 Hashes statt 2.000 erforderlich – dies bildet die Grundlage für die vereinfachte Zahlungsüberprüfung (SPV) in Lightweight-Clients.

### Digitale Signaturen (ECDSA)

Die Transaktionsautorisierung bei Bitcoin und Ethereum erfolgt mithilfe des Elliptic Curve Digital Signature Algorithm (ECDSA) über die secp256k1-Kurve. Eine Transaktion wird mit einem privaten Schlüssel signiert; jeder Knoten kann die Signatur mithilfe des entsprechenden öffentlichen Schlüssels überprüfen, ohne den privaten Schlüssel zu kennen. Dadurch wird sichergestellt, dass nur der Inhaber des privaten Schlüssels eine Auszahlung von einer Adresse autorisieren kann.

Ethereum-Adressen entsprechen den letzten 20 Bytes des Keccak-256-Hashwerts des öffentlichen Schlüssels – eine Ableitung, die Adressen kompakt und übertragbar macht, während sie gleichzeitig kryptografisch mit dem Schlüsselpaar verknüpft bleiben.

## So funktioniert die Bitcoin-Blockchain

Ein Bitcoin-Block enthält drei logische Komponenten:

**Der Block-Header** – 80 Byte, bestehend aus: der Protokollversion, dem Hash des vorherigen Block-Headers, der Merkle-Wurzel der Transaktionen, einem Unix-Zeitstempel, dem aktuellen Schwierigkeitsziel und dem Nonce. Die Miner variieren den Nonce (und manchmal auch den Zeitstempel oder den Extra-Nonce in der Coinbase-Transaktion), bis der doppelte SHA-256-Hash des Headers unter den Schwierigkeitswert fällt.

**Die Transaktionsliste** – die geordnete Menge der in dem Block enthaltenen Transaktionen. Die Coinbase-Transaktion (die erste) weist die Blockprämie und die Transaktionsgebühren der Adresse des Miners zu.

**Die Kette** – die Verkettung der Header. Der kumulative Proof-of-Work in der Kette (die Summe aller zur Erzeugung jedes Blocks geleisteten Arbeit) bestimmt, welche Abzweigung die kanonische Kette ist. Knoten folgen stets der Kette mit dem höchsten kumulativen Arbeitsaufwand.

Die Blockzeit für Bitcoin ist auf 10 Minuten festgelegt. Der Schwierigkeitsgrad wird alle 2.016 Blöcke (etwa zwei Wochen) angepasst, um dieses Ziel beizubehalten, wenn sich die gesamte Hash-Rate des Netzwerks ändert.

## Die programmierbare Ebene von Ethereum

Ethereum hat das Transaktionsmodell von Bitcoin von der „Wertübertragung“ auf die „Codeausführung“ ausgeweitet. Die wichtigsten Neuerungen:

**Die Ethereum Virtual Machine (EVM).** Eine stapelbasierte virtuelle Maschine mit 256-Bit-Wörtern, die auf allen Full-Nodes deterministisch ausgeführt wird. Jeder Opcode ist mit expliziten Gas-Kosten verbunden. Die Rechenleistung ist durch das Block-Gaslimit begrenzt, wodurch verhindert wird, dass Endlosschleifen das Netzwerk zum Stillstand bringen. Alle Knoten, die denselben Bytecode im selben Zustand ausführen, müssen dieselbe Ausgabe erzeugen – dieser Konsens bei der Ausführung ist es, der Smart Contracts vertrauensunabhängig macht.

**Konten.** Ethereum verfügt über zwei Kontotypen: extern verwaltete Konten (EOAs), die durch private Schlüssel kontrolliert werden, und Vertragskonten, deren Code in der Blockchain gespeichert ist. Eine an eine Vertragsadresse gesendete Transaktion löst die Ausführung des Bytecodes des Vertrags aus.

**Zustand.** Der globale Zustand von Ethereum ist eine Zuordnung von Adressen zu Kontoständen (Nonce, Guthaben, Speicher, Code-Hash). Die Zustandswurzel – ein Merkle-Patricia-Trie aller Kontostände – ist in jedem Block-Header enthalten, was einen effizienten Nachweis des Zustands jedes beliebigen Kontos bei jeder beliebigen Blockhöhe ermöglicht.

**Gas.** Nutzer zahlen für jede EVM-Operation Gas (in ETH). Gas erfüllt zwei Funktionen: Es dient als Vergütung für Miner und Validatoren für deren Rechenleistung und begrenzt die Ressourcen, die eine einzelne Transaktion verbrauchen darf, wodurch Denial-of-Service-Angriffe durch kostspielige Operationen verhindert werden.

## Das Schreiben von Smart Contracts in Solidity

Solidity ist eine statisch typisierte, vertragsorientierte Sprache, die zu EVM-Bytecode kompiliert wird. Ein minimaler Token-Vertrag veranschaulicht die Kernkonzepte:

```solidity
pragma solidity ^0.8.0;

contract MyToken {
    string public name;
    string public symbol;
    uint8 public decimals;
    uint256 public totalSupply;
    mapping(address => uint256) public balanceOf;

    event Transfer(address indexed from, address indexed to, uint256 value);

    constructor(
        string memory _name,
        string memory _symbol,
        uint8 _decimals,
        uint256 _totalSupply
    ) {
        name = _name;
        symbol = _symbol;
        decimals = _decimals;
        totalSupply = _totalSupply;
        balanceOf[msg.sender] = _totalSupply;
    }

    function transfer(address _to, uint256 _value) external returns (bool) {
        require(balanceOf[msg.sender] >= _value, "Insufficient balance");
        balanceOf[msg.sender] -= _value;
        balanceOf[_to] += _value;
        emit Transfer(msg.sender, _to, _value);
        return true;
    }
}
```

Wichtige Feststellungen: `mapping(address => uint256)` ist ein EVM-Speicherlayout und keine Datenstruktur im Arbeitsspeicher – Lese- und Schreibvorgänge verursachen Gas-Kosten. `require` macht bei einem Fehler die gesamte Transaktion rückgängig und gibt nicht verwendetes Gas zurück. `event Transfer` gibt ein Protokoll aus, das Off-Chain-Indexer nutzen, um Transfers nachzuverfolgen, ohne den vollständigen Zustand erneut einlesen zu müssen. `constructor` wird einmalig bei der Bereitstellung ausgeführt; nachfolgende Aufrufe werden an die benannten Funktionen weitergeleitet.

Der ERC-20-Standard hat eine gemeinsame Schnittstelle für fungible Token formalisiert – `transfer`, `transferFrom`, `approve`, `allowance`, `balanceOf`, `totalSupply` – wodurch jeder ERC-20-konforme Token ohne spezielle Integration mit jeder ERC-20-kompatiblen Börse oder Wallet funktionieren kann.

## Vom Hauptbuch zur Finanzinfrastruktur

Die hier beschriebenen Blockchain-Grundelemente – Hash-Ketten, Merkle-Bäume, die EVM und ERC-20 – bildeten zwischen 2018 und 2026 die Grundlage für eine breitere Palette von Finanzanwendungen:

**Dezentrale Finanzen (DeFi).** Kreditprotokolle (Compound, Aave), automatisierte Market Maker (Uniswap) und Renditeaggregatoren werden alle als EVM-Smart-Contracts ausgeführt. Sie ersetzen die Clearing-, Verwahrungs- und Abwicklungsfunktionen traditioneller Finanzintermediäre durch selbstausführenden Code und On-Chain-Liquiditätspools.

**Tokenisierte Vermögenswerte.** Zentralbanken und Geschäftsbanken führen Pilotprojekte mit tokenisierten Einlagen, tokenisierten Anleihen und tokenisierten Geldmarktfonds auf genehmigungsbasierten Varianten von EVM-kompatiblen Blockchains durch. Die zugrunde liegenden Mechanismen – durch Hash-Funktionen gesicherte Zustandsübergänge, atomare Abwicklung, programmierbare Übertragungsregeln – sind direkte Ableger der Ethereum-Architektur aus dem Jahr 2014.

**Digitale Zentralbankwährungen.** Die CBDC-Forschung der Bank of England im Großhandelsbereich, das Programm der EZB zum digitalen Euro sowie das Projekt Agorá befassen sich alle mit DLT-Architekturen, die auf den grundlegenden Konzepten von Bitcoin und Ethereum basieren oder mit diesen kompatibel sind. Die Konsens- und Hash-Chain-Strukturen behalten ihre Relevanz auch dann, wenn sich das Berechtigungs- und Governance-Modell vollständig von dem öffentlicher Blockchains unterscheidet.

Der Weg vom Bitcoin-Whitepaper aus dem Jahr 2008 bis hin zur tokenisierten Finanzwelt des Jahres 2026 erstreckt sich über zwei Jahrzehnte, folgt jedoch einer schlüssigen technischen Entwicklung. Das Verständnis dafür, wie eine SHA-256-Hash-Kette Unveränderlichkeit gewährleistet, wie ein Merkle-Baum eine effiziente Verifizierung ermöglicht und wie die EVM Smart Contracts atomar ausführt, ist die Voraussetzung für die Bewertung jeglicher Behauptungen darüber, was die Blockchain im Bereich regulierter Finanzdienstleistungen leisten kann und was nicht.

## Häufig gestellte Fragen

**Worin besteht der Unterschied zwischen einer Blockchain und einer verteilten Datenbank?**

Eine herkömmliche verteilte Datenbank repliziert Daten über verschiedene Knoten hinweg, um Verfügbarkeit und Leistung zu gewährleisten, doch das Vertrauen ist zentralisiert – ein Administrator kann Datensätze ändern. Eine Blockchain macht Manipulationen durch Hash-Verkettung und Konsensverfahren rechnerisch aufwendig: Die Änderung eines beliebigen historischen Datensatzes erfordert die Wiederholung aller nachfolgenden Proof-of-Work- oder Proof-of-Stake-Prozesse sowie die Überzeugung des Netzwerks, die geänderte Abzweigung zu akzeptieren. Das charakteristische Merkmal ist die Manipulationssicherheit, die durch Kryptografie und Anreizstrukturen und nicht durch Zugriffskontrollen gewährleistet wird.

**Warum verwendet Ethereum Keccak-256 anstelle von SHA-256?**

Ethereum hat sich für Keccak-256 (den SHA-3-Finalisten vor den Anpassungen im Rahmen der NIST-Standardisierung) entschieden, unter anderem weil seine Entwickler Unabhängigkeit von der SHA-2-Familie anstrebten, auf die Bitcoin bereits angewiesen war. Keccak weist zudem andere algebraische Eigenschaften auf, die es für bestimmte EVM-Operationen attraktiv machten. Für Entwickler bedeutet dies in der Praxis, dass bei der Ableitung von Ethereum-Adressen und beim Hashing von Speicherplätzen Keccak-256 verwendet wird und nicht SHA-256d wie bei Bitcoin.

**Was verhindert „Gas“ im EVM?**

Gas verhindert zwei Arten von Angriffen. Erstens verhindert es Denial-of-Service-Angriffe durch rechenintensive Operationen: Jeder Opcode kostet Gas, sodass ein Angreifer das Netzwerk nicht dazu zwingen kann, unendliche Schleifen ohne Kosten auszuführen. Zweitens begrenzt das Block-Gas-Limit die Gesamtberechnungsleistung pro Block und stellt so sicher, dass die Blockvalidierungszeit für Full Nodes begrenzt und vorhersehbar bleibt. Ohne Gas könnte ein einzelner Vertragsaufruf das Netzwerk durch die Ausführung unbegrenzter Rechenoperationen zum Stillstand bringen.

**Inwiefern verändert Proof-of-Stake das Sicherheitsmodell im Vergleich zu Proof-of-Work?**

Beim Proof-of-Work wird die Sicherheit durch den Energieaufwand gewährleistet: Ein Angriff auf die Blockchain setzt voraus, dass mehr als 50 % der Hash-Rate des Netzwerks kontrolliert werden, was bedeutet, dass mehr als 50 % der physischen Hardware und der Stromversorgung des Netzwerks kontrolliert werden müssen. Beim Proof-of-Stake (der von Ethereum seit dem Merge im Jahr 2022 verwendet wird) wird die Sicherheit durch den wirtschaftlichen Einsatz gewährleistet: Validatoren sperren ETH als Sicherheit, die einbehalten wird, wenn sie widersprüchliche Blöcke signieren. Ein 51-Prozent-Angriff erfordert den Erwerb und das Risiko von mehr als 50 % aller gestakten ETH – es handelt sich also eher um Kapitalkosten als um Hardware- und Energiekosten. Das Sicherheitsmodell ist zwar anders, aber unter der Annahme, dass rationale Validatoren Gebühreneinnahmen dem Kapitalverlust vorziehen, in wirtschaftlicher Hinsicht mathematisch vergleichbar.

## Literaturverzeichnis

- Nakamoto, S., (2008). [Bitcoin: Ein Peer-to-Peer-System für elektronisches Geld ⧉](https://bitcoin.org/bitcoin.pdf "Bitcoin Whitepaper").
- Buterin, V., (2014). [Ethereum: Eine Plattform der nächsten Generation für Smart Contracts und dezentrale Anwendungen ⧉](https://ethereum.org/whitepaper "Ethereum Whitepaper").
- Wood, G., (2014). [Ethereum: Ein sicheres, dezentrales, verallgemeinertes Transaktionsbuch ⧉](https://ethereum.github.io/yellowpaper/paper.pdf "Ethereum Yellow Paper").
- NIST (2015). [SHA-3-Standard: Permutationsbasierte Hash- und erweiterbare Ausgabefunktionen ⧉](https://www.nist.gov/publications/sha-3-standard-permutation-based-hash-and-extendable-output-functions "NIST FIPS 202").
