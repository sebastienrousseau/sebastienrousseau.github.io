---
title: "pain001 による ISO 20022 準拠決済ファイル作成の自動化"
subtitle: "CSV または SQLite から準拠した pain.001 メッセージを生成する Python ライブラリ"
description: "pain001 は ISO 20022 pain.001 決済ファイル作成を自動化する Python ライブラリで、MT/MX から構造化メッセージへの世界的な移行のために構築されています。"
date: "September 29, 2023"
language: "ja-JP"
locale: "ja_JP"
banner: "https://cloudcdn.pro/stocks/images/markus-winkler-IrRbSND5EUc-unsplash.webp"
banner_alt: "ターミナル上の構造化されたデータの行"
keywords: "ISO 20022, pain.001, ISO 20022 移行, SWIFT, SEPA, 決済自動化, Python, オープンソース, 国際送金"
last_reviewed: "2026-05-11"
---


> **エグゼクティブ・サマリー／主なポイント**
>
> - **ISO 20022 pain.001**（CustomerCreditTransferInitiation）は、SEPA（EPC SCTルールブック）およびCBPR+（SWIFTの国境を越えるメッセージング規格。2025年11月よりコルレス銀行に対して義務化されます）に基づく振込の開始に使用される、構造化されたXMLメッセージ形式です。
> - **[pain001 ⧉ は][00]**、CSV または SQLite から支払いデータを読み取り、行を pain.001.001.09 メッセージ階層（GrpHdr → PmtInf → CdtTrfTxInf）にマッピングし、 テンプレート生成機能を通じて準拠したXMLファイルを生成します。データから検証済みのXML生成まで、Pythonのコードはわずか3行です。
> - 生成された各ファイルに対しては、出力が書き込まれる前に**XSD検証が**実行されます。ライブラリは、検証に失敗した要素、カーディナリティ、または型の不一致を特定する詳細な例外をスローするため、エラーは銀行への送信時ではなく、生成時に検出されます。
> - **CtrlSum および NbOfTxs は**、トランザクションセットから算出され、手動で入力されることはありません。これにより、SEPA および CBPR+ の処理ゲートウェイにおいて、支払いファイルが拒否される最も一般的な原因が解消されます。
> - `message_type`パラメータを通じて、**SEPAクレジット転送**（EUR、SEPA圏内）**およびCBPR+**（国境を越えた多通貨取引）の両方のメッセージ形式がサポートされており、フィールドレベルの検証の違いについては内部で処理されます。

[**pain001 ⧉**][00] は、ISO 20022 支払開始ファイルを生成するためのオープンソースの Python ライブラリです。 構造化された入力（CSVまたはSQLite）から支払データを読み込み、データの妥当性を検証し、規格に準拠した pain.001.001.09 XMLドキュメントを生成し、さらにISO 20022 XSDスキーマに基づいて出力の妥当性を検証します。これらすべてを、たった1回の関数呼び出しで実行できます。

この記事では、ISO 20022のpain.001メッセージ構造、pain001が入力データをメッセージ要素にどのようにマッピングするか、検証パイプライン、およびSEPAとCBPR+の各設定オプションについて解説します。

## ISO 20022 pain.001 メッセージ構造

ISO 20022のpain.001.001.09（CustomerCreditTransferInitiation）メッセージには、3つのレベルがあります：

**GrpHdr**（グループヘッダー）：ファイルごとに1つ：

| 要素 | 説明 | 例 |
|---|---|---|
| `MsgId` | 一意のメッセージ識別子 | `ACME20240115-001` |
| `CreDtTm` | 作成日時 | `2024-01-15T09:00:00` |
| `NbOfTxs` | 取引件数の合計 | `3` |
| `CtrlSum` | 指示された金額の合計 | `15000.00` |
| `InitgPty/Nm` | 申立人の氏名 | `Acme Corp` |

**PmtInf**（支払情報）：1ファイルにつき1つ以上含まれ、債務者口座および支払日ごとに取引をグループ化します：

