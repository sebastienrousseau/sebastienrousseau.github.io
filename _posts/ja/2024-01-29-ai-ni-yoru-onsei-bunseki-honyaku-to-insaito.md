---
title: "AI による音声分析、翻訳、インサイト"
subtitle: "リアルタイム音声テキスト変換と多言語インサイトのための AI"
description: "OpenAI Whisper、リアルタイム音声テキスト変換、多言語翻訳によるオーディオインサイトのための AI ソリューション。"
date: "January 29, 2024"
language: "ja-JP"
locale: "ja_JP"
banner: "https://cloudcdn.pro/stocks/images/markus-winkler-IrRbSND5EUc-unsplash.webp"
banner_alt: "波形を持つマイク"
keywords: "AI, 音声認識, 音声テキスト変換, Whisper, 翻訳, 多言語, オーディオインサイト"
last_reviewed: "2026-05-11"
---


> **エグゼクティブ・サマリー／主なポイント**
>
> - **Azure Batch Transcription API** は、最大 2.5 時間の音声ファイル（WAV/MP3/OGG/FLAC）を受け付け、それらを非同期で処理し、フレーズごとの`nBest`候補、信頼度スコア、`recognizedPhrases`JSON 配列を返します。 逆テキスト正規化（ITN）出力、およびオプションの話し手ダイアリゼーションを含む JSON 配列を返します。ストリーミング接続は不要です（Microsoft Azure、2024）。
> - **マイクロソフトのニューラル音響モデルは**、Switchboard会話ベンチマークにおいて、従来の隠れマルコフモデル（HMM）のベースラインと比較して単語誤り率（WER）を約50％低減し、同データセットにおいて約5.1％のWERを達成し、プロの文字起こし担当者と同等の精度に達しました（Xiong et al., Microsoft Research, 2016/2021年更新）。
> - **Azure Text Analytics**（現在はAzure AI Languageの一部となっています）は、Python SDKを使用した単一の`analyze_sentiment`または`begin_analyze_actions`呼び出しにより、キーフレーズの抽出、固有名詞認識（NER）、意見マイニングを伴う感情分析、および言語検出を通じて、文字起こしテキストを処理します。
> - **CherryPyは**、Webレイヤー（URLルーティング、マルチパートアップロードの処理、セッション管理、Jinja2テンプレートのレンダリング）を提供します。これらは、オーケストレーションのオーバーヘッドを伴わずに、単一の低コストVM上で実行可能な最小限のPythonプロセスで実現されています。
> - **Azure Translator NMT は**、ソース言語を自動検出し、文字起こしを 135 種類のターゲット言語のいずれかに翻訳します。これにより、同じパイプラインの実行内で、原文と翻訳文の両方に対して下流の NLP 分析を行うことが可能になります。

[**Audio Analyser ⧉**][00] は、3つの Azure Cognitive Services を単一のワークフローに統合するオープンソースの Python アプリケーションです。具体的には、音声認識（Batch Transcription）、自然言語処理（NLP）用の Azure AI Language（Text Analytics）、および多言語出力用の Azure Translator です。 WebインターフェースはCherryPyによって提供されており、結果はJSON、プレーンテキスト、またはローカルのSQLiteデータベースに保存することができます。

この記事では、各パイプライン段階の技術的アーキテクチャ、Azure API契約、およびCherryPyレイヤーにおける設計上の選択について解説します。

## オーディオアナライザーの仕組み：アーキテクチャの概要

このパイプラインには、5つの独立した段階があります：

1. **アップロード**：ユーザーはCherryPyのWebインターフェースを通じて音声ファイルを送信します。CherryPyはファイルを一時ディレクトリに保存し、ジョブIDを返します。
2. **文字起こし**：Audio Analyser は、ファイルを Azure Batch Transcription REST API に送信します。バッチ文字起こしは非同期処理であるため、アプリケーションは一定間隔でジョブステータスエンドポイントをポーリングし、`Succeeded`の状態になるのを待ってから処理を続行します。
3. **NLP**：生の文字起こしテキストをAzure AI Languageに渡し、キーフレーズの抽出、NER、感情分析、および言語検出を行います。
4. **翻訳**（任意）：対象言語が指定されている場合、文字起こしデータは Azure Translator に送信され、翻訳されたテキストに対して NLP 分析が再度実行されます。
5. **出力**：結果は、選択された出力形式（JSON、TXT、またはSQLite）で書き出され、CherryPyのWeb UIに表示されます。

Python標準ライブラリ以外の実行時依存関係は、`azure-cognitiveservices-speech`、`azure-ai-textanalytics`、`azure-ai-translation-text`、および`cherrypy`のみです。すべてのAzure認証情報は、環境変数から読み込まれます。

