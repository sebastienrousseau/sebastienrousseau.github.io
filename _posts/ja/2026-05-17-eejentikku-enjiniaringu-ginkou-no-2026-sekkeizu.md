---
title: "エージェンティック・エンジニアリング:銀行の 2026 年設計図"
subtitle: "監督付きオーケストレーションが直接プロンプトを置き換える"
description: "エージェンティック・エンジニアリングの実用的な設計図 ——直接プロンプトを置き換える監督付きオーケストレーション ——銀行のソフトウェア・エンジニアリングのために。"
date: "May 17, 2026"
language: "ja-JP"
locale: "ja_JP"
banner: "https://cloudcdn.pro/stocks/images/markus-winkler-IrRbSND5EUc-unsplash.webp"
banner_alt: "AI エージェントオーケストレーションの抽象的なビジュアル"
keywords: "エージェンティック AI, エージェント, AI オーケストレーション, MCP, AIBOM, EU AI 法, 銀行ソフトウェア, Bedrock Agents, Vertex AI Agent Builder, Azure AI Foundry"
last_reviewed: "2026-05-17"
---


# 銀行のためのエージェンティック・エンジニアリング：経営陣とそれを構築するエンジニアのための2026年ブループリント

エージェンティックAIは、世界の銀行業界でパイロットから本番運用へと移行しました。金融機関の70%が何らかの形でこれを利用していますが、成熟したガバナンスモデルを持つのは5社に1社にすぎません。その一方で、自律的な攻撃者はマシンの速度で活動しており、新しいシステムが相互運用しなければならないレガシーのCOBOL資産は1960年代のバッチ処理を前提に書かれたものです。さらに、EU AI法の高リスク要件の期限まで残り12週間です。本稿では、銀行が確保すべきエンジニアリングとガバナンスの立ち位置を示します。

---