| 要素 | 説明 |
|---|---|
| `PmtInfId` | 支払情報識別子 |
| `PmtMtd` | お支払い方法：銀行振込の場合は、常に`TRF`をご指定ください |
| `ReqdExctnDt/Dt` | 希望の執行日 |
| `Dbtr/Nm` | 債務者（送金者）の氏名 |
| `DbtrAcct/Id/IBAN` | 債務者のIBAN |
| `DbtrAgt/FinInstnId/BICFI` | 債務者銀行のBIC |

**CdtTrfTxInf**（クレジット振替取引情報）：PmtInfブロックごとに1つ以上：

| 要素 | 説明 |
|---|---|
| `PmtId/EndToEndId` | エンドツーエンドのリファレンス（チェーンを通じて保持される） |
| `Amt/InstdAmt` | 通貨属性付きの指示金額 |
| `CdtrAgt/FinInstnId/BICFI` | 債権者銀行のBIC |
| `Cdtr/Nm` | 債権者（管財人）の氏名 |
| `CdtrAcct/Id/IBAN` | 債権者のIBAN |
| `RmtInf/Ustrd` | 構造化されていない送金情報（請求書参照番号など） |

## CSVからXMLを生成する

「minimal pain001」の呼び出し例：

```python
from pain001 import create_xml_v9

create_xml_v9(
    data_file="payments.csv",
    data_file_type="csv",
    xml_file_path="output/pain001.xml"
)
```

CSVファイルでは、列名がメッセージのフィールドに対応付けられています。簡単な例を挙げますと：

```csv
id,date,nb_of_txs,ctrl_sum,initiating_party_name,debtor_name,debtor_account_IBAN,debtor_agent_BIC,creditor_name,creditor_account_IBAN,creditor_agent_BIC,instd_amt,instd_amt_ccy,end_to_end_id,remittance_info
1,2024-01-15,1,1000.00,Acme Corp,Acme Corp,GB29NWBK60161331926819,NWBKGB2L,Supplier Ltd,DE89370400440532013000,COBADEFFXXX,1000.00,EUR,ACME20240115001,INV-2024-0042
```

このライブラリは、1行のみのファイルの場合、CSVの行から`ctrl_sum`および`nb_of_txs`を読み取ります。複数行のファイル（1つのバッチに複数のトランザクションが含まれる場合）については、pain001は入力値をそのまま採用するのではなく、トランザクションセットからこれらの値を算出するため、不一致を防ぐことができます。

SQLiteインターフェースでは、同じ列名の規則が採用されています。`data_file_type="sqlite"`および`data_file`のパスをSQLiteデータベースファイルとして指定してください。pain001は、デフォルトで`payment`テーブルを読み込みます。

## 生成されたXMLの構造

上記のCSV行に対応する、正しくレンダリングされたpain.001.001.09ドキュメントは以下の通りです：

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

## XSD 検証パイプライン

レンダリング後、pain001は、ISO 20022 pain.001.001.09 XSDスキーマに基づいて出力の妥当性を検証します。検証項目は以下の通りです：

- **必須要素の存在**：GrpHdr/MsgId、GrpHdr/CreDtTm、GrpHdr/NbOfTxs、GrpHdr/CtrlSum はすべて必須です。いずれかが欠けていると、検証エラーが発生します。
- **入力制限**：IBAN形式、BIC形式（8文字または11文字）、金額の桁数（最大18桁、小数点以下5桁）。
- **カーディナリティ**：`PmtInf` ごとに少なくとも 1 つの `CdtTrfTxInf` が存在すること。また、ドキュメントごとに少なくとも 1 つの `PmtInf` が存在すること。
- **列挙値**：振込の場合は、`PmtMtd`は`TRF`でなければなりません。また、`Ccy`は有効なISO 4217通貨コードでなければなりません。

検証に失敗した場合、pain001は、失敗したXPath式、要素名、および制約を特定するlxmlのエラーメッセージを含む`ValidationError`を生成します。これにより、通常は詳細な説明が得られない銀行への提出時ではなく、生成時に設定ミスが明らかになります。

## SEPA と CBPR+ の構成

SEPAクレジット転送（EPC SCTルールブックに基づくISO 20022 pain.001.001.09）とCBPR+（SWIFTの「Cross-Border Payments and Reporting Plus」規格）は、同じメッセージスキーマを使用していますが、必須フィールドセットと値の制約が異なります：

