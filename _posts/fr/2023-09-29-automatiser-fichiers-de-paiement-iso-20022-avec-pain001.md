---
title: "Automatiser la création de fichiers de paiement conformes ISO 20022 avec Pain001"
seo_title: "Pain001 : automatiser les fichiers de paiement ISO 20022"
subtitle: "Pain001 : la bibliothèque Python open source qui simplifie la conformité ISO 20022"
description: "Automatisez la création de fichiers de paiement pain.001 conformes ISO 20022 à partir de CSV ou SQLite avec Pain001, la bibliothèque Python open source."
date: "September 29, 2023"
language: "fr"
locale: "fr_FR"
banner: "https://cloudcdn.pro/stocks/images/andrea-de-santis-T3Qen8vVgRc.webp"
banner_alt: "Un très haut bâtiment percé de nombreuses ouvertures"
keywords: "ISO 20022, pain.001, Pain001, Python, paiements, automatisation, CBPR+, HVPS+, SEPA, conformité, virements"
---


> **Résumé / Points clés à retenir**
>
> - **La norme ISO 20022 pain.001** (CustomerCreditTransferInitiation) désigne le format de message XML structuré utilisé pour initier des virements dans le cadre du SEPA (règlement EPC SCT) et du CBPR+ (norme de messagerie transfrontalière de SWIFT, obligatoire pour les banques correspondantes à compter de novembre 2025).
> - **[pain001 ⧉][00]** lit les données de paiement à partir d'un fichier CSV ou d'une base de données SQLite, mappe les lignes à la hiérarchie de messages pain.001.001.09 (GrpHdr → PmtInf → CdtTrfTxInf), puis génère un fichier XML conforme à l'aide d'un générateur basé sur des modèles — trois lignes de code Python suffisent pour passer des données à un fichier XML validé.
> - **La validation XSD** est effectuée sur chaque fichier généré avant l'écriture de la sortie ; la bibliothèque déclenche une exception descriptive identifiant l'élément non conforme, la cardinalité ou l'incompatibilité de type, ce qui permet de détecter les erreurs au moment de la génération plutôt qu'au moment de la soumission à la banque.
> - **Les valeurs CtrlSum et NbOfTxs** sont calculées à partir de l'ensemble des transactions et ne sont pas saisies manuellement, ce qui élimine la cause la plus fréquente de rejet des fichiers de paiement au niveau des passerelles de traitement SEPA et CBPR+.
> - Les variantes de message **Virement SEPA** (en euros, au sein de la zone SEPA) et **CBPR+** (transfrontalier, multidevises) sont toutes deux prises en charge via le paramètre `message_type`, les différences de validation au niveau des champs étant gérées en interne.

[**pain001 ⧉**][00] est une bibliothèque Python open source permettant de générer des fichiers d'initiation de paiement conformes à la norme ISO 20022. Elle lit les données de paiement à partir d'un fichier d'entrée structuré (CSV ou SQLite), valide ces données, génère un document XML « pain.001.001.09 » conforme et vérifie la conformité de la sortie par rapport au schéma XSD de la norme ISO 20022 — le tout en un seul appel de fonction.

Cet article décrit la structure du message ISO 20022 « pain.001 », la manière dont « pain001 » met en correspondance les données d'entrée avec les éléments du message, le processus de validation, ainsi que les options de configuration SEPA et CBPR+.

## Structure du message ISO 20022 pain.001

Le message ISO 20022 pain.001.001.09 (CustomerCreditTransferInitiation) comporte trois niveaux :

**GrpHdr** (en-tête de groupe) — un par fichier :

| Élément | Description | Exemple |
|---|---|---|
| `MsgId` | Identifiant unique du message | `ACME20240115-001` |
| `CreDtTm` | Date et heure de création | `2024-01-15T09:00:00` |
| `NbOfTxs` | Nombre total de transactions | `3` |
| `CtrlSum` | Somme de tous les montants indiqués | `15000.00` |
| `InitgPty/Nm` | Nom de la partie à l'origine de la procédure | `Acme Corp` |

**PmtInf** (Informations de paiement) — un ou plusieurs par fichier, regroupe les opérations par compte débiteur et par date de paiement :

