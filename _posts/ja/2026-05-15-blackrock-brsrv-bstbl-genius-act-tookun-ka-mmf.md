---
title: "BlackRock BRSRV、BSTBL、GENIUS Act、トークン化された MMF"
subtitle: "GENIUS Act の下のステーブルコインの利回り迂回"
description: "ステーブルコインは GENIUS Act の下で利回りを支払えません。BlackRock の BRSRV と BSTBL の申請は迂回策を示します:規制されたステーブルコインと並んで動作するトークン化マネー・マーケット・ファンド。"
date: "May 15, 2026"
language: "ja-JP"
locale: "ja_JP"
banner: "https://cloudcdn.pro/stocks/images/markus-winkler-IrRbSND5EUc-unsplash.webp"
banner_alt: "金融データのダッシュボード"
keywords: "BlackRock, BRSRV, BSTBL, GENIUS Act, ステーブルコイン, トークン化, MMF, マネー・マーケット・ファンド, デジタル資産, 利回り, 規制"
last_reviewed: "2026-05-15"
---


GENIUS Actの下では、ステーブルコインは利回りを支払うことができません。2026年5月8日、BlackRockはこの制約を解消する2つの商品についてSECへの登録届出を行いました。これらはステーブルコインではなくマネー・マーケット・ファンド（MMF）として規制される一方、ウォレット内ではパブリック・ブロックチェーン上の利回り付きドルのように振る舞います。

---

> **要点**
>
> - 2025年7月に署名され、現在は規則制定の最終段階にある**GENIUS Act**は、決済用ステーブルコインの発行者が、ステーブルコインを保有、使用、または保持しているというだけの理由で保有者に利息や利回りを支払うことを禁止しています。OCCの2026年3月の提案はこれをさらに強化し、関連会社や第三者を通じた利回りの仕組みも禁止に違反するという反証可能な推定を設けました。
> - これが生む経済的な問題は単純です。**流通中の決済用ステーブルコインが約2,810億ドル**に達し、米国債利回りが数年来の高水準にある中、ウォレット保有者が受け取るもの（ゼロ）と裏付けとなる準備資産が稼ぐもの（約4〜5%）との差は、現在、年間数百億ドル規模に上ります。
> - **2026年5月8日、BlackRockは2件のSEC登録届出書を提出しました**。これらは利回り禁止に違反することなく、この差を取り込むものです。なぜなら、どちらの商品も法的にはステーブルコインではないからです。
> - **BRSRV**（BlackRock Daily Reinvestment Stablecoin Reserve Vehicle）は、現金、残存期間93日未満の米国債、および米国債を担保とする翌日物レポを保有する新しいMMFです。Securitize Transfer Agent LLCを法的な所有権記録とし、許可型のマルチチェーン・フレームワークを通じて「OnChain Shares」を発行します。最低投資額は300万ドルです。GENIUS Actの下で適格準備資産として認められるよう設計されています。
> - **BSTBL**は、アーキテクチャの観点でより重要な届出です。BlackRockの既存の**60億〜70億ドル規模のSelect Treasury Based Liquidity Fund**にERC-20のシェアクラスを追加するもので、BNY Mellon Investment Servicingが名義書換代理人となり、株主をEthereum上に記録します。BlackRockの既存MMF商品にパブリックEthereum上のシェアクラスが追加されるのは、これが初めてです。
> - このパターンは今や業界全体で見られます。**トークン化MMFは、GENIUS Actがステーブルコインへの利回り付与を禁止したことで、必然となったアーキテクチャです。**BlackRockのBUIDLが約40%のシェアで首位に立つ140億ドル規模のトークン化米国債市場は、次の「ウォレット・ドル」の波がどこに向かうかを示す初期の指標です。

---

## 政策的立場の表明でもある届出