| アスペクト | SEPA SCT | CBPR+ |
|---|---|---|
| 通貨 | ユーロのみ | 複数通貨 |
| IBANの記載が必須です | はい | はい（債権者） |
| BICの記載が必須です | いいえ（SEPA圏のルーティング） | はい |
| 電荷担体（`ChrgBr`） | `SLEV` | `DEBT`、`CRED`、または`SHAR` |
| 適用範囲 | SEPA圏（36カ国） | グローバルなコルレス銀行業務 |

`payment_initiation_message_type`パラメータを使用して、メッセージの種類を設定してください：

```python
create_xml_v9(
    data_file="payments.csv",
    data_file_type="csv",
    xml_file_path="output/pain001.xml",
    payment_initiation_message_type="pain.001.001.09"  # default; also accepts "pain.001.001.03" for legacy SEPA
)
```

SWIFTのコルレス銀行業務において、CBPR+への準拠は、受信メッセージについては2023年11月から、送信メッセージについては2025年11月から義務化されました。CBPR+に準拠したpain.001ファイルを生成するには、BICフィールドに入力があり、かつ`ChrgBr`要素が含まれている必要があります。

## よくあるご質問

**pain.001 と pain.008 の違いは何でしょうか？** pain.001 (CustomerCreditTransferInitiation) は、振込を開始します。つまり、送金者の銀行が送金者の口座から引き落としを行い、受取人の口座に入金します。 pain.008 (CustomerDirectDebitInitiation) は、口座引落しを開始します。つまり、債権者の銀行が債務者から資金を回収します。 pain001 このライブラリは、pain.001 ファイルのみを生成します。

**pain001はどのバージョンのISO 20022を対象としていますか？** 主な対象はpain.001.001.09であり、これはCBPR+で必要とされるバージョンであり、EPCによって新しいSEPA導入において義務付けられているものです。 また、このライブラリは、旧式の銀行インターフェースを引き続き使用している組織向けに、`payment_initiation_message_type`パラメータを通じてpain.001.001.03（従来のSEPAバージョン）にも対応しています。

**pain001では、1つのファイル内で複数の債務者口座を扱うことは可能ですか？**はい。異なる債務者IBANを持つ複数の`PmtInf`ブロックは、異なる債務者口座値を持つCSV行をグループ化することで生成できます。pain001は、一意の（債務者IBAN、実行日）の組み合わせごとに1つの`PmtInf`ブロックを作成し、一致するすべての取引を`CdtTrfTxInf`の子要素としてネストします。

**XSDの検証に失敗した場合はどうなりますか？** pain001は、lxmlの検証メッセージを含む`pain001.exceptions.ValidationError`を生成します。 検証に失敗した場合、XMLファイルはディスクに書き込まれないため、有効なファイルのみが出力パスに保存されます。一般的な失敗の原因としては、IBANの形式が間違っている、BICが8文字または11文字でない、通貨コードがISO 4217に準拠していない、または必須のCSV列が存在しない場合に必須要素が欠落している、などが挙げられます。

## 参考文献

1. 欧州決済評議会（EPC）。*「SEPA振替スキーム：顧客から銀行への実施ガイドライン（v1.1）」*。EPC、2023年。https://www.europeanpaymentscouncil.eu/sites/default/files/kb/file/2025-10/EPC132-08%20SCT%20C2PSP%20IG%202025%20V1.0.pdf
2. SWIFT. *CBPR+ 利用ガイドライン：顧客による送金指示（pain.001）*。SWIFT 規格、2023年。https://www.swift.com/standards/iso-20022/cbpr-plus-usage-guidelines
3. ISO。*ISO 20022（金融サービス）金融業界共通メッセージ規格*。ISO.org、2023年。https://www.iso20022.org/
4. Rousseau, S. *pain001：ISO 20022 支払ファイル生成ツール*。GitHub、2023年。https://github.com/sebastienrousseau/pain001

[00]: https://pain001.com/ "pain001: Automate ISO 20022-Compliant Payment File Creation"
[01]: https://www.iso20022.org/ "ISO 20022: Universal financial industry message scheme"