## Azure Cognitive Services：バッチ文字起こしエンジン

Azure Speech サービスのバッチ文字起こし API（`/speechtotext/v3.0/transcriptions`）は、Azure Blob Storage 内のオーディオファイルへの参照と、構成 JSON ボディを受け付けます。Audio Analyser は、事前署名済みの SAS URL を使用してローカルファイルを Blob Storage にアップロードし、その後、文字起こしジョブを送信します。

最小限のジョブ送信ペイロード：

```json
{
  "contentUrls": ["https://<account>.blob.core.windows.net/<container>/<file>.wav?<sas>"],
  "locale": "en-US",
  "displayName": "audio-analyser-job-001",
  "properties": {
    "diarizationEnabled": true,
    "wordLevelTimestampsEnabled": true,
    "punctuationMode": "DictatedAndAutomatic",
    "profanityFilterMode": "Masked"
  }
}
```

応答の`recognizedPhrases`配列には、認識された発話ごとに1つのオブジェクトが含まれています。各エントリには以下の情報が含まれています：

- `nBest[0].confidence`：0 から 1 までの浮動小数点数
- `nBest[0].lexical`：そのままの話し言葉
- `nBest[0].itn`：逆テキスト正規化形式（数値、日付、通貨は展開済み）
- `nBest[0].display`：読みやすいように書式を整え、句読点を追加しました
- `speaker`：ダイアリゼーションが有効な場合のスピーカーID（整数）

ドメイン固有の語彙に対しては、**カスタムスピーチ**の微調整が可能です。発音辞書や適応コーパス（そのドメインを代表する一連のテキスト文）をアップロードすることで、言語モデルが調整され、金融用語や医療用語などの専門的なコンテンツにおけるWERを大幅に低減することができます。

## Azure AI Language による自然言語処理

文字起こし後、Audio Analyserは、`azure-ai-textanalytics`Python SDKを介して、表示用文字起こしデータをAzure AI Languageに送信します：

```python
from azure.ai.textanalytics import TextAnalyticsClient
from azure.core.credentials import AzureKeyCredential

client = TextAnalyticsClient(
    endpoint=os.environ["AZURE_LANGUAGE_ENDPOINT"],
    credential=AzureKeyCredential(os.environ["AZURE_LANGUAGE_KEY"])
)

documents = [{"id": "1", "language": detected_lang, "text": transcript}]

sentiment_result = client.analyze_sentiment(documents, show_opinion_mining=True)
for doc in sentiment_result:
    print(f"Sentiment: {doc.sentiment}")
    print(f"Scores: pos={doc.confidence_scores.positive:.2f} "
          f"neg={doc.confidence_scores.negative:.2f} "
          f"neu={doc.confidence_scores.neutral:.2f}")
    for sentence in doc.sentences:
        for opinion in sentence.mined_opinions:
            print(f"  Target: {opinion.target.text}, "
                  f"Assessment: {[a.text for a in opinion.assessments]}")

keyphrases_result = client.extract_key_phrases(documents)
entities_result  = client.recognize_entities(documents)
```

`show_opinion_mining=True`により、アスペクトレベルの感情分析が可能になります。このAPIは、ドキュメントレベルの極性だけでなく、具体的な「対象－評価」の組み合わせ（例：target="audio quality", assessment="poor"）も返します。これにより、カスタマーサービスの通話分析において、具体的な問題点を特定するのに役立つ出力が得られます。

固有表現認識では、スパンを`Person`、`Organization`、`Location`、`Event`、`Product`、`DateTime`、`Quantity`、`IP`、`URL`、`Email`、`PersonType`、`Skill`、`Address`、`PhoneNumber`のいずれかに分類します。

## Azure Translator による多言語対応

Azure Translatorは、言語検出の後、ユーザーが対象言語を指定した際に呼び出されます。このサービスは、ニューラル機械翻訳（NMT）により、135の言語および方言に対応しています。Audio Analyserは、`/translate` RESTエンドポイントを使用し、`autodetect`を`from`パラメーターとして指定するため、ソース言語の指定は不要です：

```python
import requests, uuid

url = "https://api.cognitive.microsofttranslator.com/translate"
params = {"api-version": "3.0", "to": target_lang}
headers = {
    "Ocp-Apim-Subscription-Key": os.environ["AZURE_TRANSLATOR_KEY"],
    "Ocp-Apim-Subscription-Region": os.environ["AZURE_TRANSLATOR_REGION"],
    "Content-type": "application/json",
    "X-ClientTraceId": str(uuid.uuid4())
}
body = [{"text": transcript}]
response = requests.post(url, params=params, headers=headers, json=body)
translated_text = response.json()[0]["translations"][0]["text"]
detected_language = response.json()[0]["detectedLanguage"]["language"]
```