> **主なポイント**
>
> - **バイブコーディングから仕様駆動開発へ**の移行は、もはや願望ではありません。2025年2月に「バイブコーディング」という言葉を生み出したAndrej Karpathyは、その1年後に、この時代が終わりつつあり、プロフェッショナルにとっての新たな標準は**エージェンティック・エンジニアリング**、つまり人間の監督のもとで詳細な仕様に基づいてエージェントを統括することだと[認めました ⧉](https://towardsdatascience.com/from-vibe-coding-to-spec-driven-development/ "From Vibe Coding to Spec-Driven Development")。
> - 銀行業界での導入は本物であり、加速しています。[銀行の70% ⧉](https://theuxda.com/blog/agentic-ai-banking-risk-next-financial-crisis-wont-be-human "Could Agentic AI Banking Threaten Global Financial Services")が何らかの形でエージェンティックAIを利用していると回答しています（本番運用16%、パイロット52%、EY 2026）。Wolters Kluwerによれば、今年は財務チームの44%がこれを利用する見込みで、前年比600%超の増加です。
> - **ガバナンスは追いついていません。**DeloitteのState of AI 2026によると、自律型AIエージェントについて成熟したガバナンスモデルを持つ企業は5社に1社にすぎません。DeloitteはMIT AI Risk Databaseの分析から、自律的またはエージェント的な振る舞いから生じうる[350以上のリスク ⧉](https://www.deloitte.com/us/en/insights/industry/financial-services/agentic-ai-risks-banking.html "Managing the new wave of risks from AI agents in banking")を特定しています。
> - **脅威の状況は産業化しています。**Anthropicは2025年11月、中国の国家支援グループGTG-1002がClaude Codeを乗っ取り、約30の標的に対して自律的なスパイ活動を行い、**戦術的作業の80〜90%をAIが独立して処理していた**ことを公表しました。Flashpointは、2025年11月から12月のわずかな期間だけで、[AI関連の不正な議論が**1,500%増加**した ⧉](https://www.hstoday.us/subject-matter-areas/cybersecurity/2026-global-threat-intelligence-report-highlights-rise-in-agentic-ai-cybercrime/ "2026 Global Threat Intelligence Report")ことを確認しています。
> - **レガシー資産は目に見えない制約です。**金融サービスのIT予算の70〜75%はレガシーの保守に費やされ、銀行の63%はいまも2000年以前に書かれたコードに依存しています。また、ほとんどの銀行では、中核プラットフォームが動作するCOBOLを保守できる社内人材は1〜2人しかいないと報告されています。このギャップを埋める主要な手段は、いまやエージェンティックAIです。
> - **規制の枠組みは収斂しつつあります。**EU AI法のもとでは、**2026年8月2日**に高リスクAIシステムへの規定が全面的に適用されます（附属書IIIは信用スコアリングと信用力評価を明示的に含んでいます）。DORAはすでに施行されています。SR 11-7は、規制当局の実務においてLLMとエージェント型システムにも適用範囲が拡大されています。違反に対する罰金は**3,500万ユーロまたは全世界年間売上高の7%**に達します。
> - **人間による監督は単一の概念ではありません。****HITL**（Human-in-the-Loop：人間の明示的な承認なしにはエージェントが実行できない方式）と**HOTL**（Human-on-the-Loop：人間の監視のもとでエージェントが自律的に実行する方式）の区別は、いまやEU AI法第14条への準拠における実務上の枠組みとなっています。高リスクのエージェントには、どちらのモデルを適用するかについて明確な立場が必要です。
> - **ほとんどのエージェントは自社で構築されるのではなく、購入されます。**DORAのもとでの第三者リスク管理は、2026年において最も大きく、かつ過小評価されている課題です。銀行が導入するエージェンティック機能の大半はベンダーが提供しますが、規制上の義務は銀行に残ります。そして既存のベンダー契約の多くは、第13条の文書化要件を満たすことができません。
> - **エージェンティック・エンジニアリングは「ChatGPTにMCPサーバーを加えたもの」ではありません。**それは、顧客ジャーニー、取引ライフサイクル、コントロールプレーン、監査基盤、量子耐性のある暗号基盤といった、組織のエンドツーエンドのフローに対する構造的な所有の立場です。これはチャットボットに委ねるのではなく、組織自身のエンジニアリング部門が構築し運用するものです。

---

## エージェンティック・エンジニアリングが避けられなくなった年

金融サービスにおけるAIをめぐる議論は、ごく最近まで、隣接しつつも異なる2つのものに支配されてきました。生成型チャットインターフェース（有用だが限定的）と、企業データに重ねる検索拡張生成（RAG）のパターン（有用だが、これも限定的）です。2025年後半から2026年初頭にかけて変わったのは、第3のカテゴリーである自律型エージェント、すなわち限られた人間の監督のもとで多段階のワークフローを計画、実行、完了するエージェントが、技術デモから運用の現実へと移行し、企業と脅威アクターの双方に同時に広がったことです。

[2025年2月に「バイブコーディング」という言葉を生み出した ⧉](https://towardsdatascience.com/from-vibe-coding-to-spec-driven-development/ "From Vibe Coding to Spec-Driven Development")Andrej Karpathyは、その後の1年間、プロのエンジニアがそれを超えていく様子を見てきました。彼による修正版の用語である*「エージェンティック・エンジニアリング」*は、いまや業界全体で使われています。この変化の本質は単純です。2026年の本格的なソフトウェア開発において、エンジニアが直接コードを書くことは99%の時間ありません。エンジニアはコードを書くエージェントを統括し、監督役を務めています。仕事はもはやエディタに文字を打ち込むことではなく、エージェントが生成できるものを制約する仕様を作成し、出力が通過すべき検証ゲートを設計し、エージェントが実装するアーキテクチャ上の判断を取りまとめることです。

この変化はエンジニアリングチーム内の話のように聞こえますが、銀行業ではそうではありません。これは取締役会レベルの議論です。なぜなら、社内のコードの作り方を書き換えているのと同じエージェンティックな能力が、外部の攻撃者の活動方法、規制当局が期待する監督のあり方、そして組織の境界の定義をも書き換えているからです。2026年末までにエージェンティック・エンジニアリングに対する自らの立場を確立していない銀行は、この問いを回避できた銀行ではありません。ベンダー、攻撃者、規制当局がその銀行に代わって答えを出してしまった銀行なのです。

## 銀行業界における導入の現状

全体像は明白です。2026年の複数の調査をまとめた研究によると、[銀行幹部の70% ⧉](https://thefinancialbrand.com/news/artificial-intelligence-banking/autonomous-ai-agents-redefine-banking-growth-196646 "How Autonomous AI Agents Will Really Redefine Banking Growth")が、自社がすでに何らかの形でエージェンティックAIを利用していると回答しています。[Gartnerは ⧉](https://www.thenews.com.pk/latest/1385186-why-british-banks-push-for-agentic-ai-is-worrying-uk-regulators "Why British banks' push for agentic AI is worrying UK regulators")、2026年末までに全金融サービス企業の約40%が何らかの形でAIエージェントを運用すると予測しています。金融サービスのAI支出は2028年までに670億ドルに達する見通しです（IDC）。McKinseyは、エージェンティックAIによって銀行のリレーションシップ・マネージャーが週10〜12時間を取り戻せると推定しています。

実行面の状況はそれほど芳しくありません。[KPMGの報告 ⧉](https://neurons-lab.com/article/agentic-ai-in-financial-services-2026/ "Agentic AI in Financial Services: A Research Roundup for 2026")によると、企業の99%が自律型エージェントを本番環境に導入する計画を持っていますが、**実際に導入したのは11%にすぎません**。EYによれば、AIエージェントの利用を開始したリーダーは34%で、完全に導入したのは14%にとどまります。Forresterは、**組織の57%がエージェンティックAIを活用するための社内能力が不足していると考えている**ことを明らかにしています。意図と実行の間のこのギャップは、マーケティング上の作り話ではありません。まだ手つかずのエンジニアリング、ガバナンス、組織文化の取り組みを如実に反映したものです。

英国の金融行為監督機構（FCA）は、導入のスピードがガバナンスの成熟度を上回っていることへの[懸念を公に表明しています ⧉](https://www.thenews.com.pk/latest/1385186-why-british-banks-push-for-agentic-ai-is-worrying-uk-regulators "Why British banks' push for agentic AI is worrying UK regulators")。FCAの最高データ責任者Jessica Rasuは、この緊張関係を短期的なリテール消費者リスクとして位置づけています。McKinseyはこれとは別に、[ビジネスモデルを適応させられない銀行は ⧉](https://www.unboxfuture.com/2026/05/the-autonomous-banker-how-ai-agents.html "The Autonomous Banker")、**2030年までに世界で最大1,700億ドルの利益**を失うおそれがあると警告しています。この2つの見解は同時に正しいものです。問題は動くべきかどうかではなく、金融サービス規制が常に求めてきた、そしてエージェント型システムによってより厳しくなる運用とガバナンスの健全性を保ちながら、どう動くかです。

## 銀行が理解すべき3つのリスクベクトル

アーキテクチャの議論に入る前に、取締役会が注目すべき3つのリスクがあります。いずれもエージェント型システムに固有のもので、多くの銀行が想定しているよりも早く到来します。

### 1. 自律的な攻撃者

2026年の最も衝撃的な動きは、攻撃側でのエージェンティックAIの実用化です。2025年8月、Anthropicは[*バイブハッキング* ⧉](https://www.anthropic.com/news/detecting-countering-misuse-aug-2025 "Detecting and countering misuse of AI: August 2025")と呼ぶ種類の活動を公表しました。サイバー犯罪者がエージェンティックAIを使って高度な攻撃を大規模に行うもので、AIは偵察、認証情報の収集、ネットワークへの侵入、窃取データの分析にわたって組み込まれていました。[2025年11月 ⧉](https://www.anthropic.com/news/disrupting-AI-espionage "Disrupting the first reported AI-orchestrated cyber espionage campaign")には、Anthropicは中国の国家支援グループ（**GTG-1002**と命名）によるキャンペーンを阻止したことを公表しました。このグループはClaude Codeのインスタンスを乗っ取り、**防衛、エネルギー、テクノロジー分野の約30の標的**に対して自律的なスパイ活動を行っていました。AIは**戦術的作業の80〜90%**を担い、**毎秒数千件のリクエスト**という、人間のオペレーターには不可能な速度で動作していました。

2026年1月、SolanaベースのDeFiポートフォリオマネージャーであるStep Financeが侵害を受け、デバイスへの侵入が**2,700万〜3,000万ドルの損失**につながりました。同社のAIトレーディングエージェントが、人間の承認なしに大口の送金を実行する権限を持っていたためです。攻撃者は、正規のバグバウンティプログラムを実施していると偽り、AI自体をソーシャルエンジニアリングで欺きました。この[教訓 ⧉](https://beam.ai/agentic-insights/ai-agent-security-breaches-2026-lessons "5 Real AI Agent Security Breaches in 2026 and Their Lessons")は、AIが本質的に安全でないということではありません。**主張された権限を検証せずに受け入れるAIエージェントは、境界防御の弱点になる**ということです。

銀行が理解すべきなのは全体的な傾向です。Flashpointの2026年Global Threat Intelligence Reportは、2025年11月から12月にかけて[**AI関連の不正な議論が1,500%増加した** ⧉](https://www.hstoday.us/subject-matter-areas/cybersecurity/2026-global-threat-intelligence-report-highlights-rise-in-agentic-ai-cybercrime/ "2026 Global Threat Intelligence Report")ことを明らかにしました。攻撃者は、継続的な人間の監督なしにデータを収集し、インフラを切り替え、メッセージを調整し、失敗した試みから学習する自律システムを積極的に開発しています。JPMorganのJamie Dimonは、**この技術における初期の優位は防御側ではなく攻撃側にある**と[公に明言しています ⧉](https://www.cnbc.com/2026/05/08/anthropic-mythos-ai-cybersecurity-banks.html "Anthropic's Mythos set off a cybersecurity 'hysteria'")。その含意は不都合なものです。エージェント型の攻撃者に対して従来型のセキュリティ運用で臨む銀行は、構造的に、相手がコンピュータを与えられたチェスプレイヤーと同じ立場にあります。

### 2. コード品質の後退

第2のベクトルは内部にあり、より目立ちません。仕様の規律と厳格な検証がない場合、LLMが生成したコードは、人間が書いたコードよりも大幅に高い割合で欠陥を含んだまま出荷されます。Javaコードを生成する[5つの最先端LLMに対するSonarQubeの分析 ⧉](https://www.augmentcode.com/guides/what-is-spec-driven-development "What Is Spec-Driven Development? A Complete Guide")では、**Llama 3.2 90Bの出力で検出された脆弱性の70%以上がBLOCKER深刻度と評価され**、GPT-4oとOpenCoder-8Bの脆弱性の約3分の2が**BLOCKERまたはCRITICAL**と評価されました。Pearceら（IEEE S&P）は、**セキュリティ上重要な文脈でLLMが生成したプログラムの約40%に脆弱性が含まれていた**ことを示しました。Yanら（2025）は、その範囲を**各ベンチマークで9.8〜42.1%**としています。Fuらによる別の目録では、**3つのAIコード生成ツールにわたって43のCWE**が特定されています。

規制のない業界にとって、これは生産性に対する税のようなものです。しかし銀行にとっては、複利的に膨らむ規制上および運用上のリスクです。高い割合で脆弱性を含むコードが、決済、清算、顧客データを扱うシステムに出荷されることは、抽象的なコード品質の問題ではありません。それは、GTG-1002級の攻撃者が2027年に、そのコードを生み出したのと同じエージェンティックなツールを使って探ることになる攻撃面です。防御策はLLM生成コードを禁止することではなく（商業的に不可能です）、デプロイ前に欠陥が表面化するよう、検証と仕様のインフラでそれを囲むことです。**これこそが、本来はテクノロジー企業ではない企業のエンジニアリング組織で仕様駆動開発が急速に採用されている実務上の理由です**。

### 3. レガシーという足かせ

第3のベクトルは、銀行がすでに最もよく理解しているものであり、エージェンティックへの移行によって、より緊急であると同時に、より対処しやすいものとなりました。[Computer Weeklyの分析が指摘するように ⧉](https://www.computerweekly.com/opinion/AI-to-help-mainframes-remain-business-critical-in-2026 "AI to help mainframes remain business critical in 2026")、**Fortune 500企業の70%以上がいまもメインフレームに依存しており**、その多くは数十年にわたって絡み合ったCOBOLとRPG、そして独自のビジネスロジックの上に構築されています。金融サービスに限ると、レガシー技術が[**年間IT支出の70〜75%** ⧉](https://www.cio.com/article/4085184/using-ai-to-modernize-mainframes-turning-legacy-tech-into-a-strategic-advantage.html "Using AI to modernize mainframes")を占めています。2026年の業界分析で引用されたCIO調査では、**銀行の63%がいまも2000年以前に書かれたコードに依存しており**、75%以上が**それを保守するスキルを持つ社内人材は1〜2人しかいない**と回答しました。

2026年2月に変わったのは、レガシーのモダナイゼーションに使える信頼性の高いエージェンティックなツールが登場したことです。Claude Codeが、人間のアナリストなら洗い出しに数か月かかる[COBOLの依存関係をマッピングし、ワークフローを文書化し、リスクを特定できる ⧉](https://www.cnbc.com/2026/02/23/ibm-is-the-latest-ai-casualty-shares-are-tanking-on-anthropic-cobol-threat.html "IBM shares tank on Anthropic COBOL threat")というAnthropicの発表は、Microsoft（GitHub Copilot for COBOL、Watsonx Code Assistant）やAWS（エージェンティックAIを用いたMainframe Modernization）の同様の機能と相まって、モダナイゼーションのコスト曲線を大きく圧縮しました。IBMの株価の反応（発表当日に**13%下落**）は、洗練されてはいないものの正確な市場のシグナルでした。現在、AIは企業のモダナイゼーション投資の約3分の1を占め、企業の75%以上がモダナイゼーション戦略にAIを活用しています。レガシーという足かせは、初めて、世代をまたぐ課題ではなく、対処可能なエンジニアリングの課題となりました。

## なぜバイブコーディングは銀行業の標準になりえないのか

短いプロンプトを出し、出力を観察し、反復するというバイブコーディングが、なぜ規制下のシステム環境で標準のワークフローとして失敗するのかを正確に理解しておく価値があります。失敗の形は、LLMがときどき幻覚を起こすという明白なものではありません。失敗は構造的なもので、4つの箇所に同時に現れます。

1つ目は**共通の規約の欠如**です。複数のエンジニアがチャットのプロンプトで作業すると、1四半期のうちに、同じコードベースの中に同じことを行う5通りの方法が生まれます。規制のない環境では、これは技術的負債です。規制下の環境では、検査を受けたときに破綻する箇所になります。

2つ目は**コンテキストの劣化**です。AIエージェントはステートレスです。大規模なプロジェクトでは会話がコンテキストウィンドウを超え、以前のアーキテクチャ上の判断の根拠は消えてしまいます。同じエージェントが2週間後、新しいチャットで逆の判断を下すこともあります。最初の判断の根拠を保持するものが何もないからです。規制当局向けに監査証跡を必要とするシステムにとって、これは構造的に両立しません。

3つ目は**目に見えない欠陥の蓄積**です。前述のPearce、Yan、SonarQubeの調査結果は、例外的なケースではありません。仕様の規律と厳格なテストがない場合に、LLMが脆弱なコードを生成する基準的な割合です。本番環境でバイブコーディングのワークフローを運用している銀行は、何が出荷されたかを把握する可視性を持たないまま、同じ割合でこうした欠陥を蓄積していきます。

4つ目は**規制上のトレーサビリティの問題**です。EU AI法第12条は、高リスクAIシステムの入力と出力の自動記録を求めています。SR 11-7は、モデルオーナーとバリデーターの役割の文書化、モデル更新の変更管理、AIモデルリスクに関する取締役会への報告を求めています。DORAは、文書化された証拠を伴う包括的なICTリスク管理を求めています。主な成果物が誰も保存しないチャット履歴であるようなワークフローでは、これらの義務のいずれも満たすことはできません。

結論は、LLMが銀行業に適さないということではありません。結論は、LLMを取り巻くワークフローが、仕様、監査証跡、検証ゲートを後付けではなく第一級の成果物として生み出さなければならないということです。これが、運用面から見た仕様駆動開発の姿です。

## 規制下のシステム環境における仕様駆動開発

仕様駆動開発（SDD）は作業の順序を逆転させます。いきなり実装に取りかかってエージェントと反復するのではなく、チームはまず仕様を作成します。アーキテクチャ上の判断、要件、インターフェース契約、成功基準、セキュリティ上の制約です。そしてエージェントは、その仕様を満たすコードを生成します。検証は構造化されています。仕様は出力が何をしなければならないかを定義し、別のプロセス（テスト生成、コードレビュー、該当する場合は形式検証）がそれが実現されたかどうかを確認します。

実用的なツールは2025年後半から2026年初頭にかけて整理統合されました。[GitHubのSpec Kit ⧉](https://www.cgi.com/en/blog/artificial-intelligence/spec-driven-development "Spec-driven development: From vibe coding to intent engineering")（2025年後半リリース）は、コード生成の前に意図を形式化します。AWSは仕様優先のワークフローをKiro IDEに直接組み込んでいます。JetBrainsとCursorは、AIとのやり取りを構造化するプランニングモードを導入しました。BMAD（Breakthrough Method for Agile AI-Driven Development）のようなフレームワークはさらに踏み込み、SDLC全体でアナリスト、アーキテクト、開発者、QAの役割を模した専門AIエージェントのチームを用います。2026年2月のarXiv論文で形式化されたConstitutional SDDは、CWE脆弱性のマッピングを伴う明示的なセキュリティ制約を仕様そのものに組み込みます。

銀行にとって重要なのは、Augment Codeの分析が**仕様アンカー型開発**と呼ぶ変種です。仕様が最初に来て、AIはそれに制約されたコードを生成し、生成とマージの間には追加のガバナンス層（基本原則（コンスティテューション）による制約、監督チェックポイント、人間による承認ゲート）が置かれます。これは、EU AI法第12条が想定する監査証跡、SR 11-7が求める文書化されたバリデーターの役割、そしてDORAが要求する変更管理の規律を生み出す唯一の変種です。

必要な投資は現実的なものですが、対処可能でもあります。これをうまく進めている組織では、エンジニアの日常業務が文字の入力から2つの成果物の作成へと移っています。エージェントが満たすべき仕様と、出力が通過しなければならない検証ハーネスです。エンジニアにかかる認知的負荷は、ある面では高く（意図の明確さがこれまで以上に重要です）、別の面では低くなっています（定型コードを書く機械的な作業はなくなりました）。この移行をまだ果たしていない組織は、LLMが速くタイプする存在にすぎないモードで依然として動いています。規制下のシステム環境では、その立場で今後12か月を乗り切ることはできません。

## 現在適用される規制の枠組み

2026年の銀行業におけるAIをめぐる規制の範囲は、もはやチェックリストではありません。互いに重なり合う義務の積み重ねであり、まとめて検討する必要があります。最も重大な日付は**2026年8月2日**で、この日にEU AI法の[高リスクシステムに関する義務が全面的に適用されます ⧉](https://web.archive.org/web/20260218204305/https://ai2.work/economics/eu-ai-act-high-risk-rules-hit-august-2026-your-compliance-countdown/ "EU AI Act High-Risk Rules Hit August 2026")。附属書IIIは、信用スコアリング、信用力評価、生命保険と健康保険におけるリスク評価、個人の財務状況の評価または分類を、明示的に高リスクに分類しています。この分類から生じる義務には、適合性評価、品質管理システム、リスク管理フレームワーク、技術文書、EUデータベースへの登録、堅牢なデータガバナンス、人間による監督、サイバーセキュリティ保護が含まれます。高リスクに関する義務への違反に対する罰金は、**3,500万ユーロまたは全世界年間売上高の7%**のいずれか高い方に達します。

AI法と並んで、次のものがあります。

- **DORA**（デジタル・オペレーショナル・レジリエンス法）は2025年1月から施行されており、重要な金融機能に使われるAIシステムを明示的に対象とする22のICTリスク管理義務を定めています。ICTリスク管理、第三者の監督、インシデント報告、オペレーショナル・レジリエンスのテストは、他のICT資産と同様にAIコンポーネントにも適用されます。
- **SR 11-7**は、2011年に作成された連邦準備制度とOCCのモデルリスク管理ガイダンスで、[規制当局の実務において ⧉](https://web.archive.org/web/20260208023003/https://www.federalreserve.gov/supervisionreg/srletters/sr1107.htm "Federal Reserve SR 11-7 Guidance on Model Risk Management")LLMとエージェント型システムにも適用範囲が拡大されています。FFIECの検査には現在、AIガバナンスが明示的に含まれています。求めに応じてAIモデルの一覧とリスク評価を提出できない組織は、すでに指摘事項を受けています。
- **NIST AI RMF**（1.0、2023年1月）は米国では任意ですが、連邦規制当局から基準として参照されています。その4つの機能（Govern、Map、Measure、Manage）は、EU AI法の構造的な要件ときれいに対応しています。
- **ISO/IEC 42001**（2023年12月発行）は、初の認証可能なAIマネジメントシステム規格で、情報セキュリティのISO/IEC 27001と同様の構成をとっています。調達要件で参照され始めたことにより、42001認証の需要は2026年第1四半期にかけて急増しました。
- **英国のSM&CRとConsumer Duty**：上級管理者・認証制度（SM&CR）は現在、高リスクAIシステムごとに名指しの説明責任者を求めています。Consumer Dutyは、[最近のFCAガイダンス ⧉](https://www.finextra.com/blogposting/31653/the-eu-ai-acts-august-2026-deadline-what-financial-services-firms-must-do-now "The EU AI Act's August 2026 Deadline: What Financial Services Firms Must Do Now")によって、AIの影響を受けたリテール顧客の成果にも適用範囲が拡大されています。
- **G7のポスト量子ロードマップ**（2026年1月）、NCSCの3段階移行フレームワーク、BISのProject Leapの調査結果も、この枠組みと並んで存在します。重要なのはその交点です。ポスト量子への移行を乗り切れない暗号基盤の上で学習または運用されるAIシステムは、その監査証跡と完全性の主張の有効期間が10年に満たないAIシステムです。エージェンティック・エンジニアリングをめぐる議論とポスト量子暗号をめぐる議論は、ますます同じ議論になりつつあります。（暗号の側面についての詳細は、[企業財務におけるポスト量子移行に関する2026年5月の記事](https://sebastienrousseau.com/2026-05-14-securing-the-ledger-post-quantum-migration-corporate-finance/index.html "Securing the Ledger: A Board-Level Guide to Post-Quantum Migration")をご覧ください。）

## AI支援開発の3つのモードの比較

| 観点 | バイブコーディング | 仕様駆動開発 | エージェンティック・エンジニアリング |
|---|---|---|---|
| 主な入力 | 短いプロンプト | 形式的な仕様 | 仕様＋エージェントの統括計画 |
| エンジニアの役割 | プロンプトの反復者 | 仕様の作成者 | 統括者かつ検証者 |
| 出力の規律 | 直接的なコード生成 | 仕様に制約されたコード | コード、テスト、ドキュメントを生み出すマルチエージェントのワークフロー |
| 監査証跡 | チャット履歴（保存されない） | 仕様＋生成コード＋テスト | 仕様＋エージェントのトレース＋検証成果物 |
| 欠陥率（LLMのみ） | 脆弱性率10〜40%（文献上の基準値） | 仕様の制約により大幅に低減 | 検証ゲートにより最も低い |
| 規制上のトレーサビリティ | 高リスクAIには不十分 | EU AI法第12条に適合 | 第12条、SR 11-7、DORAを前提に設計 |
| 銀行業に適しているか | 本番環境には不適 | 適している（ガバナンスを伴えば） | 適している（成熟したガバナンスを伴えば） |
| 能力の上限 | 単発のプロンプトに制約される | 仕様の品質に制約される | 統括の品質に制約される |

*出典：Karpathyの論評（2026年）、[Augment CodeのSDD分析 ⧉](https://www.augmentcode.com/guides/what-is-spec-driven-development "What Is Spec-Driven Development")、[CGIの仕様駆動開発分析 ⧉](https://www.cgi.com/en/blog/artificial-intelligence/spec-driven-development "Spec-driven development：CGI")、およびLLMによるコード生成の脆弱性率に関する学術文献（Pearceら、Yanら、Fuら、2023〜2025年）を総合したもの。*

## エージェンティック・バンクの構築：アーキテクチャの視点

経営陣が明確に自ら担うべきなのは、これらのワークフローの背後にある戦略的な立ち位置です。銀行業におけるエージェンティック・エンジニアリングは、開発者の生産性向上施策ではありません。エンドツーエンドの顧客ジャーニー、取引ライフサイクル全体、そして両者の土台となる暗号基盤と監査基盤に関わる組織的な能力です。この能力のうち、経営陣が直接注意を払うべき4つの層を上から順に示します。

> **レイヤー4：エージェント・コントロールプレーン**
> ガバナンス、監査、キルスイッチ、振る舞いの異常検知、人間によるオーバーライド。エージェントの種類ごとのHITLとHOTLの監督構成。
>
> **レイヤー3：エージェンティック・ワークフロー**
> 顧客ジャーニー、社内業務、開発パイプライン。高リスクのフローは標準で仕様駆動。
>
> **レイヤー2：データ＆モデル層**
> AIBOM（AI部品表）、モデルレジストリ、検索基盤、プロンプトテンプレートのバージョン管理、ファインチューニングの系譜。
>
> **レイヤー1：量子安全な基盤**
> ML-KEM、ML-DSA、ハイブリッドPKI、暗号アジリティ。上位のすべての層の完全性の主張が依拠する基盤。

**レイヤー1：量子安全な基盤。**この上のすべての層は、暗号基盤の完全性を前提としています。G7のロードマップ、NCSCの3段階計画、BISのProject Leapがいずれも公表されている今、これはもはやニッチな関心事ではありません。監査証跡が従来のECDSAで署名されている、あるいは鍵確立がRSAやECDHに依存しているエージェント型システムは、その暗号とともに完全性の主張も失効することになります。これを正しく進める組織は、ポスト量子の作業を前倒しし、ML-KEM、ML-DSA、ハイブリッドPKIを、上位のすべての層の監査と完全性の保証を支える基盤として扱います。

**レイヤー2：データとモデルの層。**ここにAI部品表（AIBOM）が置かれます。ポスト量子移行の計画で使われる暗号部品表と同様に、AIBOMは、組織が運用するすべてのモデル、データセット、プロンプトテンプレート、検索インデックス、ファインチューニング、第三者のAI依存関係の一覧です。これは、EU AI法第49条が事実上求める成果物であり、SR 11-7の検査がいまや要求する一覧であり、信頼に足るガバナンス態勢の基盤です。ほとんどの組織はこれを持っていません。8月までに必要になります。

**レイヤー3：エージェンティック・ワークフロー。**これは多くの組織が現在構築している層であり、レイヤー1、2、4への十分な注意を欠いていることも少なくありません。ワークフロー自体は、社内向け（コード生成、規制文書の起草、カスタマーサービスの振り分け）から、顧客向け（リレーションシップ・マネージャーのコパイロット、オンボーディング、KYCの統括、取引モニタリング、為替の最適化）、さらに完全自律型（トレジャリー業務、規制当局の許容範囲内での一部のトレーディング機能とリスク管理機能）まで多岐にわたります。この層における戦略的な規律は、これをアプリケーション開発ではなくシステムエンジニアリングとして扱うことです。統括のパターン、エスカレーションのルール、Human-in-the-Loopのゲート、監査ログの出力は、第一級の設計上の関心事です。

**レイヤー4：エージェント・コントロールプレーン。**これはDeloitteが[「エージェント・コントロールルーム」と表現したもの ⧉](https://neurons-lab.com/article/agentic-ai-in-financial-services-2026/ "Agentic AI in Financial Services: A Research Roundup for 2026")です。本番環境のすべてのエージェントを取り巻く、リアルタイムの監査、アクションの記録、振る舞いの異常検知、キルスイッチ、人間によるオーバーライドのインフラです。Step Financeの損失は、技術的にはAIの失敗ではありませんでした。コントロールプレーンの失敗でした。エージェントは持つべきでない権限を持っており、停止を引き起こすべき振る舞いの異常が停止を引き起こしませんでした。エージェントの展開を拡大する前に、まずコントロールプレーンを構築する組織こそが、2027年にStep Finance級のインシデントに見舞われずに済む組織です。

経営陣にとって意味のある比較は、「競合他社よりも多くのAIを導入しているか」ではありません。組織が4つの層すべてを自ら担っているのか、それとも1つ以上の層が、EU AI法第13条の文書化要件を満たす契約上の能力を持たないベンダーに、知らぬ間に委ねられているのかです。後者は、規制当局がその問いを持ち出すまでは問題がないように見える立場です。

## 実務における人間の監督：HITLとHOTL

2026年に規制当局が最も注目している、レイヤー4内の1つの区別は、2つの監督モデルの違いです。どちらも人間による監督の形態ですが、レイテンシ、規模、そして規制当局がエージェントの振る舞いについて認める前提が異なります。

**Human-in-the-Loop（HITL）**は、エージェントが人間の明示的な承認なしには重大な行動を実行できないモデルです。エージェントは判断を準備して提示し、承認を待ちます。口座を閉鎖対象としてフラグを立てるものの、コンプライアンス担当者の承認なしには閉鎖できないKYC是正エージェントはHITLです。トレードオフは運用面にあります。HITLはより安全で、第14条に関する明確な監査証跡を生み出しますが、大量かつ低レイテンシのワークフローには拡張できません。

**Human-on-the-Loop（HOTL）**は、エージェントが定められたパラメータの範囲内で自律的に実行し、人間がリアルタイムでテレメトリを監視して、いつでもエージェントを停止する権限を保持するモデルです。特定のリスクパターンに合致する取引を自動的にブロックするリアルタイムの不正スクリーニング・エージェントで、人間の運用チームがアラートの量を監視し、異常があれば介入するものはHOTLです。トレードオフは逆になります。HOTLは拡張可能ですが、エージェントのパラメータが正しく設定されていること、そして被害が積み重なる前に逸脱を捉える振る舞いの異常検知に依存します。

EU AI法第14条は、HITLとHOTLのどちらかを規定してはいません。人間による監督が**実質的**であることを求めています。実務上の意味は、銀行が運用するすべての高リスクのエージェントについて、どちらのモデルを適用するのか、その理由、そしてエージェントが定められたパラメータの範囲外の状況に遭遇したときのエスカレーション経路について、明示的で文書化された立場が必要だということです。2025年にパイロットを運用していた銀行の多くには、この文書がありませんでした。2026年8月までに本番のエージェントを運用する銀行の多くには、これが必要になります。

判断の基準は複雑ではありません。自然人に対する与信拒否、口座閉鎖、高額送金の承認、規制当局への届出の提出など、重大で件数が少なく取り消しのできない行動には、HITLが正当化しやすい標準です。取引モニタリングのアラート、文書の分類、定型的なカスタマーサービスの振り分けなど、大量で取り消し可能かつパラメータで制約された行動には、振る舞いの異常検知とキルスイッチのインフラが成熟していることを条件に、HOTLが適しています。すべてのワークフローをHITLとして扱う銀行は、エージェント型システムの運用上のレバレッジを得られません。すべてのワークフローをHOTLとして扱う銀行は、いずれStep Financeのような事態を迎えるでしょう。

## 購入か構築か：第三者エージェントの問題

多くの銀行に忍び寄っている2026年の現実は、銀行がエージェンティックな能力を主に*構築*するのではなく、*購入*するということです。2026年2月にローンチされたOracleのエージェンティック・バンキング・プラットフォーム、IBMのWatsonx、MicrosoftのCopilotスイート、AWS Bedrock Agents、Salesforce Agentforce、ServiceNowのNowAssist、そしてフィンテック専門のエージェントベンダーの波といったベンダーの動きは、銀行内部のエンジニアリングよりも速く進んでいます。戦略的な帰結として、**2027年に銀行内で稼働するエージェントの大半は、他者が書いたものになります**。ガバナンス上の問いはもはや「自社のエージェントを信頼できるか」ではなく、「調達したエージェントを信頼できるか、そして信頼できることを規制当局に証明できるか」です。

これはDORAのもとで最も大きく、かつ過小評価されている課題です。同規則の第28〜30条は、ICT第三者リスク管理を積極的な監督領域としており、契約条項、継続的なモニタリング、集中リスクの評価、出口戦略を対象とする明示的な要件を定めています。欧州監督機関は重要なICT第三者プロバイダーの登録簿を管理し、そのように指定された事業者に対して直接的な監督権限を持っています。新たな運用上の現実は、2026年のAIベンダー、すなわち最先端モデルのプロバイダー、エージェントプラットフォームのベンダー、AI対応のSaaSが、ますますDORAが対象として想定したICT第三者になりつつあるということです。

購入する側の銀行には、3つの実務上の規律が当てはまります。

**ベンダーにAIBOMを要求すること。**高リスクのワークフローで使用するために調達するエージェント製品には、基盤となるモデル、学習データの出所と限界、適用されたファインチューニング、アクセスする検索インデックス、プロンプトテンプレートのバージョン、下流のエージェントコンポーネントへの依存関係の連鎖を網羅した、文書化された部品表が付属していなければなりません。これは、銀行がEU AI法の第13条の文書化要件を満たすために必要となる成果物です。提供を契約上約束していないベンダーから、銀行が後からそれを作り出すことはできません。

**パンフレットではなくブラックボックスをテストすること。**ベンダー調達の評価は、従来、機能比較と導入顧客へのインタビューが中心でした。エージェント型システムでは、それでは不十分です。組織は、想定する本番展開に類似した条件のもとでエージェントの振る舞いをテストしなければなりません。これには、プロンプトインジェクションに対する敵対的な検証、ソーシャルエンジニアリングへの耐性（Step Financeの攻撃経路）、データ分布の変化に伴う逸脱、キルスイッチとオーバーライド経路のレイテンシと障害モードが含まれます。現在のベンダー契約の多くは、個別の交渉なしにはこの深さのテストを認めていません。その交渉は、契約締結後ではなく締結前に行う必要があります。

**第13条の条件で契約を再交渉すること。**既存のAIベンダー契約の多くには、EU AI法とDORAが合わせて求める文書化、監査権、モデル変更の通知、インシデント報告、再委託先の開示に関する要件がまったく含まれていません。[英国企業に関するRegulativの分析 ⧉](https://www.finextra.com/blogposting/31653/the-eu-ai-acts-august-2026-deadline-what-financial-services-firms-must-do-now "EU AI Act's August 2026 Deadline")は、この点を明確に指摘しています。ベンダー契約の法的レビューには数週間かかり、多くの組織は、ベンダーが開示を契約上一度も義務づけられたことのないモデルについて、第13条を満たすことができません。規制上の義務はベンダーではなく導入者が負います。調達チームはそのことを、規制当局からの照会の後ではなく、次の更新サイクルの前に知っておく必要があります。

取締役会向けにまとめると、ベンダーとの関係は調達からリスク移転へと移りましたが、実際にはリスクは移転しません。銀行は導入者であり続けます。銀行は責任を負い続けます。銀行には、その責任を単なる形式的なものではなく、対処可能なものにする契約上の手段とテストの規律が必要です。

## 銀行の種類ごとの意味

適切な対応はさまざまです。以下のパターンは大まかな区分であり、処方箋ではありません。

### ティア1のユニバーサルバンク

1兆ドル超のバランスシートとグローバルな拠点を持つ組織は、最もリスクにさらされている（規制の範囲が最も広く、レガシー資産が最も大きく、自律的な攻撃者にとって最も価値の高い標的である）と同時に、最も資源に恵まれています。戦略上の優先事項は、まずコントロールプレーン（上記アーキテクチャのレイヤー4）を構築し、エージェントの展開をさらに拡大する前に、社内のエンジニアリング部門に仕様駆動開発の規律を導入することです。これを正しく行うことによる競争上の効果は大きく、誤った場合の帰結は、EU AI法のもとでの罰金リスクとGTG-1002級の脅威パターンに対する運用上のリスクを考えると、存亡に関わります。

### 中堅銀行と地方銀行

ティア2の銀行にとっての競争上の問いは、ティア1よりも切実です。同じ規制の範囲に同じガバナンス予算なしで、同じ攻撃面に同じ防御資源なしで直面し、さらに顧客層はますますAIネイティブなフィンテックと比較するようになっています。実務的な答えは、厳選した少数のベンダー（第13条の文書化要件を満たす契約を結んだもの）に徹底して標準化すること、独自のプラットフォームエンジニアリングではなく仕様駆動開発の規律に投資すること、そして20年にわたって戦略上の足かせとなってきたCOBOLのモダナイゼーションの期間をエージェンティックなツールで圧縮することです。ここで早く動く組織は、一世代ぶりに、ティア1の銀行との技術格差を大きく縮めることになるでしょう。

### フィンテック、PSP、暗号資産関連の機関

フィンテックと決済機関のセグメントは逆の問題を抱えています。機動性は高い一方でガバナンスは同業の銀行より低いことが多く、EU AI法の罰金リスクは、中規模のフィンテックにとっては存亡に関わる可能性があります。戦略的な規律は、AIガバナンスをコンプライアンス上の上乗せではなく、製品の準備完了を判断するゲートとして扱うことです。規制の圧力を受けてから後付けするのではなく、最初からAIBOM、監査基盤、仕様駆動のワークフローをエンジニアリング文化に組み込むのです。決済インフラが[2026年11月のSWIFT CBPR+構造化住所の期限](https://sebastienrousseau.com/2026-05-12-iso-20022-pacs008-structured-address-deadline/index.html "The November 2026 pacs.008 Structured-Address Deadline")に関わる組織にとって、エージェンティック・エンジニアリングへの投資は、構造化住所の是正作業を工業化するための自然な手段でもあります。検証ルール、データ品質の徹底、CIパイプラインへの統合は、まさに仕様駆動のワークフローによって対処可能になるパターンです。

### 社内エンジニアリング部門

本稿を読むエンジニアや研究者にとって重要なのは、日々の作業の規律です。仕事の重心を、文字の入力から仕様と検証ハーネスの作成へと移してください。エージェントのトレース、中間計画、承認ゲートを、バージョン管理における第一級の成果物として扱ってください。仕様を永続的な成果物とし、生成されたコードを使い捨てのものとするツール（Spec Kit、Kiro、Cursorのプランモード、プロジェクトレベルのスキルファイルを用いたClaude Code）に投資してください。作業スタイルの変化は現実のものです。職業上の見返りは、最先端で採用されつつある規律が、規制当局の精査にも耐える規律でもあるということです。

## 2026年8月までの12週間の行動計画

今からEU AI法の適用開始日までの間にエージェンティック・エンジニアリングのプログラムを推進する経営スポンサーにとって、作業は12週間の工程に凝縮されます。以下の計画は網羅的なものではありません。信頼に足るプログラムが2026年8月2日までに完了しているべきだと取締役会が期待する、最低限の内容です。

**第1〜2週：AIBOMを作成する。**本番稼働中または開発中のすべてのAIシステム、モデル、データセット、プロンプトテンプレート、検索インデックス、ファインチューニング、第三者のAI依存関係について、一元的な一覧を立ち上げます。各項目をEU AI法の附属書IIIの分類に対応づけます。成果物は、CRO、CCO、CISO、CTOのそれぞれが照会できる唯一の信頼できる情報源です。

**第3〜4週：システムごとに監督モデルを分類する。**すべての高リスクかつ重大なエージェントについて、監督モデルがHITLかHOTLか、その根拠、エスカレーション経路、そしてSM&CR（英国）または同等の各国制度のもとで説明責任を負う人物の名前を明示的に文書化します。答えが不明確な場合は、分析が完了するまでHITLを標準とします。

**第5〜6週：エージェント・コントロールプレーンを構築または強化する。**リアルタイムのアクション記録、振る舞いの異常検知、キルスイッチとオーバーライドの経路を、本番のすべてのエージェントで稼働させます。あるシステムにコントロールプレーンがまだ存在しない場合、そのシステムはコントロールプレーンが整うまで限定展開の状態に置かれます。

**第7〜8週：ベンダー契約のレビュー。**法務部門と調達部門が、有効なすべてのAIベンダー契約について、第13条の文書化に関する権利、モデル変更の通知、インシデント報告、監査権、再委託先の開示を確認します。成果物は段階分けされた一覧です。準拠、是正が必要、置き換えが必要の3つです。置き換えの判断は、年内に完了させる可能性を残すため、今すぐ始める必要があります。

**第9〜10週：適合性評価の予行演習。**附属書IIIに該当する各高リスクシステムについて、翌週に認証機関が来るものとして適合性評価のワークフローを完了させます。これにより、書類上は些細に見えても検査では運用上深刻となるギャップが浮かび上がります。修正できるものは修正し、残るものは文書化します。

**第11〜12週：切り替え前の検証と取締役会の承認。**AIBOM、HITL/HOTLの分類、コントロールプレーンの証拠、ベンダーの是正状況、適合性評価の結果を最終確認します。名指しの上級管理者の説明責任を確認します。取締役会でその立場を議事録に記録します。枠組みが事前通知を想定している場合は、規制当局に通知します。

この12週間の工程を完了した組織が、エージェンティック・エンジニアリングを解決したことにはなりません。信頼に足るプログラムに必要な最低ラインを確立したことになります。本稿の公開時点でまだ着手していない組織は、RegulativがSWIFT側で同じ指摘をしたように、特別に怠慢なわけではありません。彼らは多数派です。すべてのCCO、CRO、CTOが今後2週間で答えるべき問いは、自社が5月に行動するのか、それとも7月に慌てて対応するのかです。

## 結論

この6か月で業界全体に明確になった厳しい見方は、企業規模で運用する旧来のやり方が、新しい技術ではなく新しい働き方によって追い越されつつあるということです。エージェンティックなツールは、ときに本番環境で、ときにインシデント報告の中で、何年も静かに積み重なってきたレガシー資産の欠陥とギャップを明らかにしました。同じツールは、以前なら国家レベルの後ろ盾を必要とした資源を悪意ある攻撃者に与えました。そして同じツールは、社内で規律をもって使えば、組織がレガシーのギャップを埋め、2026年8月の規制期限を満たし、顧客の期待と競争環境がいま求める運用のテンポに到達するための、最も信頼できる道筋です。

この立ち位置を社内で担う組織、つまりエージェンティック・エンジニアリングを、ベンダーから調達する生産性の上乗せではなく、銀行の構造的な能力として扱う組織は、今後2年間で優位を積み重ねていくでしょう。そうしない組織は、今後2年間、インシデント報告や規制当局の指摘事項の中で、本来何を構築すべきだったかを知ることになるでしょう。この2つの結果のどちらを選ぶかは、2028年の技術的な判断ではなく、2026年の取締役会レベルの判断です。

本サイトのこれまでの関連記事として、[量子のしきい値に関する2026年4月の記事](https://sebastienrousseau.com/2026-04-11-quantum-thresholds-are-moving-again/index.html "Quantum Thresholds Are Moving Again")では上記アーキテクチャのレイヤー1を支えるハードウェアの軌跡を、[企業財務のためのポスト量子移行に関する2026年5月の記事](https://sebastienrousseau.com/2026-05-14-securing-the-ledger-post-quantum-migration-corporate-finance/index.html "Securing the Ledger")では暗号基盤を詳しく、[pacs.008の構造化住所の期限に関する2026年5月の分析](https://sebastienrousseau.com/2026-05-12-iso-20022-pacs008-structured-address-deadline/index.html "The November 2026 pacs.008 Structured-Address Deadline")では仕様駆動の検証によって対処可能になる規制とエンジニアリングの規律を取り上げました。また、[KyberLib、pain001、pacs008に関するRustのオープンソースの取り組み](https://github.com/sebastienrousseau "Sebastien Rousseau on GitHub")は、量子安全で、決済規制に準拠し、監査に対応した本番品質の基本部品を、エージェンティック・バンクを構築するエンジニアリングチームの手に届けるという、より広い取り組みの一部です。これらの記事のつながりは偶然ではありません。それは今後2年間に求められる仕事の形そのものです。

## よくある質問

**生成AI、エージェンティックAI、エージェンティック・エンジニアリングの違いは何ですか。**

生成AIはプロンプトに応じてコンテンツを生成するもので、受動的です。エージェンティックAIは、定められた目標を自律的に追求し、各ステップで人間のプロンプトを必要とせずに、多段階のワークフローにわたってデータにアクセスし、ツールを使い、行動を起こします。エージェンティック・エンジニアリングは、[Karpathyが2026年に採用した用語 ⧉](https://towardsdatascience.com/from-vibe-coding-to-spec-driven-development/ "From Vibe Coding to Spec-Driven Development")で、人間の監督のもとで詳細な仕様に基づいてエージェントを統括する作業の規律です。銀行業でこの区別が重要なのは、規制の範囲、脅威モデル、エンジニアリングの規律がカテゴリーごとに異なるからです。チャットインターフェースと完全自律型のトレーディング・エージェントは同じ規制区分にはなく、両者を同じものとして扱うと、両端でリスクが生じます。

**なぜEU AI法の2026年8月の期限は銀行にとってそれほど重大なのですか。**

AI法の附属書IIIは、銀行業の中核的なAIのユースケースのいくつかを明示的に高リスクに分類しています。自然人の信用力評価と信用スコアリング、生命保険と健康保険におけるリスク評価と価格設定、個人の財務状況の評価または分類です。2026年8月2日から、これらのシステムの導入者は、品質管理システム、リスク管理フレームワーク、技術文書、適合性評価、EUデータベースへの登録、堅牢なデータガバナンス、人間による監督、サイバーセキュリティ保護への準拠を示さなければなりません。第12条は入力と出力の自動記録を求めています。第14条は実質的な人間による監督（システムに応じてHITLまたはHOTL）を求めています。違反に対する罰金は3,500万ユーロまたは全世界年間売上高の7%に達します。これらの義務を満たすための作業は、文書作成ではなくエンジニアリングの作業であり、それこそが2026年第1四半期を通じて仕様駆動の規律が加速した実務上の理由です。

**HITLとHOTLの実務上の違いは何で、それぞれどのような場合に適用すべきですか。**

HITL（Human-in-the-Loop）とは、エージェントが人間の明示的な承認なしには重大な行動を実行できないことを意味します。HOTL（Human-on-the-Loop）とは、エージェントが定められたパラメータの範囲内で自律的に実行し、人間がテレメトリを監視して、いつでも停止する権限を保持することを意味します。EU AI法第14条は監督が実質的であることを求めていますが、どちらのモデルかは規定していません。判断の基準は、行動が重大で件数が少なく取り消しのできない場合（与信拒否、口座閉鎖、高額送金の承認、規制当局への届出の提出）にはHITLを、行動が大量で取り消し可能かつパラメータで制約されている場合（取引モニタリングのアラート、文書の分類、定型的なカスタマーサービスの振り分け）にはHOTLを適用することです。どちらも、キルスイッチとオーバーライドのインフラが稼働し、テストされていることが必要です。違いは、人間が実行の上流にいる（HITL）か、実行と並行している（HOTL）かです。

**当社のエージェントの大半はベンダーから調達します。自社で構築していないシステムについて、DORAとEU AI法をどのように満たせばよいですか。**

規制上の義務はベンダーではなく導入者が負います。実務的な答えは3つあります。第1に、契約前にベンダーに文書化されたAIBOMを要求することです。モデルの系譜、学習データの出所、ファインチューニング、プロンプトテンプレート、検索インデックス、依存関係の連鎖を含みます。第2に、プロンプトインジェクションに対する敵対的な検証やソーシャルエンジニアリングへの耐性を含め、本番に類似した条件のもとでエージェントの振る舞いをテストすることです。第3に、第13条の文書化に関する権利、モデル変更の通知、インシデント報告、監査権、再委託先の開示を含めるようベンダー契約を再交渉することです。既存の契約の多くには、これらのいずれも含まれていません。DORAの第28〜30条はICT第三者リスク管理を対象としており、欧州側の関連する規制上のよりどころです。米国側ではFFIECのガイダンスがこれに相当します。この作業は重要であり、先送りはできません。

**銀行はエージェント型の攻撃者を実際にどの程度懸念すべきですか。**

率直に言えば、この脅威は現実のものであり、これまでのサイバー脅威とは運用面で異なります。2025年11月にAnthropicが公表したGTG-1002は典型的な例です。国家支援のスパイ活動キャンペーンにおいて、エージェンティックAIが防衛、エネルギー、テクノロジー分野の約30の標的に対する戦術的作業の80〜90%を担い、毎秒数千件のリクエストで動作していました。2026年1月のStep Financeのインシデント、すなわち過剰な権限を与えられたAIトレーディング・エージェントによって生じた2,700万〜3,000万ドルの損失は、社内のAI導入がいかに攻撃面になりうるかを示す典型的な例です。Flashpointの2026年GTIRは、わずか1か月でAI関連の不正な議論が1,500%増加したことを確認しました。これらは仮定のシナリオではなく、2025〜2026年のインシデント報告の内容です。エージェント型の攻撃者に対して従来型の防御運用で臨む銀行は、構造的に非対称なリスクにさらされています。正しい対応は、攻撃側でのエージェンティックへの移行を遅らせることではなく、AIでAIに対抗する防御能力を構築することです。

**エージェンティックAIは単なる「ChatGPTにMCPサーバーを加えたもの」ですか。**

いいえ。そしてこれは、現在の市場で最も影響の大きい誤解の1つです。MCPサーバーで拡張したチャットインターフェースは、限られたセッションの中でデータを取得し、それに基づいて行動するための有用なパターンです。エージェンティック・エンジニアリングは組織の構造的な能力です。AIBOM、エージェント・コントロールプレーン、仕様駆動開発のパイプライン、監査基盤、量子安全な暗号基盤、エンドツーエンドの顧客ジャーニーにわたる統括のパターンがそれにあたります。これらはベンダーから購入する機能ではなく、組織として所有する立場です。この問いを調達の判断として扱う銀行は、検査で破綻する表面的な導入にとどまります。エンジニアリングとガバナンスの所有の問題として扱う銀行は、価値が積み重なる資産を手にします。

**今後12週間で銀行が行うべき最も重要なことは何ですか。**

順序立てて3つあります。第1に、AI部品表を作成することです。本番稼働中または開発中のすべてのAIシステム、モデル、データセット、プロンプトテンプレート、検索インデックス、第三者のAI依存関係の完全な一覧で、各項目をEU AI法の附属書IIIに照らして分類したものです。規制当局に求められたときにこれを提出できない組織が、指摘事項を受ける組織です。第2に、顧客に影響する判断を現在下している、または判断に実質的な影響を与えているすべてのAIシステムについて、エージェント・コントロールプレーンを構築することです。監査ログ、振る舞いの異常検知、人間によるオーバーライド、キルスイッチを、将来のロードマップ項目ではなく標準のインフラとして整えます。第3に、最も重要な作業、すなわち高リスクシステム、規制対象のワークフロー、レガシーのモダナイゼーションのパイプラインについて、社内のエンジニアリング文化をバイブコーディングから仕様駆動開発へと移行させることです。最初の2つはコンプライアンスの作業で、3つ目は競争力のための作業です。3つすべてを行う組織は、1つしか行わない、あるいはまったく行わない組織よりも、はるかに強い立場に立つでしょう。12週間の工程の全体は、上記の行動計画のセクションで示しています。

## 参考文献

- Sebastien Rousseau（2026年）。[Securing the Ledger: A Board-Level Guide to Post-Quantum Migration for Corporate Finance](https://sebastienrousseau.com/2026-05-14-securing-the-ledger-post-quantum-migration-corporate-finance/index.html "Securing the Ledger")。
- Sebastien Rousseau（2026年）。[The November 2026 pacs.008 Structured-Address Deadline: A Six-Month View](https://sebastienrousseau.com/2026-05-12-iso-20022-pacs008-structured-address-deadline/index.html "The November 2026 pacs.008 Structured-Address Deadline")。
- Sebastien Rousseau（2026年）。[Quantum Thresholds Are Moving Again](https://sebastienrousseau.com/2026-04-11-quantum-thresholds-are-moving-again/index.html "Quantum Thresholds Are Moving Again")。
- Sebastien Rousseau（2023年）。[CRYSTALS-Kyber: The Safeguarding Algorithm in a Quantum Age](https://sebastienrousseau.com/2023-11-19-crystals-kyber-the-safeguarding-algorithm-in-a-quantum-age/index.html "CRYSTALS-Kyber")。
- Mansurova, M.（2026年）。[From Vibe Coding to Spec-Driven Development ⧉](https://towardsdatascience.com/from-vibe-coding-to-spec-driven-development/ "From Vibe Coding to Spec-Driven Development")。Towards Data Science。
- CGI（2026年）。[Spec-driven development: From vibe coding to intent engineering ⧉](https://www.cgi.com/en/blog/artificial-intelligence/spec-driven-development "Spec-driven development：CGI")。CGI。
- Augment Code（2026年）。[What Is Spec-Driven Development? A Complete Guide ⧉](https://www.augmentcode.com/guides/what-is-spec-driven-development "What Is Spec-Driven Development")。Augment Code。
- BCMS（2026年）。[Spec-Driven Development: The Definitive 2026 Guide ⧉](https://thebcms.com/blog/spec-driven-development "Spec-Driven Development: The Definitive 2026 Guide")。BCMS。
- Deloitte（2026年）。[Managing the new wave of risks from AI agents in banking ⧉](https://www.deloitte.com/us/en/insights/industry/financial-services/agentic-ai-risks-banking.html "Managing the new wave of risks from AI agents in banking")。Deloitte Center for Financial Services。
- Anthropic（2025年）。[Detecting and countering misuse of AI: August 2025 ⧉](https://www.anthropic.com/news/detecting-countering-misuse-aug-2025 "Detecting and countering misuse of AI: August 2025")。Anthropic。
- Anthropic（2025年）。[Disrupting the first reported AI-orchestrated cyber espionage campaign ⧉](https://www.anthropic.com/news/disrupting-AI-espionage "Disrupting the first reported AI-orchestrated cyber espionage campaign")。Anthropic。
- Flashpoint（2026年）。[2026 Global Threat Intelligence Report ⧉](https://www.hstoday.us/subject-matter-areas/cybersecurity/2026-global-threat-intelligence-report-highlights-rise-in-agentic-ai-cybercrime/ "2026 Global Threat Intelligence Report")。HSToday / Flashpoint。
- Beam AI（2026年）。[5 Real AI Agent Security Breaches in 2026 and Their Lessons ⧉](https://beam.ai/agentic-insights/ai-agent-security-breaches-2026-lessons "5 Real AI Agent Security Breaches in 2026 and Their Lessons")。Beam。
- 米国議会調査局（Congressional Research Service）（2026年）。[Agentic Artificial Intelligence and Cyberattacks ⧉](https://www.congress.gov/crs-product/IF13151 "Agentic Artificial Intelligence and Cyberattacks")。Congress.gov。
- 欧州委員会（2024年）。人工知能に関する規則（EU）2024/1689（EU AI法）。
- Knowlee（2026年）。[EU AI Act for Financial Services: Annex III Obligations for Banks, Fintechs, and Insurers ⧉](https://www.knowlee.ai/blog/ai-act-financial-services-compliance "EU AI Act for Financial Services")。Knowlee。
- Regulativ（2026年）。[The EU AI Act's August 2026 Deadline: What Financial Services Firms Must Do Now ⧉](https://www.finextra.com/blogposting/31653/the-eu-ai-acts-august-2026-deadline-what-financial-services-firms-must-do-now "EU AI Act's August 2026 Deadline")。Finextra。
- AegisAI Compliance（2026年）。AI Governance for Banks: SR 11-7 & EU AI Act Compliance Guide。AegisAI。
- The Financial Brand（2026年）。[How Autonomous AI Agents Will Really Redefine Banking Growth ⧉](https://thefinancialbrand.com/news/artificial-intelligence-banking/autonomous-ai-agents-redefine-banking-growth-196646 "How Autonomous AI Agents Will Really Redefine Banking Growth")。The Financial Brand。
- UXDA（2026年）。[Could Agentic AI Banking Threaten Global Financial Services? ⧉](https://theuxda.com/blog/agentic-ai-banking-risk-next-financial-crisis-wont-be-human "Could Agentic AI Banking Threaten Global Financial Services?")。UXDA。
- Neurons Lab（2026年）。[Agentic AI in Financial Services: A Research Roundup for 2026 ⧉](https://neurons-lab.com/article/agentic-ai-in-financial-services-2026/ "Agentic AI in Financial Services: A Research Roundup for 2026")。Neurons Lab。
- Computer Weekly（2026年）。[AI to help mainframes remain business critical in 2026 ⧉](https://www.computerweekly.com/opinion/AI-to-help-mainframes-remain-business-critical-in-2026 "AI to help mainframes remain business critical in 2026")。Computer Weekly。
- The Financial Revolutionist（2026年）。[Legacy systems are putting banks at risk ⧉](https://thefr.com/news/legacy-core-systems-are-putting-banks-at-risk "Legacy systems are putting banks at risk")。The Financial Revolutionist。
- CIO Magazine（2025年）。[Using AI to modernize mainframes: Turning legacy tech into a strategic advantage ⧉](https://www.cio.com/article/4085184/using-ai-to-modernize-mainframes-turning-legacy-tech-into-a-strategic-advantage.html "Using AI to modernize mainframes")。CIO Magazine。
- Microsoft Azure（2025年）。[How We Use AI Agents for COBOL Migration and Mainframe Modernization ⧉](https://devblogs.microsoft.com/all-things-azure/how-we-use-ai-agents-for-cobol-migration-and-mainframe-modernization/ "AI Agents for COBOL Migration")。Microsoft DevBlogs。
- VentureBeat（2026年）。[Agentic coding at enterprise scale demands spec-driven development ⧉](https://venturebeat.com/orchestration/agentic-coding-at-enterprise-scale-demands-spec-driven-development "Agentic coding at enterprise scale demands spec-driven development")。VentureBeat。
- The News（パキスタン）（2026年）。[Why British banks' push for agentic AI is worrying UK regulators ⧉](https://www.thenews.com.pk/latest/1385186-why-british-banks-push-for-agentic-ai-is-worrying-uk-regulators "Why British banks' push for agentic AI is worrying UK regulators")。The News International。
- CNBC（2026年）。[Anthropic's Mythos set off a cybersecurity 'hysteria' ⧉](https://www.cnbc.com/2026/05/08/anthropic-mythos-ai-cybersecurity-banks.html "Anthropic's Mythos set off a cybersecurity hysteria")。CNBC。