| Élément | Description |
|---|---|
| `PmtInfId` | Identifiant des informations de paiement |
| `PmtMtd` | Mode de paiement — toujours `TRF` pour le virement bancaire |
| `ReqdExctnDt/Dt` | Date d'exécution demandée |
| `Dbtr/Nm` | Nom du débiteur (expéditeur) |
| `DbtrAcct/Id/IBAN` | IBAN du débiteur |
| `DbtrAgt/FinInstnId/BICFI` | Code BIC de la banque du débiteur |

**CdtTrfTxInf** (Informations relatives à la transaction de virement) — un ou plusieurs par bloc PmtInf :

| Élément | Description |
|---|---|
| `PmtId/EndToEndId` | Référence de bout en bout (conservée tout au long de la chaîne) |
| `Amt/InstdAmt` | Montant indiqué avec l'attribut « devise » |
| `CdtrAgt/FinInstnId/BICFI` | Code BIC de la banque créancière |
| `Cdtr/Nm` | Nom du créancier (saisissant) |
| `CdtrAcct/Id/IBAN` | IBAN du créancier |
| `RmtInf/Ustrd` | Informations non structurées relatives aux virements (référence de facture, etc.) |

## Génération de fichiers XML à partir de fichiers CSV

Un exemple d'appel de « pain001 » très simple :

```python
from pain001 import create_xml_v9

create_xml_v9(
    data_file="payments.csv",
    data_file_type="csv",
    xml_file_path="output/pain001.xml"
)
```

Le fichier CSV établit une correspondance entre les noms des colonnes et les champs du message. Voici un exemple simple :

```csv
id,date,nb_of_txs,ctrl_sum,initiating_party_name,debtor_name,debtor_account_IBAN,debtor_agent_BIC,creditor_name,creditor_account_IBAN,creditor_agent_BIC,instd_amt,instd_amt_ccy,end_to_end_id,remittance_info
1,2024-01-15,1,1000.00,Acme Corp,Acme Corp,GB29NWBK60161331926819,NWBKGB2L,Supplier Ltd,DE89370400440532013000,COBADEFFXXX,1000.00,EUR,ACME20240115001,INV-2024-0042
```

La bibliothèque lit les éléments `ctrl_sum` et `nb_of_txs` à partir de la ligne CSV pour les fichiers à une seule ligne. Pour les fichiers comportant plusieurs lignes (plusieurs transactions dans un même lot), pain001 calcule ces valeurs à partir de l'ensemble des transactions plutôt que de se fier aux valeurs d'entrée, ce qui évite les incohérences.

L'interface SQLite utilise la même convention de nommage des colonnes. Indiquez `data_file_type="sqlite"` et le chemin d'accès `data_file` vers un fichier de base de données SQLite ; pain001 lit par défaut la table `payment`.

## Structure XML générée

Un document « pain.001.001.09 » correctement généré pour la ligne CSV ci-dessus :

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

## Pipeline de validation XSD

Une fois le rendu effectué, pain001 valide le résultat par rapport au schéma XSD ISO 20022 pain.001.001.09. Les contrôles de validation portent sur :

- **Présence obligatoire des éléments** suivants : GrpHdr/MsgId, GrpHdr/CreDtTm, GrpHdr/NbOfTxs et GrpHdr/CtrlSum sont tous obligatoires ; l'absence de l'un d'entre eux entraîne une erreur de validation.
- **Contraintes de saisie** : format IBAN, format BIC (8 ou 11 caractères), précision du montant (18 chiffres maximum, 5 décimales).
- **Cardinalité** : au moins un `CdtTrfTxInf` par `PmtInf` ; au moins un `PmtInf` par document.
- **Valeurs d'énumération** : `PmtMtd` doit correspondre à `TRF` pour les virements bancaires ; `Ccy` doit être un code de devise ISO 4217 valide.

En cas d'échec de la validation, pain001 génère une balise `ValidationError` contenant le message d'erreur lxml qui identifie l'expression XPath erronée, le nom de l'élément et la contrainte concernée. Cela permet de détecter les erreurs de configuration dès la phase de génération, plutôt qu'au moment de la soumission à la banque, où les codes de rejet sont généralement moins explicites.

## Configuration SEPA vs CBPR+

Le virement SEPA (ISO 20022 pain.001.001.09 conformément au référentiel EPC SCT) et le CBPR+ (norme « Cross-Border Payments and Reporting Plus » de SWIFT) utilisent le même schéma de message, mais se distinguent par leurs ensembles de champs obligatoires et leurs contraintes de valeurs :