翻訳後、Audio Analyser では、必要に応じて翻訳されたテキストに対してテキスト分析の NLP 処理を再度実行し、ソース言語とターゲット言語の両方でキーフレーズや感情分析の結果が得られるようにします。

出力形式（JSON、TXT、SQLite）は起動時に設定されます。SQLite出力では、各分析セッションが1行として保存され、その行にはジョブID、タイムスタンプ、原文、トランスクリプト、翻訳済みトランスクリプト、感情スコア、およびキーフレーズを格納する列があり、キーフレーズはJSONブロブとして扱われます。これにより、セッションをまたいだSQLクエリが可能になります。

## WebレイヤーとしてのCherryPy

CherryPyは、クラスベースのコントローラーを使用して、URLルートとPythonメソッドを関連付けます。Audio Analyserでは、3つのルートが使用されています：

| ルート | 方法 | 説明 |
|---|---|---|
| `GET /` | `index()` | アップロードフォームを表示します |
| `POST /analyse` | `analyse()` | マルチパートアップロードを受け付け、パイプラインを起動し、ジョブIDを返します |
| `GET /results/<job_id>` | `results()` | ジョブのステータスを照会し、完了時に結果ページを表示します |

最小構成にすることで、サーバーの占有スペースを小さく抑えることができます：

```python
import cherrypy

cherrypy.config.update({
    "server.socket_host": "0.0.0.0",
    "server.socket_port": 8080,
    "tools.sessions.on": True,
    "tools.sessions.timeout": 60
})
cherrypy.quickstart(AudioAnalyserApp(), "/", conf)
```

セッション状態には、現在のジョブID、選択された出力形式、および翻訳先の言語が保持されます。CherryPyの組み込みセッションストレージは、デフォルトでファイルベースとなっており、外部のキャッシュ層を必要としません。

## よくあるご質問

**Audio Analyser では、どのようなオーディオ形式やファイルサイズが対応していますか？**Azure Batch Transcription API では、WAV、MP3、OGG、および FLAC 形式のファイルで、再生時間が 2.5 時間以内のものがサポートされています。この範囲を超えるファイルは、アップロード前に分割する必要があります。ステレオファイルも対応しており、モノラルへの変換は必要ありません。

**話者識別はどのように機能するのでしょうか？**バッチ文字起こしリクエストで`diarizationEnabled: true`を設定すると、Azureの話者分離モデルが有効になります。応答内の各`recognizedPhrase`には、`speaker`という整数フィールドが含まれています。このモデルは、音響的特徴に基づいて話者を識別し、セッション内で一貫したIDを割り当てますが、別途音声プロファイルの登録手順を行わない限り、話者が誰であるかを特定することはありません。

**文字起こし後も音声ファイルは保持されますか？**音声ファイルは、有効期間が短い SAS URL とともに Azure Blob Storage にアップロードされ、アップロード完了後にローカルの仮ディレクトリから削除されます。 Azure Blob Storage における Blob の保存期間は、コンテナのライフサイクルポリシーによって異なります。デフォルトでは、Audio Analyser は明示的な削除ポリシーを設定しないため、本番環境での展開においては、Azure ポータルで短い TTL ルール（例：1 日以上経過した Blob を削除する）を設定することをお勧めします。

**翻訳を行わずにNLP分析を実行することは可能ですか？**はい。翻訳はオプションのパイプライン段階であり、`--target-lang` CLIフラグまたはWeb UIのターゲット言語ドロップダウンで制御されます。ターゲット言語が選択されていない場合、パイプラインでは音声認識とテキスト分析のみが実行されます。

## 参考文献

1. Microsoft. *バッチ文字起こしの概要：Azure AI サービス*。Microsoft Learn、2024年。<https://learn.microsoft.com/en-us/azure/ai-services/speech-service/batch-transcription>
2. Xiong, W. ほか「会話型音声認識における人間並みの精度の実現」。*Microsoft Research 技術報告書*、2016年；2021年更新。<https://arxiv.org/abs/1610.05256>
3. マイクロソフト。*「Azure AI Language」とは何ですか？* Microsoft Learn、2024年。<https://learn.microsoft.com/en-us/azure/ai-services/language-service/overview>
4. Microsoft. *Azure AI Translator：対応言語*。Microsoft Learn、2024年。<https://learn.microsoft.com/en-us/azure/ai-services/translator/language-support>

[00]: https://github.com/sebastienrousseau/audioanalyser.github.io "Audio Analyser：Azure-backed speech analytics tool"
