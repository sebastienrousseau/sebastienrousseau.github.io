---
title: "台帳の防衛:法人金融のポスト量子移行"
subtitle: "コーポレートトレジャリーの量子安全アーキテクチャ"
description: "コーポレート金融サービスのためのポスト量子移行ガイド。台帳、メッセージング、認証システム。"
date: "May 14, 2026"
language: "ja-JP"
locale: "ja_JP"
banner: "https://cloudcdn.pro/stocks/images/markus-winkler-IrRbSND5EUc-unsplash.webp"
banner_alt: "量子安全な暗号化されたデータ"
keywords: "ポスト量子移行, コーポレート金融, トレジャリー, 台帳, 量子安全, PQC, 暗号アグリティ"
last_reviewed: "2026-05-14"
---


量子リスクは、研究上の関心事から、実際の規制上の要請へと移行しました。2026年1月にG7のロードマップが公表され、EU、英国、オーストラリアのタイムラインが明確になり、BISのProject Leapが稼働中の決済システムで実現可能性を証明したことで、取締役会にとっての問いは、もはや移行すべきかどうかではありません。今日のデータが持つ暗号上の保存期限が切れる前に、移行を完了できるかどうかです。

---

> **要点**
>
> - **2026年は規制姿勢が厳格化した年です。**G7サイバー・エキスパート・グループの1月のロードマップ、EUのNIS協力グループによる協調タイムライン、英国NCSCの3段階計画により、議論は認識の段階から実行の段階へと移りました。オーストラリア信号局（ASD）はさらに踏み込み、従来型の非対称暗号の使用期限を2030年と厳格に定めています。
> - **リスクは非対称暗号に集中しています。**差し迫った問題はRSA、ECC、Diffie–Hellmanです。これらは、SWIFTのハンドシェイク、TLS、PKI、コード署名、清算ネットワークの認証を支える非対称アルゴリズムです。対称暗号（AES-256）は、鍵長を維持すれば安定しています。取締役会が注力すべきは、非対称暗号の領域です。
> - **「今収集し、後で解読する」は将来のシナリオではありません。**敵対者は現在、暗号化された金融ログ、決済記録、M&A資料、クロスボーダー送金データを傍受・保存しており、暗号解読能力を持つ量子コンピュータ（CRQC）が実現した時点で解読することを明確に意図しています。10〜20年の機密保持が求められるデータについては、そのリスクはすでに現実のものとなっています。
> - **業界には実証済みの参照点ができました。**2025年12月に公表された[BIS Project Leap Phase 2 ⧉](https://www.bis.org/publ/othp107.htm "Project Leap phase 2: quantum-proofing payment systems")は、TARGET2上の実際の流動性移転において、従来のデジタル署名をポスト量子暗号に置き換えることに成功しました。同時に、あらゆる移行プログラムが直面する具体的なエンジニアリング上のコスト（検証レイテンシー、パケットサイズ）も明らかにしました。
> - **NISTのスイートが世界的な基準です。**[FIPS 203 (ML-KEM) ⧉](https://csrc.nist.gov/pubs/fips/203/final "FIPS 203, Module-Lattice-Based Key-Encapsulation Mechanism Standard")とFIPS 204 (ML-DSA)は、パラメータセットやハイブリッド要件について各国の立場が異なる場合でも、すべての主要な法域で参照されています。取締役会は、ML-KEM-768/ML-DSA-65を最低基準とし、長期保存データについてはML-KEM-1024/ML-DSA-87を保守的なベースラインとして扱うべきです。
> - **信頼できる道はハイブリッドだけです。**一括での完全切り替えは、どの主要当局も推奨していません。従来型アルゴリズムと耐量子アルゴリズムを並行して運用することが、NCSC、ANSSI、BSIが支持し、Project Leapで実証された導入パターンです。どちらか一方だけの方式よりも負荷は大きくなりますが、今日の互換性と将来の脅威の両方に対処できる唯一の方法です。

---

## 規制姿勢が厳格化した年

過去10年の大半において、ポスト量子暗号は長期ロードマップの居心地のよい片隅に置かれていました。量子コンピュータは目覚ましいものの、まだ遠い存在でした。RSAや楕円曲線を支える暗号数学は安定した基盤とみなされ、移行の議論は主に専門のワーキンググループ内にとどまっていました。こうした姿勢は、もはや維持できません。

2026年1月、米国財務省とイングランド銀行が共同議長を務める[G7サイバー・エキスパート・グループは、これまでで最も重要な声明を公表しました ⧉](https://www.gov.uk/government/publications/advancing-a-coordinated-roadmap-for-the-transition-to-post-quantum-cryptography-in-the-financial-sector/g7-cyber-expert-group-statement-on-advancing-a-coordinated-roadmap-for-the-transition-to-post-quantum-cryptography-in-the-financial-sector-january-20 "G7 CEG Statement on Advancing a Coordinated Roadmap for the Transition to Post-Quantum Cryptography in the Financial Sector")。この文書は規制ではありませんが、通常のガイダンスよりも重みがあります。暗号移行がいまやシステミックなリスク管理の課題であるという、G7各国の財務省、中央銀行、監督当局の共通認識を表しているからです。ロードマップは計画期間を2030年代半ばに合わせ、重要な金融システムにはより早期の移行を促しています。中央銀行特有の慎重な言い回しにおいて、こうした表現は提案ではなく期待を示すものです。

その2か月前、BISイノベーション・ハブとユーロシステムは[Project Leap Phase 2 ⧉](https://www.bis.org/publ/othp107.htm "Project Leap phase 2: quantum-proofing payment systems")の結果を公表しました。これは、イタリア銀行、フランス銀行、ドイツ連邦銀行、Nexi-Colt、Swiftの間の実際の流動性移転において、従来のデジタル署名をポスト量子暗号に置き換えた技術実験です。主要な結論は成功でした。耐量子署名付きの移転が、稼働中の決済システムをエンドツーエンドで通過したのです。その結論の裏にある詳細はさらに示唆に富んでおり、本稿の後半で検討します。

協調したG7の政策枠組みと、実際の決済システムにおける実証という2つの出来事が重なったことで、技術コミュニティが10年間待ち望んでいたもの、すなわち「これは現実なのか」という問いへの決定的な答えが得られました。2026年5月時点での答えは「イエス」です。残る問題はペースです。

## 取締役会が懸念すべき3つの脅威ベクトル

移行の仕組みを論じる前に、具体的に何がリスクにさらされているのかを正確に把握しておく価値があります。法人向け銀行業務における量子リスクは、暗号資産全体に一様に分布しているわけではありません。取締役会の注意は、リスクが最も深刻な3つのベクトルに向けるのが最善です。

### 1. 「今収集し、後で解読する」（HNDL）

最も差し迫った懸念は将来のものではなく、現在のものです。国家レベルの敵対者や高度な犯罪組織は、電信送金、SWIFTメッセージフロー、M&A関連の通信、クロスボーダー決済ログ、スワップ契約、KYCファイルといった暗号化された金融トラフィックを、現時点では読めないまま組織的に傍受・保存しています。その目的は明快です。今保存し、CRQCが実現した時点で後から解読することです。[国際決済銀行（BIS）が明言しているとおり ⧉](https://www.bis.org/about/bisih/topics/cyber_security/leap.htm "Project Leap: quantum-proofing the financial system")、この収集はすでに行われています。

取締役会にとって、その意味するところは不都合ですが具体的です。現在、従来型の非対称暗号で送信されている機密データのうち、機密保持の要件がCRQCの登場以降にまで及ぶものは、すでに漏えいしたものとみなさなければなりません。HNDLが発生しても、侵害通知はありません。SIEMにアラートも上がりません。暗号は今のところ破られていませんが、データはすでに境界の外に出ているのです。

### 2. 長期的な機密性のリスク

法人向け銀行業務のデータは、組織内での保存期間が非常に長いという特徴があります。戦略的なM&A文書は、10年にわたり市場に影響を与えうる機密性を保つことがあります。営業秘密に関する通信や知的財産の評価は、15〜20年にわたり機密であり続ける場合があります。クロスボーダー決済ログ、中央清算機関（CCP）に対するエクスポージャー、取引相手の信用評価は、直接の取引期間をはるかに超えて商業上の機密性を保ちます。

Michele Moscaが最初に提唱し、現在ではあらゆる本格的な移行フレームワークに組み込まれている[Mosca方程式 ⧉](https://www.cryptomathic.com/a-bankers-guide-to-quantum-safe-cryptography-part-3-roadmap-to-pqc-migration-for-financial-institutions-cryptomathic "A Banker's Guide to Quantum Safe Cryptography：Part 3")は、この問題を定式化しています。**S**をデータの保存期間、**M**をそのデータを保護するシステムの移行に要する時間、**Q**をCRQCが利用可能になるまでの時間とすると、次のようになります。

```
If S + M > Q, the data is already exposed.
```

機密保持期間が20年のデータで、移行プログラムの完了に現実的に5〜7年を要する場合、取締役会が暗黙のうちに賭けているQの値は少なくとも25年先ということになります。[Forresterの2026年APAC予測 ⧉](https://www.forrester.com/press-newsroom/forrester-apac-2026-predictions/ "Forrester's 2026 APAC Predictions")、Global Risk Instituteの年次調査、そしてQLDPC符号を用いれば約10万物理量子ビットでCRQCが実現しうるとする2026年2月のアーキテクチャ論文など、増えつつある専門家の評価は、この賭けが安全ではないことを示唆しています。

### 3. 中核となるハンドシェイクの脆弱性

3つ目のベクトルは、アーキテクチャ上最も重要です。対称暗号（AES-256）は比較的安定しています。Groverのアルゴリズムは実効的なセキュリティレベルを半減させますが、鍵長を2倍にすれば余裕を取り戻せます。壊滅的な影響を受けるのは非対称アルゴリズムであり、まさにこれらが企業金融におけるあらゆる認証済みハンドシェイクを支えています。SWIFTの公開鍵基盤におけるRSA、TLSのクライアント/サーバー認証におけるECDSA、セッション鍵の確立におけるECDH、そして顧客向けモバイル認証、API署名、コード署名パイプライン全体で使われるECCの各種方式です。

Shorのアルゴリズムを実行する実用的なCRQCは、これらのシステムを徐々に弱体化させるのではありません。破壊するのです。CRQCが稼働すれば、RSAで保護されたあらゆるハンドシェイク、あらゆるECDSA署名、あらゆる楕円曲線鍵交換が、数か月の作業ではなく数時間で復元可能になります。「安全」から「侵害」への移行は二者択一であり、影響を受けるアルゴリズムを使用するすべてのシステムに同時に波及します。これこそが、規制上の緊急性の根拠です。

## 規制の強化：法域別の概観

2026年5月時点の世界の規制状況は、もはや提案の寄せ集めではありません。厳格さには差があるものの、同じ目的地へと収束する、協調したタイムラインの集合です。主要な金融センターにまたがって事業を展開する多国籍銀行は、現在、最も緩やかな法域ではなく、適用される最も厳格な法域の規制に従うことになります。

### 米国

米国は、連邦システムに関わるあらゆる機関に対して、最も規範的な立場をとっています。NSAの[Commercial National Security Algorithm Suite 2.0 ⧉](https://informedclearly.com/en/technology/46563/quantum-encryption-race-post-quantum-security-standards-2026 "Quantum-Encryption Race 2026")は、国家安全保障システムにML-KEM-1024とML-DSA-87を義務付けており、新規システムには2027年1月からのPQC導入、2035年までのインフラ移行完了を求めています。OMB覚書M-23-02は、連邦機関を同じ道筋に拘束しています。商業銀行にとって、差し迫ったリスクは、連邦政府の調達網、NSS関連の契約、そしてNSAのガイダンスが市場全体に与える間接的な圧力を通じてもたらされます。

### 欧州連合

EUは3つの層で動いています。NIS協力グループが2025年6月に策定した[欧州委員会の協調実施ロードマップ ⧉](https://web.archive.org/web/20261020010642/https://pqshield.com/pqc-transition-roadmaps-and-guidance/ "PQC Roadmaps and Transition Guidance")は、2026年（各国戦略）、2030年（高リスクシステムの移行）、2035年（完全移行）という段階的なマイルストーンを設定しています。サイバーレジリエンス法は、2027年末からデジタル製品に最先端のセキュリティ強化を義務付けます。NIS2はICTリスク管理を強化していますが、いずれの指令にも明示的なPQC要件は含まれていません。しかし、各国の規制当局は欧州委員会に先んじて動いています。ドイツのBSIはハイブリッド鍵交換を義務付け、ML-KEM、FrodoKEM、Classic McElieceからなる保守的な候補群を承認しています。フランスのANSSIは、鍵カプセル化と署名の両方にハイブリッドを求めています。オランダのNLNCSAとノルウェー当局は、長期保存データの保守的なベースラインとしてML-KEM-1024で足並みをそろえています。

### 英国

英国NCSCは2025年3月に決定版のガイダンスを公表し、2025年の年次報告でこれを再確認しました。3段階のタイムラインは明確です。

- **2028年まで**：アップグレードが必要な暗号サービスを特定し、移行計画を策定し、完全な暗号インベントリを作成します。
- **2028年〜2031年**：特に重要システムと外部に公開されたインターネットプロトコルについて、優先度の高いアップグレードを実施します。
- **2031年〜2035年**：すべてのシステム、サービス、製品の移行を完了します。

英国の金融機関については、[CMORG（Cross-Market Operational Resilience Group）のPQCガイダンス ⧉](https://www.cmorg.org.uk/sites/default/files/2025-06/CMORG%20-%20Guidance%20for%20Post-Quantum%20Cryptography%20-%20April%202025%20-%20TLP%20CLEAR%20(1).pdf "CMORG Guidance for Post-Quantum Cryptography")がNCSCの枠組みと並んで位置づけられています。同ガイダンスは銀行を重要な国家インフラとして扱い、ベンダーの準備状況とサプライチェーンの整合を重視しています。

### アジア太平洋

APACの姿勢はより分散していますが、急速に進んでいます。オーストラリアのASDは世界で最も厳しい立場をとっています。従来型の公開鍵暗号は2030年末以降使用してはならず、ハイブリッドの推奨はなく、ML-KEM-1024が必須です（ML-KEM-768は2030年までに限り許容）。組織は2026年末までに精緻化された移行計画を策定すべきとされています。シンガポール金融管理局は、量子安全への対応準備に関する正式なガイダンスを発行しています。日本と韓国は多額の投資を行っていますが、両国とも独自のアルゴリズム選定を進めています（韓国はKEMとしてNTRU+とSMAUG-Tを、署名としてALMerとHAETAEを選定しています）。インドの国家量子ミッションは、600億3,650万ルピー（6,003.65クロール）の政府支出に支えられ、銀行・金融システムを戦略的優先分野として明示しています。[Forresterの2026年APAC予測 ⧉](https://www.forrester.com/press-newsroom/forrester-apac-2026-predictions/ "Forrester's 2026 APAC predictions")は、今年ポスト量子技術に投資すると見込まれる地域企業の割合を90%超としています。

### 総合的な立ち位置

取締役会にとって、これら法域ごとの立場を実務的に総合すると、結論は明快です。多国籍銀行は、単一の規制当局のタイムラインに合わせて管理することはできず、適用される最も厳格なタイムラインに合わせて管理しなければなりません。大半の主要金融機関にとって、これは高リスクシステムについては2030年末、残りの広範なシステムについては2035年末を計画期間とすることを意味します。ASDの規制対象となる事業体は2030年までに純粋なPQCを、CNSAの規制対象となる事業体は同じ期間内に具体的にML-KEM-1024とML-DSA-87を目標とします。

## BIS Project Leap：業界が実際に証明したこと

Project Leapが取締役会の注目に値するのは、マーケティング上の節目だからではなく、稼働中の金融決済システムにおけるポスト量子暗号のエンドツーエンドの実証として、現時点で最も信頼性が高いからです。主要な結論は明快で、「機能する」というものです。運用上の示唆は、その裏にある詳細にあります。

2023年に完了したPhase 1では、フランス銀行とドイツ連邦銀行のITシステム間に耐量子VPNを構築し、ハイブリッド暗号方式のもとでパリとフランクフルトの間で決済メッセージを送信しました。2025年後半に完了し、[12月に報告された ⧉](https://www.bis.org/publ/othp107.htm "Project Leap phase 2: quantum-proofing payment systems")Phase 2は、さらに大きく前進しました。コンソーシアムは、ユーロシステムの即時グロス決済（RTGS）システムであるTARGET2上の流動性移転の実行において、従来のRSAベースのデジタル署名をポスト量子署名に置き換えました。参加機関であるBISイノベーション・ハブ・ユーロシステム・センター、イタリア銀行、フランス銀行、ドイツ連邦銀行、Nexi-Colt（TARGET2への接続を提供）、Swiftは、まさにいずれインフラを移行しなければならない機関です。

報告書は、あらゆる移行プログラムが理解しておくべき3つの知見を指摘しています。

- **検証レイテンシーが大幅に高くなります。**ポスト量子署名の検証には、同じハードウェア上でのRSAベースの検証よりも著しく長い時間がかかりました。1秒未満でのメッセージ処理を前提に設計されたRTGSシステムにとって、これは些細な所見ではなく、キャパシティ計画への入力情報です。
- **パケットサイズに対応するにはシステムの再開発が必要です。**PQC署名はECDSAの同等品よりも1桁大きくなります（詳細は後述）。内部キュー、監視ツール、データベーススキーマが従来のメッセージサイズに合わせて設計された決済システムは、再設計なしには新しいペイロードに対応できません。Project Leapは、TARGET2が大規模な再開発なしにはハイブリッドモデルに「容易に対応」できないことを明確に示しました。
- **ハイブリッドが正解ですが、負荷は大きくなります。**従来型とポスト量子のアルゴリズムを並行運用することで、後方互換性が維持され、多層防御が実現しましたが、暗号処理のオーバーヘッドは2倍になりました。これは移行期間中にPQCを正しく実施するための運用コストであり、巧みなエンジニアリングだけで回避できるものではありません。

PQCのビジネスケースを検討するCFOにとって、Project Leapの知見は、まさにその正確さゆえに有用です。ポスト量子移行のコストは、単一の設備投資項目ではありません。SLA契約に波及する検証レイテンシー、ストレージと帯域幅の予算に影響するメッセージサイズの拡大、そしてコンピューティング能力の計画に影響する、暗号処理が重複する移行期間です。いずれも推測ではありません。稼働中の中央銀行システムで実測されたものです。

## NISTのツールキット：ML-KEMとML-DSAの比較

信頼できる各国の枠組みにおける技術的な中核は、2024年8月に公表されたNISTのポスト量子標準群です。このうち2つの標準が、法人向け銀行業務にとって当面の焦点となります。鍵カプセル化のためのML-KEM（FIPS 203）と、デジタル署名のためのML-DSA（FIPS 204）です。両者は数学的基盤を共有しており、いずれも構造化格子上のModule Learning With Errors（ML-LWE）問題とModule Short Integer Solution問題の困難性に依拠しています。しかし、暗号資産の中で果たす役割は大きく異なり、性能とサイズの特性も著しく異なります。

### ML-KEM（FIPS 203）：鍵カプセル化

[CRYSTALS-Kyber](/2023-11-19-crystals-kyber-the-safeguarding-algorithm-in-a-quantum-age/index.html)から派生したML-KEMは、2者が安全でない通信路を介して共有対称鍵を確立する必要があるプロトコルにおいて、ECDHとRSA-KEMを置き換えるものです。実務的には、RSAとECDHが廃止された後のTLSハンドシェイクの移行先となります。NISTは、セキュリティ強度が高くなるほど性能が低下する3つのパラメータセットを定めています。ML-KEM-512（NISTカテゴリー1）、ML-KEM-768（カテゴリー3）、ML-KEM-1024（カテゴリー5）です。

### ML-DSA（FIPS 204）：デジタル署名

CRYSTALS-Dilithiumから派生したML-DSAは、RSAとECDSAの署名を置き換えるものです。証明書署名、コード署名、文書署名、認証を担います。3つのパラメータセットはML-DSA-44、ML-DSA-65、ML-DSA-87で、おおむねNISTカテゴリー2、3、5に対応します。

### サイズと性能の特性

移行に必要な能力の範囲を見積もるCIOにとって、最も重要な数値は成果物のサイズです。これらは、ネットワークのキャパシティ計画、ストレージの予測、プロトコルレベルのテストへの入力情報となります。

| アルゴリズム | 公開鍵 | 暗号文 / 署名 | 最も近い従来型の同等方式 | 従来型とのサイズ比 |
|---|---|---|---|---|
| ML-KEM-512 | 800バイト | 768バイト（暗号文） | ECDH P-256（公開鍵 約32バイト） | 約25倍 |
| ML-KEM-768 | 1,184バイト | 1,088バイト（暗号文） | ECDH P-384 | 約25倍 |
| ML-KEM-1024 | 1,568バイト | 1,568バイト（暗号文） | ECDH P-521 | 約25倍 |
| ML-DSA-44 | 1,312バイト | 約2,420バイト（署名） | ECDSA P-256（署名 64バイト） | 約38倍 |
| ML-DSA-65 | 1,952バイト | 約3,293バイト（署名） | ECDSA P-384 | 約50倍 |
| ML-DSA-87 | 2,592バイト | 約4,595バイト（署名） | ECDSA P-521 | 約70倍 |

*出典：[NIST FIPS 203 ⧉](https://csrc.nist.gov/pubs/fips/203/final "FIPS 203, Module-Lattice-Based Key-Encapsulation Mechanism Standard")およびFIPS 204の仕様をまとめ、独立したベンチマーク文献の比較データを加えたもの。*

ここから直接、3つの運用上の示唆が導かれます。**第1に**、大半の企業導入において、署名サイズが制約条件となります。ML-DSA-65の署名はECDSA P-256の署名の約50倍の大きさであり、中間CAを含むTLS証明書チェーンもそれに比例して大きくなります。この領域のキャパシティ対応は任意ではなく、全体を支える要です。**第2に**、ML-KEMは計算性能の面でECDHと遜色なく、実装によっては、特に基盤となる格子演算をベクトル化してサポートするハードウェア上では、著しく高速です。**第3に**、ML-DSAの検証は一貫して高速です（ECDSAの検証より速いこともよくあります）が、ML-DSAの署名生成には棄却サンプリングのループが含まれ、制約のあるハードウェアでは複数回の試行が必要になることがあります。高スループットの署名サービスについては、これを前提とせず、ベンチマークで検証すべきです。

### パラメータセットの選択

パラメータ選択に関する各法域の立場は同一ではありませんが、収束の方向は明らかです。ML-KEM-768とML-DSA-65は企業にとっての最低基準であり、英国NCSCが英国の組織のベースラインとして支持し、欧州の大半の枠組みでも許容されています。ML-KEM-1024とML-DSA-87は保守的な上限であり、NSAのCNSA 2.0が米国の国家安全保障システムに義務付け、ASDがオーストラリアの規制対象事業体に2030年までに求めています。国家レベルの決済ログ、10年以上にわたる知的財産、長期商品のカストディ記録など、長期にわたり極めて機密性の高いデータについては、より高いパラメータセットが妥当なデフォルトです。

### 共通の数学的基盤、共通のリスク

取締役会レベルで留意すべき点があります。ML-KEMとML-DSAはいずれも、同じ系統の格子問題からその安全性を得ています。将来、Module-LWEに対する暗号解析上のブレークスルーが起きれば、両標準が同時に影響を受けます。だからこそ、ドイツのBSIやフランスのANSSIをはじめとする複数の国家当局は、長期の署名やコード署名の用途において、格子ベースの技術群をハッシュベース署名（SLH-DSA、FIPS 205）で補完することを推奨しています。この意味で、暗号アジリティとは、RSAをML-KEMに置き換えられることだけではありません。暗号解析の状況が変化したときに、あるPQCアルゴリズムを別のものに置き換えられることでもあるのです。

## 論理的な移行経路：発見 → トリアージ → ハイブリッド導入

複数年にわたるPQCプログラムを承認する取締役会にとって、運用上の問題は、許容できないサービス可用性のリスクを負わずに作業をどう段階分けするかです。G7ロードマップ、NCSCの枠組み、BIS Project Leap、主要な各国ガイダンス文書を通じて浮かび上がってきたパターンは、3つのフェーズに収束しています。

```
┌──────────────────────┐   ┌──────────────────────┐   ┌──────────────────────┐
│  1. DISCOVERY & CBOM │ → │  2. TRIAGE (MOSCA)   │ → │  3. HYBRID DEPLOYMENT│
│  Cryptographic       │   │  Risk-based          │   │  Dual-envelope       │
│  inventory across    │   │  prioritisation by   │   │  classical + PQC,    │
│  all systems         │   │  data shelf life     │   │  crypto-agile        │
└──────────────────────┘   └──────────────────────┘   └──────────────────────┘
```

### フェーズ1：発見と暗号部品表（CBOM）

把握されていない暗号資産について移行を計画することはできず、大半の金融機関は正確な全体像を持っていません。したがって、第1フェーズは暗号部品表（Cryptographic Bill of Materials）の作成です。これは、組織全体の非対称暗号のすべての使用箇所を、アルゴリズム、鍵長、プロトコルの文脈、データの機密性、システムオーナーのタグ付きでまとめた構造化インベントリです。コードベース、Webアプリケーション、コンテナイメージ、データベース設定、証明書ストア、ハードウェアセキュリティモジュール、ベンダーインターフェースを横断する自動スキャンが実務的な手段であり、レガシーシステムや独自プロトコルの手作業による棚卸しは避けられない補完作業です。

フェーズ1の成果物は華やかなものではありませんが、フェーズ2と3を支える唯一の基盤です。また、PQC準拠の証明が求められ始めたとき、大半の内部監査部門や外部の規制当局が最初に確認する成果物でもあります。

### フェーズ2：Mosca方程式を用いたリスクのトリアージ

CBOMが手元にあれば、金融機関はMoscaの枠組みを資産ごとに適用できます。各暗号依存関係について問うべきは、**S + M > Q**が成り立つかどうか、すなわちデータの保存期間と移行時間の合計がCRQCまでの推定時間を超えるかどうかです。この不等式が最も深刻な資産、つまり移行に何年もかかるインフラ上にある長期保存の機密データは、優先順位の先頭に置かれます。データの寿命が短い資産や、すでに近代化されたインフラ上の資産は、プログラムの後半に回すことができます。

このフェーズは、取締役会のリスク選好が最も明確に表れる段階です。金融機関が計画の前提として選ぶQの値は、事実上、量子ハードウェアの進歩の速度に対する戦略的な賭けです。保守的なQ（2030年代半ば）を選べば、より積極的な移行計画となり、短期的な設備投資額は大きくなります。楽観的なQ（2040年以降）を選べば、より緩やかな計画となり、すでに収集されているデータに対する残存リスクは高くなります。どちらも誤りではありません。ただし、いずれも技術部門の暗黙のデフォルトではなく、取締役会の明示的な決定であるべきです。

### フェーズ3：ハイブリッド導入

優先資産が特定されたら、Project Leapで実証され、NCSC、ANSSI、BSI、G7ロードマップが支持するハイブリッドパターンに沿って導入を進めるべきです。ハイブリッド導入では、従来型アルゴリズムとポスト量子アルゴリズムを並行して実行し、それらの出力を単一のエンベロープに統合します。この複合方式は、従来型の攻撃（今日は従来型アルゴリズムが持ちこたえます）と量子攻撃（将来はPQCアルゴリズムが持ちこたえます）の両方に対して安全です。具体的には、鍵カプセル化ではX25519とML-KEM-768またはML-KEM-1024を組み合わせ、署名では二重署名が運用上可能な場合にECDSAとML-DSAを組み合わせるのが一般的なパターンです。

ハイブリッドはどちらか一方だけの方式よりも「はるかに、はるかに重い」というProject Leapの知見は、この推奨に対する率直な反論材料です。取締役会は、移行期間中にコンピューティングとストレージの能力増強、ハンドシェイクの長時間化、証明書チェーンの複雑化を見込んでおくべきです。その代わりに、ハイブリッドは移行リスクの最大の要因、すなわち本番環境において1つの暗号基盤から別の基盤へ一気に切り替える崖っぷちのような移行を取り除きます。

## コストはどれほどか、そして何もしないことがなぜより高くつくのか

[2026年初めに報じられた ⧉](https://www.qnulabs.com/blog/bank-2030-expiry-date-q-day-fatal-strategy "Your Bank's 2030 Expiry：QNu Labs")Mastercardの分析では、金融セクター全体のPQC移行コストを世界で280億〜420億ドルと見積もっています。その総額の中で、実際の機関の支出を追跡した[RedCompass LabsとCMORGの調査 ⧉](https://www.cmorg.org.uk/sites/default/files/2025-06/CMORG%20-%20Guidance%20for%20Post-Quantum%20Cryptography%20-%20April%202025%20-%20TLP%20CLEAR%20(1).pdf "CMORG Guidance for Post-Quantum Cryptography")は、ティア1の銀行が準備プログラムに年間2,000万〜3,000万ドルを投じており、実施期間は複数の経営陣の任期にまたがることを示唆しています。これらは相当な金額です。しかし、比較すべき対象ではありません。

比較すべきは、遡及的な解読が1回起きた場合のコストです。収集された送金トラフィック、M&A関連の通信、取引相手のエクスポージャーのデータが2032年に敵対者に読まれるようになった金融機関にとって、運用上および評判上のコストは移行の設備投資額では収まりません。その上限は、基礎となる10年分の戦略情報の価値によって決まり、システム上重要な金融機関であれば、それは想定しうるどの移行予算よりも著しく大きくなります。暗号移行を技術のアップグレードではなくシステミックなリスク管理の課題と位置づけるG7の見方は正しく、取締役会はその前提に立って取り組むべきです。

分けて考えるべき2つ目のコスト項目があります。PQCへの移行は、暗号アジリティ、すなわち依存するシステムを再構築することなく暗号アルゴリズムを入れ替えられるアーキテクチャ上の能力を実現するための強制力となります。現在、大半の金融機関は暗号アジリティを備えていません。そのRSAやECCへの依存は、数十年にわたって積み重なったPKI、コード署名チェーン、ベンダー連携、独自プロトコルに深く組み込まれています。PQC移行の圧力のもとで行われるアジリティへの投資は、長く価値を持ちます。格子ベースのPQCの後継であれ、量子鍵配送のオーバーレイであれ、まだ標準化のロードマップにない何かであれ、次の暗号移行が訪れたときに再び活用されます。正しく扱えば、PQC移行の設備投資は、継続的な選択肢をもたらす一度きりの投資です。

## 結論

ポスト量子移行を2026年の取締役会レベルの優先事項として扱うべき根拠は、CRQCが目前に迫っていることにあるのではありません。その見通しは依然として本当に不確かです。信頼できる学術的見解では、2028年までにCRQCが実現する確率は1%を大きく下回り、2037〜2040年までに約50%に上昇するとされています。根拠は、不確かではない3つの別の観察に基づいています。

第1に、「今収集し、後で解読する」は現在起きており、10年以上の機密保持が求められるデータは、CRQCがいつ到来するかにかかわらず危険にさらされています。第2に、大手金融機関の暗号資産の移行には、十分な資金と経営陣の注力があっても5〜7年かかります。つまり、2026年に開始したプログラムが完了するのは2031年頃であり、これはCRQCの確率分布の保守的な側に十分収まる時期です。第3に、規制当局の期待はこの12か月で大きく厳格化しており、2026年の取締役会議事録に明確なPQCプログラムが記録されている金融機関は、様子見の姿勢しか記録されていない金融機関よりも、はるかに有利な立場に立つことになります。

今始める金融機関には、選択できるという利点があります。作業を複数の経営陣の任期にわたって段階的に進め、より広範なレジリエンス施策と統合し、ハイブリッド導入の運用コストを通常の資本計画の中で吸収できます。待つ金融機関は、より厳しい期限のもとで、段階分けの余地も少なく、PQC対応ハードウェア、専門人材、ベンダーの能力の供給制約を背景に、同じ作業に直面することになります。早期に行動するコストは既知です。遅れて行動するコストは、まさにリスク管理が回避するよう設計されている形で非対称なのです。

本サイトの関連記事として、[量子しきい値の圧縮に関する2026年4月の記事](https://sebastienrousseau.com/2026-04-11-quantum-thresholds-are-moving-again/index.html "Quantum Thresholds Are Moving Again")では基盤となるハードウェアの進展を検討し、[CRYSTALS-Kyberに関する2023年11月の分析](https://sebastienrousseau.com/2023-11-19-crystals-kyber-the-safeguarding-algorithm-in-a-quantum-age/index.html "CRYSTALS-Kyber: The Safeguarding Algorithm in a Quantum Age")では現在ML-KEMとして標準化されている数学的基盤を扱い、[量子鍵配送に関する2023年12月の記事](https://sebastienrousseau.com/2023-12-11-quantum-key-distribution-revolutionising-security-in-banking/index.html "Quantum Key Distribution Revolutionising Security in Banking")では補完的な[QKD](/2023-12-11-quantum-key-distribution-revolutionising-security-in-banking/index.html)オーバーレイを取り上げました。また、[KyberLibのオープンソース参照実装](https://sebastienrousseau.com/2023-11-28-kyberlib-a-rust-powered-shield-against-quantum-threats/index.html "KyberLib: A Rust-Powered Shield Against Quantum Threats")は、暗号領域を直接検証したい金融機関向けに、基盤となるプリミティブを実際に動作するRustで実装したものです。規制上の見出しだけでなく、実務的かつ技術的な詳細に向き合うことこそが、取締役会が信頼できる移行プログラムを形だけのコンプライアンスと見分ける方法です。

## よくある質問

**暗号解読能力を持つ量子コンピュータは、実際にはいつ実現するのですか。**

信頼できる推定値には大きな幅があります。2026年初め時点で、公開されている量子技術の実証は約24〜28論理量子ビットを達成しています。一方、CRQCには約6,000論理量子ビットが必要と推定されており、誤り訂正の方式によって、それを10万から数百万の物理量子ビットが支える必要があります。専門家のコンセンサスでは、2028年までのCRQCの実現確率は1%未満、2037〜2040年までに約50%とされていますが、予測間のばらつきは大きくなっています。理論上の必要リソース推定が最近縮小していること、すなわち数年前の2,000万量子ビットから、Gidneyの2025年の研究では100万未満へ、さらに2026年2月のQLDPCアーキテクチャ論文では約10万へと減少したことで、計画期間は短縮しています。取締役会としての適切な計画前提は、高リスクシステムについては2030年代半ば、保守的な中間点としては2030年代末であり、HNDLのリスクが主な懸念であれば、さらに早い時期を想定すべきです。

**純粋なポスト量子ではなく、なぜハイブリッド導入なのですか。**

理由は3つあります。第1に、ML-KEMとML-DSAは十分に検証されているものの、RSAやECCに比べて暗号解析の歴史が浅いことです。ハイブリッド方式はどちらかの要素が持ちこたえれば安全ですが、純粋なPQC方式は、格子問題が予想外に弱体化した場合に危険にさらされます。第2に、ハイブリッドはまだ移行していない取引相手との後方互換性を維持できることです。これは複数年にわたる業界全体の移行において不可欠です。第3に、オーストラリア信号局を除くすべての主要当局が、移行期間中のハイブリッドを明示的に推奨していることです。NCSC、ANSSI、BSI、NLNCSA、G7の枠組みはいずれも、二重エンベロープ方式を支持しています。その代償は、Project Leapが定量化したとおり、コンピューティングとストレージのオーバーヘッドが大幅に増えることです。それが選択肢を確保するための対価です。

**ML-KEMとML-DSAの両方が必要ですか。それとも一方を選べますか。**

両方が必要です。ML-KEMとML-DSAは異なる暗号上の役割を担います。ML-KEMは、TLS、VPN、モバイル認証など、2者が共有対称鍵に合意する必要があるプロトコルにおける鍵確立のプリミティブを置き換えます。ML-DSAは、PKI証明書、コード署名、文書署名、SWIFT型の認証付きメッセージング、IDアサーションにおけるデジタル署名のプリミティブを置き換えます。金融機関の暗号資産では、両方の種類のプリミティブがさまざまな箇所で使われているため、移行では両方に対処しなければなりません。運用上の負荷が大きいのは、通常、署名サイズが著しく大きい（ECDSAの50〜70倍）ML-DSAの方です。大半の移行キャパシティ評価では、ML-DSAに関するネットワークとストレージの計画作業が中心を占めます。

**これほど大規模なプログラムの進捗は、どのように測ればよいですか。**

実務的で、主要な規制の枠組みとも整合する指標が3つあります。**CBOMのカバー率**：金融機関の非対称暗号の使用箇所のうち、棚卸し、分類、移行優先度のタグ付けが完了した割合です。**高リスク資産の移行カバー率**：MoscaのS + M > Qの条件が成り立つ資産のうち、ハイブリッドPQCに移行した割合です。**暗号アジリティのカバー率**：暗号に依存するシステムのうち、コード変更なしに設定だけでアルゴリズムを入れ替えられるものの割合です。G7 CEGのロードマップ、NCSCの3段階の枠組み、EUの協調ロードマップはいずれも、用語は異なるものの、おおむねこの3つの指標に対応しています。

**あと1年待つことのコストはどれくらいですか。**

ゼロではなく、対称的でもありません。1年待つと、長期保存データに対するHNDL対策を1年分失います。機密保持の要件が2040年まで及ぶデータは、必要以上に1年長く危険にさらされることになります。また、固定された規制上の期限（ASDの2030年、NSA CNSA 2.0のマイルストーン、EUの2030年の重要システム目標）に対して移行期間が圧縮され、実行リスクの増大と段階分けの柔軟性の低下につながります。さらに、すでに市場で顕在化しており、業界最大手が計画から実行に移るにつれて悪化するベンダーと人材の供給制約に、金融機関をさらすことになります。どの年をとっても壊滅的なコストではありませんが、それは複利的に積み重なります。そして規制環境は、取締役会が支出ではなく遅延について説明を求められる方向へと収束しつつあります。

## 参考文献

- Sebastien Rousseau, (2026). [Quantum Thresholds Are Moving Again](https://sebastienrousseau.com/2026-04-11-quantum-thresholds-are-moving-again/index.html "Quantum Thresholds Are Moving Again").
- Sebastien Rousseau, (2023). [CRYSTALS-Kyber: The Safeguarding Algorithm in a Quantum Age](https://sebastienrousseau.com/2023-11-19-crystals-kyber-the-safeguarding-algorithm-in-a-quantum-age/index.html "CRYSTALS-Kyber: The Safeguarding Algorithm in a Quantum Age").
- Sebastien Rousseau, (2023). [Quantum Key Distribution Revolutionising Security in Banking](https://sebastienrousseau.com/2023-12-11-quantum-key-distribution-revolutionising-security-in-banking/index.html "Quantum Key Distribution Revolutionising Security in Banking").
- Sebastien Rousseau, (2023). [KyberLib: A Rust-Powered Shield Against Quantum Threats](https://sebastienrousseau.com/2023-11-28-kyberlib-a-rust-powered-shield-against-quantum-threats/index.html "KyberLib: A Rust-Powered Shield Against Quantum Threats").
- G7 Cyber Expert Group, (2026). [Advancing a Coordinated Roadmap for the Transition to Post-Quantum Cryptography in the Financial Sector ⧉](https://www.gov.uk/government/publications/advancing-a-coordinated-roadmap-for-the-transition-to-post-quantum-cryptography-in-the-financial-sector/g7-cyber-expert-group-statement-on-advancing-a-coordinated-roadmap-for-the-transition-to-post-quantum-cryptography-in-the-financial-sector-january-20 "G7 CEG Statement, January 2026"). GOV.UK.
- Bank for International Settlements, (2025). [Project Leap Phase 2: Quantum-Proofing Payment Systems ⧉](https://www.bis.org/publ/othp107.htm "Project Leap phase 2: quantum-proofing payment systems"). BIS.
- Bank for International Settlements, (2025). [Project Leap: Quantum-Proofing the Financial System ⧉](https://www.bis.org/about/bisih/topics/cyber_security/leap.htm "Project Leap: quantum-proofing the financial system"). BIS.
- NIST, (2024). [FIPS 203: Module-Lattice-Based Key-Encapsulation Mechanism Standard ⧉](https://csrc.nist.gov/pubs/fips/203/final "FIPS 203, Module-Lattice-Based Key-Encapsulation Mechanism Standard"). NIST.
- UK NCSC, (2025). [Timelines for Migration to Post-Quantum Cryptography ⧉](https://www.ncsc.gov.uk/guidance/pqc-migration-timelines "Timelines for migration to post-quantum cryptography：NCSC"). UK National Cyber Security Centre.
- CMORG, (2025). [Guidance for Post-Quantum Cryptography ⧉](https://www.cmorg.org.uk/sites/default/files/2025-06/CMORG%20-%20Guidance%20for%20Post-Quantum%20Cryptography%20-%20April%202025%20-%20TLP%20CLEAR%20(1).pdf "CMORG Guidance for Post-Quantum Cryptography"). Cross-Market Operational Resilience Group.
- Post-Quantum Cryptography Coalition, (2025). [International PQC Requirements ⧉](https://pqcc.org/international-pqc-requirements/ "International PQC Requirements：Post-Quantum Cryptography Coalition"). PQCC.
- PQShield, (2025). [PQC Roadmaps and Transition Guidance ⧉](https://web.archive.org/web/20261020010642/https://pqshield.com/pqc-transition-roadmaps-and-guidance/ "PQC Roadmaps and Transition Guidance"). PQShield.
- Banking.Vision, (2026). [The Year of Quantum Computing: 2026 ⧉](https://banking.vision/en/the-year-of-quantum-computing/ "The Year of Quantum Computing 2026"). Banking.Vision / msg for banking.
- The Quantum Insider, (2026). [How to Prep For Post-Quantum Cryptography: G7 Releases Roadmap ⧉](https://thequantuminsider.com/2026/01/15/how-to-prep-for-post-quantum-crytography-g7-releases-roadmap-to-help-financial-sector-navigate-transition-to-quantum-era/ "How to Prep For Post-Quantum Cryptography：The Quantum Insider"). The Quantum Insider.
- Quantum Computing Report, (2026). [Shor, QLDPC Codes, and the Compression of RSA-2048 Resource Estimates ⧉](https://quantumcomputingreport.com/shor-qldpc-codes-and-the-compression-of-rsa-2048-resource-estimates-part-i/ "Shor, QLDPC Codes, and the Compression of RSA-2048 Resource Estimates"). Quantum Computing Report.
- Cryptomathic, (2025). [A Banker's Guide to Quantum Safe Cryptography：Roadmap to PQC Migration for Financial Institutions ⧉](https://www.cryptomathic.com/a-bankers-guide-to-quantum-safe-cryptography-part-3-roadmap-to-pqc-migration-for-financial-institutions-cryptomathic "A Banker's Guide to Quantum Safe Cryptography"). Cryptomathic.
- Forrester, (2025). [2026 Asia Pacific Predictions: Quantum Security ⧉](https://www.forrester.com/press-newsroom/forrester-apac-2026-predictions/ "Forrester's 2026 APAC Predictions"). Forrester Research.
- The Asian Banker, (2025). [Building Resilience for a Quantum-Ready Financial System ⧉](https://www.theasianbanker.com/updates-and-articles/building-resilience-for-a-quantum-ready-financial-system "Building resilience for a quantum-ready financial system"). The Asian Banker.