2026年5月8日のBlackRockの2件の届出は、唐突に現れたものではありません。その1週間前、BlackRockはGENIUS Act施行規則に関する意見募集の最終日に、通貨監督庁（OCC）へ[17ページの意見書 ⧉](https://www.theblock.co/post/399812/blackrock-urges-occ-to-drop-tokenized-reserve-cap-idea-expand-eligible-assets-in-genius-act-comment-letter "BlackRock urges OCC to drop tokenized reserve cap idea, expand eligible assets in GENIUS Act comment letter")を提出していました。さらにその4日後には、同庁への7つの主要提言の[公開要約をXに掲載していました ⧉](https://beincrypto.com/blackrock-occ-stablecoin-genius-act-comment/ "BlackRock Backs OCC Stablecoin Rules Under GENIUS Act")。

提言と新たな届出は、2部構成の1つの文書として読むのが最適です。意見書は、OCCがトークン化準備資産に対する20%の上限案を撤回すること、適格ETFが政府系MMFと同じ扱いを受けることを確認すること、そして即日決済の政府系MMF（GMMF）を週次流動性の下限に算入できるようにすることを求めました。その4日後の届出は、まさにこれらの立場から恩恵を受ける商品を登録するものでした。すなわち、GENIUS Actの下で適格準備資産となるよう明確に設計された新ファンド（BRSRV）と、同社の既存の60億〜70億ドル規模の米国債流動性ファンドに追加されるトークン化シェアクラス（BSTBL）です。OCCが最終規則でBlackRockの立場を採用するか否かにかかわらず、同社は規制当局が無視しにくいほどの具体性をもって、自社商品を政策論争の中に位置づけました。

これが、一見すると巧妙な法的エンジニアリングに見えるものの戦略的背景です。より正確には、世界最大の資産運用会社が、米国法において「ステーブルコイン」と「トークン化証券」の境界線をどこに引くべきかを宣言し、その線の両側に位置する商品を登録したものと読むべきです。

## ステーブルコインが利回りを支払えない理由

2025年7月に署名され、現在はOCC、FDIC、連邦準備制度による重複する規則制定の基盤となっているGENIUS Actは、きわめて明快な概念上の区別を設けています。同法における「決済用ステーブルコイン」とは、法定通貨に対して安定した価値を維持するよう設計され、高品質の準備資産に裏付けられ、額面で償還可能なデジタル資産です。「許可決済用ステーブルコイン発行者」（PPSI）とは、そうしたトークンの発行を認められた連邦または州の認可を受けた事業体です。そして[同法の第4条(a)(11) ⧉](https://www.lw.com/en/insights/occ-issues-proposal-to-implement-the-genius-act "OCC Issues Proposal to Implement the GENIUS Act")は、PPSIが、ステーブルコインを保有、使用、または保持しているというだけの理由で保有者に利息や利回りを支払うことを禁止しています。

OCCの2026年3月の[規則案 ⧉](https://www.nixonpeabody.com/insights/alerts/2026/04/02/proposed-occ-regulations-for-payment-stablecoins-under-the-genius-act "Proposed OCC regulations for payment stablecoins under the GENIUS Act")は、この禁止を運用面で拡大しました。関連会社や関係する第三者を経由して利回りを流す仕組み（たとえば、暗号資産取引所が特定のステーブルコインの保有者に「ロイヤルティ報酬」を支払う場合）も禁止に違反するという反証可能な推定を設け、そうでないことの立証責任を発行者に課しました。PPSIがパートナーのブランドでデジタル資産を発行し、そのパートナーが利回りを支払うホワイトラベル型の仕組みは、明示的に回避行為と推定されます。通貨監督庁は[2026年初めに示唆しました ⧉](https://www.compliancecorylated.com/news/us-occ-closes-genius-act-loophole-allowing-yield-bearing-stablecoins/ "US OCC closes GENIUS Act loophole allowing yield-bearing stablecoins")が、発行者が関連会社経由で支払うモデルを「抜け穴」とする位置づけは、いかなる容認的な形であっても最終規則には残らないとのことです。

この禁止の経済的根拠については議論があります。銀行業界がOCCに提出した意見は、利回り付きステーブルコインが取引用の銀行預金を流出させるとして、厳格な禁止を支持しました。この預金市場は[米財務省の諮問委員会によって約6.6兆ドルと推計されており ⧉](https://www.congress.gov/crs-product/IF13174 "The Stablecoin Yield Debate：Congressional Research Service")、そのかなりの部分が利回り付きのドル代替手段との競争による「リスクにさらされている」とされます。Coinbaseを筆頭とする暗号資産業界の意見はその逆を主張しました。インセンティブは決済分野の競争の中核であり、広範な禁止は銀行融資に実質的な影響を与えることなく、正味の厚生コストを課すというものです。

どちらの側の政策論がより優れているにせよ、現時点での法的な結論は確定しています。GENIUS Actの規制上の意味でのステーブルコインは、保有者に利回りを支払うことができません。しかし、保有者が次に自分のお金で何をできるかまでは定めることができません。そして、ここでアーキテクチャが分岐します。

## BRSRVのアーキテクチャ

BlackRock Daily Reinvestment Stablecoin Reserve Vehicleは、その内部構造においてはごく平凡なMMFです。現金、残存期間93日以下の米国債、および米国債を担保とする翌日物レポ取引を保有します。1940年投資会社法に基づくRule 2a-7に準拠しており、これは40年にわたり機関投資家向けMMFを規律してきたのと同じ規制アーキテクチャです。その利回りは、他のあらゆる政府系MMFと同様に、その時点の短期米国債金利から生じます。

新しいのはシェアクラスです。BRSRVの持分は、複数のパブリック・ブロックチェーンに接続する[許可型フレームワークを通じて「OnChain Shares」として発行され ⧉](https://unchainedcrypto.com/blackrock-files-for-two-new-tokenized-money-market-funds-targeting-stablecoin-capital/ "BlackRock Files for Two New Tokenized Money-Market Funds Targeting Stablecoin Capital")、[Securitize Transfer Agent LLCが正式な名義書換代理人を務めます ⧉](https://www.crowdfundinsider.com/2026/05/278346-blackrock-focuses-on-tokenization-initiatives-with-blockchain-enabled-funds/ "BlackRock Focuses On Tokenization Initiatives With Blockchain Enabled Funds")。オフチェーンの本人確認システム（BlackRockの既存の29億ドル規模の[BUIDLファンド ⧉](https://stablecoininsider.org/top-10-tokenized-treasury-funds-in-2026-buidl-benji-and-the-highest-yielding-on-chain-options/ "Top 10 Tokenized Treasury Funds in 2026")を支えるのと同種のKYC基盤）が、ウォレット・アドレスを確認済みの投資家に紐づけます。最低投資額は300万ドルです。届出書には、ファンドがローンチ時にどのブロックチェーンに対応するかはまだ記載されていません。

[複数の情報源が指摘しているように ⧉](https://cryptobriefing.com/blackrock-tokenized-money-market-funds-stablecoins/ "BlackRock doubles down on tokenization with new stablecoin reserve funds")、この商品はGENIUS Actの下で適格準備資産となるよう明確に設計されています。想定される購入者は個人のウォレット利用者ではありません。ステーブルコイン発行者（あるいは運転資金戦略の一環としてステーブルコインを保有するトレジャリー部門）であり、ステーブルコイン自体と同じブロックチェーン基盤上でプログラムによって保有できる、米国債利回りを生む商品を必要としている主体です。一文に要約すれば、「準備資産をオンチェーンに置き、米国債利回りを得て、規制当局の要件を満たす」というものです。

BlackRockにとって、この戦略的ポジションは見た目以上に鋭いものです。同社の既存のBUIDLファンドは、すでに最大級の「利回り付き」ステーブルコイン関連商品2つ、すなわちEthenaのUSDtbとSolanaベースのJupiterのJupUSDの準備資産の90%超を裏付けています。BRSRVは、その役割をGENIUS Actを踏まえて専用に拡張したものです。新制度の下で存在することになるすべてのPPSIの準備資産管理ワークフローのために特化して作られた、ホールセール向けの米国債利回り商品です。

## BSTBLのアーキテクチャ

2つ目の届出は、運用面でより興味深く、アーキテクチャ面でより重要です。BSTBL（既存のBlackRock Select Treasury Based Liquidity Fundのオンチェーン・シェアクラス）は新しいファンドではありません。すでに約60億〜70億ドルの資産を運用するMMF商品に重ねられた新しいシェアクラスです。このファンドは[2025年10月にGENIUS Actに準拠した構成へと再編され ⧉](https://www.theblock.co/post/399812/blackrock-urges-occ-to-drop-tokenized-reserve-cap-idea-expand-eligible-assets-in-genius-act-comment-letter "BlackRock urges OCC to drop tokenized reserve cap idea")、米国東部時間午後5時の取引締め切りと米国債中心の運用方針を備えており、現在ERC-20トークンとしてEthereum上に拡張されようとしています。

このシェアクラスの名義書換代理人は[BNY Mellon Investment Servicing ⧉](https://web.archive.org/web/20260511120731/https://www.mexc.com/news/1080472 "BlackRock files for two new tokenized funds with the U.S. SEC on Ethereum")で、ERC-20規格を用いてEthereum上で正式な株主名簿を管理します。BUIDLや現在市場にある他のすべての準拠型トークン化ファンドと同様に、オフチェーンのKYC基盤がウォレットを投資家の本人情報記録に紐づけます。BRSRVとの実質的な違いは、チェーン（パブリックなEthereumで、ERC-20トークンが持分を表す）と名義書換代理人（SecuritizeではなくBNY）です。さらに、BlackRockの既存MMFにパブリックEthereum上のシェアクラスが追加されるのはこれが初めてだという点も異なります。

この最後の点こそ、じっくり考える価値があります。BlackRockのこれまでのトークン化商品（最も代表的なのはBUIDL）は、オンチェーン・ネイティブのアーキテクチャを持つ新ファンドとして組成されていました。BSTBLは異なる、そしておそらくより影響の大きいアプローチを採っています。並行する構造を新たに構築するのではなく、新しいシェアクラスを追加することで、既存の大規模な従来型MMF商品をトークン化するというものです。これは、BlackRockの既存MMFであれば、原則としてどれでも同じパターンに従えることを意味します。競合他社の既存MMF（Vanguard、Fidelity、JPMorgan、State Street）も同様です。BSTBL以降、従来型MMF業界をトークン化するうえでのアーキテクチャ上の障壁は、かつてないほど低くなっています。

業界の文脈を示すと、トークン化された米国債は約20億ドルから[2026年5月時点で140億ドル ⧉](https://web.archive.org/web/20260511120731/https://www.mexc.com/news/1080472 "BlackRock files for two new tokenized funds with the U.S. SEC on Ethereum")にまで成長しました。BlackRockのBUIDLが約40%の市場シェアを持ち、Franklin TempletonのBENJI/FOBXXが8億5,000万ドル、Ondo FinanceのOUSGとUSDYの合計が第2位につけています。次の500億〜1,000億ドルは、BSTBLのような届出を通じて、すでに動き始めている可能性が高いでしょう。

## 決済用ステーブルコインとトークン化MMF：重要な違い

専門家でない読者にとって、「ステーブルコイン」と「トークン化MMFの持分」の違いは、規制上の細かな技術論に見えるかもしれません。しかし、そうではありません。この2つの商品は、米国証券法において本質的に異なる位置を占めており、その帰結は商品設計全体に及びます。

| 項目 | 決済用ステーブルコイン（GENIUS Act下） | トークン化MMFの持分（BRSRV / BSTBL型） |
|---|---|---|
| 法的地位 | 決済手段 | 証券（ファンド持分） |
| 準拠する制度 | GENIUS Act、OCC/FDIC/FRBの規則制定 | 1940年投資会社法、Rule 2a-7 |
| 発行者 | 許可決済用ステーブルコイン発行者（PPSI） | SEC登録ファンド（および名義書換代理人） |
| 準備資産要件 | 現金、短期米国債、レポ（厳格） | 現金、短期米国債、レポ（Rule 2a-7） |
| 保有者への利回り支払い | **不可**（第4条(a)(11)） | **可**（利回りは持分のリターン） |
| 償還 | 額面で随時 | NAVで、通常T+0またはT+1 |
| 所有権の記録 | 発行者のウォレット／オンチェーン | 名義書換代理人（法的）、ブロックチェーン（運用上） |
| 最低投資額 | なし（通常は個人向け） | 多額（BRSRVは300万ドル、BSTBLは機関投資家向け） |
| DeFiとのコンポーザビリティ | 高い | 高い（BUIDLが先例） |
| ウォレットでのユーザー体験 | 1ドルを維持するトークン | 利回りに応じて価値が積み上がるトークン |
| 銀行預金代替リスク | 規制上の中心的な懸念 | 大幅に低い（預金類似ではなく証券） |

*出典：GENIUS Actの条文、OCCの2026年3月の規則案（NPRM）、BlackRockの2026年5月8日の届出、Rule 2a-7の枠組みをもとに作成。*

最下段こそ、規制アーキテクチャを説明するものです。利回りを支払う決済用ステーブルコインは、銀行規制当局から見れば預金の代替物に見えます。利回りを支払うトークン化MMFの持分は証券に見えます。そして証券が預金と競合することは新しい懸念ではありません。従来型のMMFは40年間まさにそれを行ってきたからです。GENIUS Actは、預金代替という懸念のところに線を引いています。その線の明確に証券側にあるものはすべて、構造上、同法の利回り禁止の対象外となります。

## これは抜け穴なのか

これをGENIUS Actの「抜け穴」と呼びたくなるのも無理はありません（実際、届出以降、LinkedInや暗号資産系のTwitterでこの見方が広く見られます）。ステーブルコインは利回りを支払えないので、BlackRockは法的にステーブルコインではないものを届け出た、というわけです。この見方は見出しとしては巧みに要点を捉えています。しかし法的な性格づけとしては、実質を過小評価しています。

GENIUS Actの利回り禁止は、特定の標的を持つ特定の政策選択でした。その標的とは、通貨として機能するよう設計された種類の商品が銀行セクターにもたらす預金代替リスクです。トークン化MMFは通貨として機能するようには設計されていません。ファンド持分として機能するよう設計されており、このカテゴリーに何十年も適用されてきたあらゆる規制上の重み（Rule 2a-7、監査済みの準備資産、NAVの開示、名義書換代理人による法的な所有権記録）を伴っています。それらのファンド持分がたまたまEthereumや他のパブリック・チェーン上で決済されるようになったとしても、証券法上の性質は変わりません。OCC自身の[規則案 ⧉](https://www.morganlewis.com/pubs/2026/04/occs-genius-act-proposal-what-prospective-issuers-need-to-know "Stablecoin Regulation: OCC Proposal Under the GENIUS Act")も、トークン化準備資産を正当なカテゴリーとして明示的に想定しています。争点は20%の上限であって、この資産クラスの存在ではありません。

本当に新しいのはユーザー体験です。パブリック・チェーン上のウォレットでトークン化MMFの持分を保有する人は、ステーブルコインのように*見える*もの（代替可能なトークンで、ピアツーピアで移転でき、DeFi基盤と組み合わせ可能）を持っていますが、それは証券のように*振る舞います*（NAVが積み上がり、保有者はKYCリストに載り、名義書換代理人の記録が法的に優先される）。「法的にはステーブルコインではない」という見出し的な見方は、その範囲では正しいものです。より深い観察は、GENIUS Actが決済用ステーブルコインのカテゴリーで利回りを禁止したことにより、利回り付きオンチェーン・ドルの担い手としてトークン化MMFに収束することを、事実上業界に*求めた*という点です。同法は線を引き、業界は予想どおり、その線のより有利な側に位置する商品を組成しました。これは抜け穴ではありません。規制アーキテクチャの設計がおおむね意図どおりに機能しているのです。たとえ、それが機関投資家向け商品を生み出す速度が、多くの関係者の予想より速いとしても。

## セクター別の意味合い

5月8日の届出の影響は一様ではありません。戦略的な対応は、金融機関がバリューチェーンのどこに位置するかによって大きく異なります。

### ステーブルコイン発行者（PPSI）

Circle、Tether、PayPal、そして次世代の銀行発行の決済用ステーブルコインにとって、BRSRVは、これまで場当たり的な答えしかなかった問いに対する運用上の答えです。その問いとは、米国債利回りを生み、かつ発行したステーブルコインと同じチェーン上にネイティブに存在する必要がある準備資産を、どこに置くのかというものです。短期国債（T-bill）の直接保有は発行規模では機能しますが、運用負担が重くなります。BUIDLの保有も機能しますが、BUIDLの構造はGENIUS Actの準備資産の枠組みを前提に特別に設計されたものではありません。BRSRVはそうです。競争上の帰結として、Circle、Tether、銀行発行のPPSIは今や、準備資産管理に組み込める信頼性の高い、GENIUS Act向けに設計されたホールセール商品を手にしました。そして準備資産をBlackRock商品に切り替える限界コストは、構造的に、かつてないほど低くなっています。

### 銀行とMMF運用会社

大規模なMMF事業を運営する銀行（JPMorgan、State Street、BNY Mellon、Northern Trust、Vanguard、Fidelity）にとって、BSTBLは自社商品がおそらく行わなければならないことの運用上のテンプレートです。アーキテクチャのパターンはもう明らかです。既存のMMFを使い、新しいオンチェーン・シェアクラスをSECに登録し、Ethereum（または他の主要なパブリック・チェーン）上で株主名簿を管理する名義書換代理人を任命し、オフチェーンのKYCでアクセスを制限する、というものです。BSTBL型では、既存の100億〜500億ドル規模のMMFにトークン化シェアクラスを設けるうえでの参入障壁は、技術的なものではなく、主として規制上および運用上のものです。BSTBLの名義書換代理人としてのBNY Mellonの役割（ERC-20を用いてEthereum上に株主を記録する）自体が、従来の名義書換代理の基盤が、何十年もファンド所有権の法的記録を管理してきたまさにその機関によって、パブリック・チェーンへと拡張されつつあることを示すシグナルです。

### DeFiプロトコルとオンチェーン・トレジャリー

DeFiプロトコルにとって、BRSRVとBSTBLは、BUIDLが始めたパターンを拡張するものです。それは、高品質な米国債担保が、オフチェーンのカストディ口座から、レンディング、デリバティブ、仕組商品と組み合わせ可能なオンチェーン商品へと移行するという流れです。EthenaのUSDtbとJupiterのJupUSDは先行事例であり、その背後にある設計の余地は今や大幅に広がっています。リスク上の考慮点（これは軽視できません）は、原資産となる商品がKYCで制限された許可型であるため、DeFiネイティブなシステムが前提にできる「パーミッションレス」な組み合わせの程度が限られることです。今後12か月に現れる統合パターンが、トークン化MMFがどれだけ円滑にオンチェーン経済の主要な担保レイヤーとなるかを決めるでしょう。

### 規制当局

OCC、FDIC、連邦準備制度にとって、5月8日の届出は、規制の境界が何を受け入れるよう求められているかを明確にするものです。GENIUS Actの利回り禁止は、オンチェーンの利回りがウォレット保有者に届くことを明らかに止められていません。その利回りを届けるアーキテクチャを、決済用ステーブルコインのカテゴリー（これらの規制当局が直接監督する）から、登録ファンドのカテゴリー（SECが監督する）へと移しただけです。これは必ずしも悪い結果ではありません。登録ファンドはよく理解された規制カテゴリーだからです。しかし、省庁間の連携という問題が運用上より切実になることを意味します。2027年1月までに予定されるOCCの最終規則が、トークン化準備資産に対する20%の上限が何らかの形で残るかどうか、そして「決済用ステーブルコイン」と「トークン化MMFの持分」の線引きが発行者レベルで維持されるのか、それともウォレット・レベルでさらに曖昧になることが許されるのかを決めることになります。

## 結論

2026年5月8日の届出は、それ自体がパラダイムシフトというわけではありません。1社の資産運用会社による個別の商品であり、OCCの規則制定によって開かれた特定の規制上の期間に届け出られたものです。しかし、それらが捉えているのは、BlackRockが2024年3月にBUIDLを立ち上げて以来見えてきた業界レベルの移行の姿であり、GENIUS Actはそれを抑制するどころか加速させました。

GENIUS Actの意味でのステーブルコインは、これまで得意としてきたことを今後も続けるでしょう。効率的な決済、ほぼ即時のクロスボーダー送金、安定した価値尺度を必要とするユースケース向けのプログラマブル・マネーです。現行および提案中の規則の下では、保有者に利回りを支払うことはありません。ウォレット内の利回り付きドル、つまりステーブルコインと同じ形態をとりながら保有者に米国債利回りを積み上げる商品は、登録ファンドが発行し、名義書換代理人（Securitize、BNY Mellon、そしておそらく他の数社）を法的な所有権記録とするトークン化MMFの持分になるでしょう。BRSRVとBSTBLは、そのパターンの初期の機関投資家向けの表れです。これが最後ではないでしょう。

本サイトの過去の関連記事として、[Ethereumの技術スタックに関する2018年1月の記事 ⧉](https://sebastienrousseau.com/2018-01-09-understanding-the-technology-behind-blockchain/index.html "Understanding the Technology behind Blockchain")はBSTBLが現在載っている基盤を、[ERC-20規格に関する2018年1月の記事 ⧉](https://sebastienrousseau.com/2018-01-24-the-erc-20-token-standard/index.html "ERC-20: The Ethereum Token Interface That Changed the World")はBlackRockが選んだシェアクラスの表現方法を、[高速決済型暗号資産に関する2018年2月の分析 ⧉](https://sebastienrousseau.com/2018-02-04-unveiling-a-new-cryptocurrency-and-offering-future-faster-payment-solution/index.html "Unveiling a New Cryptocurrency and Faster Payment Solution")は利回り付きオンチェーン商品が現在部分的に解決しつつあるユーザー体験の問題を扱いました。また、[SWIFT CBPR+の構造化住所期限に関する最近の記事](https://sebastienrousseau.com/2026-05-12-iso-20022-pacs008-structured-address-deadline/index.html "The November 2026 pacs.008 Structured-Address Deadline")は、BlackRockの届出も一部をなす、より広い決済近代化の議論の隣接領域に位置します。これらを照らし合わせる目的は、特定のアーキテクチャが勝利したと主張することではありません。2026年において、機関投資家向けの金融システムとオンチェーンの金融システムが、わずか1年前にどちらも予想していなかったほどの速さで、共通の基本要素へと収束しつつあるということです。

## よくある質問

**BRSRV/BSTBLとUSDCのようなステーブルコインとの実際の違いは何ですか。**

ウォレット内では、違いはほとんど見えません。どちらもパブリック・ブロックチェーン上の代替可能なトークンで、ドル（または原資産のファンド持分の価値）に償還でき、DeFiと組み合わせることができます。法律上は、違いは大きなものです。USDCはGENIUS Actの下での決済用ステーブルコインで、許可決済用ステーブルコイン発行者が発行し、保有者への利回り支払いが禁止されています。BRSRVとBSTBLは1940年投資会社法の下での登録MMFのシェアクラスで、Rule 2a-7で規制され、利回りは持分の自然なリターンです。BRSRVの保有者は、法的にはファンドの株主です。USDCの保有者は、法的には決済手段の保有者です。

**どちらもEthereum上のBlackRockのトークン化ファンドなのに、BSTBLはBUIDLと何が違うのですか。**

2024年3月に立ち上げられたBUIDLは、当初からオンチェーンのアーキテクチャを持つ新ファンドとして組成され、Securitizeをパートナーとし、デジタル資産のワークフローにネイティブな設計でした。これに対しBSTBLは、既存の60億〜70億ドル規模の従来型MMFであるSelect Treasury Based Liquidity Fundに追加された新しいオンチェーン・シェアクラスです。名義書換代理人はBNY Mellonが務めます。アーキテクチャ上の意義は、BSTBLが、既存の大規模な従来型MMF商品を新ファンドとして作り直すことなくオンチェーン化する方法を示している点です。このテンプレートが機能すれば、業界のあらゆる従来型MMFに転用できます。

**トークン化準備資産に対するOCCの20%上限は、なぜ議論を呼んでいるのですか。**

OCCの2026年3月の提案は、ステーブルコイン発行者の準備資産のうちトークン化された形で保有できる割合に20%の上限を設ける可能性を示しました。BlackRockの意見書は、これはOCCの監督目的にとって「無関係」だと主張しました。準備資産のリスク特性を決めるのは信用度、デュレーション、流動性であり、分散型台帳上で保有・移転されるかどうかではないからです。運用面では、この上限はEthenaのUSDtbやJupiterのJupUSDといった商品の主要な準備資産の裏付けとしてのBUIDLの役割を制約することになります。両商品とも現在、準備資産の90%超をBUIDLに依存しています。2027年1月までに予定されるOCCの最終規則が、この上限が残るのか、引き上げられるのか、撤廃されるのかを決めることになります。

**BRSRVの届出が対応するブロックチェーンを明記していないことは、何を意味しますか。**

これは戦略的な曖昧さではなく、初期段階のSEC届出によくある特徴です。届出書は、特定のチェーンを確約することなく、法的な構造（Securitizeを名義書換代理人とし、許可型フレームワークを通じてOnChain Sharesを発行する登録ファンド）を定めています。チェーンについては、BlackRockがローンチ間近に発表する可能性が高いでしょう。BUIDL自体もEthereumでローンチされ、その後Polygon、Avalanche、Optimism、Aptos、Arbitrumへと拡大しました。届出書に「複数のパブリック・ブロックチェーン」と明記されていることから、BRSRVも同様のマルチチェーン型をたどる可能性が最も高いと考えられます。

**これは商品カテゴリーとしての利回り付きステーブルコインの終わりですか。**

議会がGENIUS Actを改正しない限り、少なくとも米国連邦法の下では、カテゴリーとしての利回り付き決済用ステーブルコインの終わりです。しかし、利用者が実際に求めている商品カテゴリーである利回り付きオンチェーン・ドルの終わりではありません。このカテゴリーは今、トークン化MMFの持分へと移行しつつあります。BUIDL、BENJI、BRSRV、BSTBL、Ondoの商品、そしてBSTBL型が促すであろう競合するトークン化MMFの波です。ウォレット内での見え方は少し異なります（トークンの価値は1.00ドルで一定に保たれるのではなく、累積した利回りを反映します）が、経済的な機能、すなわち米国債利回りを伴うドル相当のエクスポージャーをパブリック・チェーン上で決済するという機能は、別の規制経路を通じて維持されています。

## 参考文献

- Sebastien Rousseau, (2026). [The November 2026 pacs.008 Structured-Address Deadline: A Six-Month View](https://sebastienrousseau.com/2026-05-12-iso-20022-pacs008-structured-address-deadline/index.html "The November 2026 pacs.008 Structured-Address Deadline").
- Sebastien Rousseau, (2018). [ERC-20: The Ethereum Token Interface That Changed the World](https://sebastienrousseau.com/2018-01-24-the-erc-20-token-standard/index.html "ERC-20: The Ethereum Token Interface That Changed the World").
- Sebastien Rousseau, (2018). [Understanding the Technology behind Blockchain](https://sebastienrousseau.com/2018-01-09-understanding-the-technology-behind-blockchain/index.html "Understanding the Technology behind Blockchain").
- Sebastien Rousseau, (2018). [Unveiling a New Cryptocurrency and Faster Payment Solution](https://sebastienrousseau.com/2018-02-04-unveiling-a-new-cryptocurrency-and-offering-future-faster-payment-solution/index.html "Unveiling a New Cryptocurrency and Faster Payment Solution").
- Unchained, (2026). [BlackRock Files for Two New Tokenized Money-Market Funds Targeting Stablecoin Capital ⧉](https://unchainedcrypto.com/blackrock-files-for-two-new-tokenized-money-market-funds-targeting-stablecoin-capital/ "BlackRock Files for Two New Tokenized Money-Market Funds Targeting Stablecoin Capital"). Unchained.
- The Block, (2026). [BlackRock urges OCC to drop tokenized reserve cap idea, expand eligible assets in GENIUS Act comment letter ⧉](https://www.theblock.co/post/399812/blackrock-urges-occ-to-drop-tokenized-reserve-cap-idea-expand-eligible-assets-in-genius-act-comment-letter "BlackRock urges OCC to drop tokenized reserve cap idea"). The Block.
- BeInCrypto, (2026). [BlackRock Backs OCC Stablecoin Rules Under GENIUS Act ⧉](https://beincrypto.com/blackrock-occ-stablecoin-genius-act-comment/ "BlackRock Backs OCC Stablecoin Rules Under GENIUS Act"). BeInCrypto.
- Markets Media, (2026). [BlackRock Fires 'Starting Gun for a New Financial Era' ⧉](https://www.marketsmedia.com/blackrock-fires-starting-gun-for-a-new-financial-era/ "BlackRock Fires 'Starting Gun for a New Financial Era'"). Markets Media.
- Crowdfund Insider, (2026). [BlackRock Focuses On Tokenization Initiatives With Blockchain Enabled Funds ⧉](https://www.crowdfundinsider.com/2026/05/278346-blackrock-focuses-on-tokenization-initiatives-with-blockchain-enabled-funds/ "BlackRock Focuses On Tokenization Initiatives With Blockchain Enabled Funds"). Crowdfund Insider.
- CoinDesk, (2026). [BlackRock Deepens Tokenization Push with New Onchain Fund Offerings ⧉](https://www.coindesk.com/business/2026/05/09/blackrock-deepens-tokenization-push-with-new-onchain-fund-offerings "BlackRock Deepens Tokenization Push with New Onchain Fund Offerings"). CoinDesk.
- Crypto Briefing, (2026). [BlackRock doubles down on tokenization with new stablecoin reserve funds ⧉](https://cryptobriefing.com/blackrock-tokenized-money-market-funds-stablecoins/ "BlackRock doubles down on tokenization with new stablecoin reserve funds"). Crypto Briefing.
- Latham & Watkins, (2026). [OCC Issues Proposal to Implement the GENIUS Act ⧉](https://www.lw.com/en/insights/occ-issues-proposal-to-implement-the-genius-act "OCC Issues Proposal to Implement the GENIUS Act"). Latham & Watkins.
- Nixon Peabody, (2026). [Proposed OCC Regulations for Payment Stablecoins Under the GENIUS Act ⧉](https://www.nixonpeabody.com/insights/alerts/2026/04/02/proposed-occ-regulations-for-payment-stablecoins-under-the-genius-act "Proposed OCC regulations for payment stablecoins under the GENIUS Act"). Nixon Peabody LLP.
- Morgan Lewis, (2026). [Stablecoin Regulation: OCC Proposal Under the GENIUS Act ⧉](https://www.morganlewis.com/pubs/2026/04/occs-genius-act-proposal-what-prospective-issuers-need-to-know "Stablecoin Regulation: OCC Proposal Under the GENIUS Act"). Morgan Lewis.
- American Banker, (2026). [Stablecoin yield debate dominates GENIUS rule comments ⧉](https://www.americanbanker.com/news/stablecoin-yield-debate-dominates-genius-rule-comments "Stablecoin yield debate dominates GENIUS rule comments"). American Banker.
- Congressional Research Service, (2026). [The Stablecoin Yield Debate ⧉](https://www.congress.gov/crs-product/IF13174 "The Stablecoin Yield Debate"). Congress.gov.
- Compliance Corylated, (2026). [US OCC closes GENIUS Act loophole allowing yield-bearing stablecoins ⧉](https://www.compliancecorylated.com/news/us-occ-closes-genius-act-loophole-allowing-yield-bearing-stablecoins/ "US OCC closes GENIUS Act loophole allowing yield-bearing stablecoins"). Compliance Corylated.
- CryptoSlate, (2025). [Tokenized US Treasuries just broke DeFi's most sacred rule ⧉](https://cryptoslate.com/tokenized-us-treasuries-silently-replaced-defis-foundation-and-you-missed-the-critical-9-billion-shift/ "Tokenized US Treasuries：CryptoSlate"). CryptoSlate.
- MEXC News, (2026). [BlackRock files for two new tokenized funds with the U.S. SEC on Ethereum ⧉](https://web.archive.org/web/20260511120731/https://www.mexc.com/news/1080472 "BlackRock files for two new tokenized funds with the U.S. SEC on Ethereum"). MEXC News.
- Stellar Foundation, (2026). [Franklin Templeton, Stellar Development Foundation Mark Five Years of BENJI ⧉](https://stellar.org/press/franklin-templeton-stellar-development-foundation-mark-five-years-of-benji-the-first-u-s-registered-tokenized-money-market-fund "Five Years of BENJI"). Stellar Development Foundation.