| Aspect | SEPA SCT | CBPR+ |
|---|---|---|
| Devise | En euros uniquement | Multidevises |
| IBAN obligatoire | Oui | Oui (créancier) |
| Code BIC obligatoire | Non (numéro d'acheminement SEPA) | Oui |
| Porteur de charge (`ChrgBr`) | `SLEV` | `DEBT`, `CRED` ou `SHAR` |
| Champ d'application | Zone SEPA (36 pays) | Réseau mondial de banques correspondantes |

Configurez le type de message à l'aide du paramètre `payment_initiation_message_type` :

```python
create_xml_v9(
    data_file="payments.csv",
    data_file_type="csv",
    xml_file_path="output/pain001.xml",
    payment_initiation_message_type="pain.001.001.09"  # default; also accepts "pain.001.001.03" for legacy SEPA
)
```

La conformité à la norme CBPR+ est devenue obligatoire pour les relations de correspondance bancaire SWIFT en novembre 2023 pour les messages entrants et en novembre 2025 pour les messages sortants. La génération de fichiers pain.001 conformes à la norme CBPR+ nécessite que le champ BIC soit renseigné et que l'élément `ChrgBr` soit présent.

## Foire aux questions

**Quelle est la différence entre pain.001 et pain.008 ?** « pain.001 » (CustomerCreditTransferInitiation) lance un virement bancaire : la banque de l'émetteur débite le compte de ce dernier et crédite celui du bénéficiaire. pain.008 (CustomerDirectDebitInitiation) lance un prélèvement automatique : la banque du créancier prélève les fonds auprès du débiteur. pain001 : la bibliothèque génère uniquement des fichiers pain.001.

**À quelle version de la norme ISO 20022 la spécification pain001 se réfère-t-elle ?** La version principale visée est pain.001.001.09, qui est requise pour le CBPR+ et imposée par l'EPC pour les nouvelles implémentations du SEPA. La bibliothèque prend également en charge la version pain.001.001.03 (l'ancienne version SEPA) via le paramètre `payment_initiation_message_type` pour les organisations qui utilisent encore des interfaces bancaires plus anciennes.

**Le logiciel pain001 peut-il gérer plusieurs comptes débiteurs dans un même fichier ?** Oui. Il est possible de générer plusieurs blocs `PmtInf` contenant des IBAN de débiteurs différents en regroupant les lignes du fichier CSV correspondant à des comptes débiteurs distincts. pain001 crée un bloc `PmtInf` pour chaque combinaison unique (IBAN du débiteur, date d'exécution), toutes les transactions correspondantes étant imbriquées en tant qu'éléments enfants `CdtTrfTxInf`.

**Que se passe-t-il en cas d'échec de la validation XSD ?** pain001 affiche une balise `pain001.exceptions.ValidationError` contenant le message de validation généré par lxml. Le fichier XML n'est pas enregistré sur le disque lorsque la validation échoue ; ainsi, seuls les fichiers valides sont placés dans le chemin de sortie. Les causes courantes d'échec sont les suivantes : format IBAN incorrect, code BIC ne comportant pas 8 ou 11 caractères, code de devise non conforme à la norme ISO 4217, ou éléments obligatoires manquants lorsqu'une colonne CSV requise est absente.

## Références

1. Conseil européen des paiements. *Lignes directrices de mise en œuvre du système de virement SEPA client-banque (v1.1)*. EPC, 2023. https://www.europeanpaymentscouncil.eu/sites/default/files/kb/file/2025-10/EPC132-08%20SCT%20C2PSP%20IG%202025%20V1.0.pdf
2. SWIFT. *Directives d'utilisation du CBPR+ — Lancement d'un virement par le client (pain.001)*. Normes SWIFT, 2023. https://www.swift.com/standards/iso-20022/cbpr-plus-usage-guidelines
3. ISO. *ISO 20022 — Services financiers — Schéma universel de messages pour le secteur financier*. ISO.org, 2023. https://www.iso20022.org/
4. Rousseau, S. *pain001 — Générateur de fichiers de paiement ISO 20022*. GitHub, 2023. https://github.com/sebastienrousseau/pain001

[00]: https://pain001.com/ "pain001: Automate ISO 20022-Compliant Payment File Creation"
[01]: https://www.iso20022.org/ "ISO 20022: Universal financial industry message scheme"
