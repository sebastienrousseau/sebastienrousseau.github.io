---
title: "Akande 音声アシスタント:個人と役員支援の革新"
subtitle: "GPT を活用した会話音声アシスタント"
description: "Akande、自然な対話、PDF 要約、効率的なキャッシュを提供する高度な音声アシスタント。"
date: "February 12, 2024"
language: "ja-JP"
locale: "ja_JP"
banner: "https://cloudcdn.pro/stocks/images/markus-winkler-IrRbSND5EUc-unsplash.webp"
banner_alt: "AI アシスタントとのデジタル対話"
keywords: "Akande, 音声アシスタント, GPT, OpenAI, 役員支援, PDF, AI"
last_reviewed: "2026-05-11"
---


> **エグゼクティブ・サマリー／主なポイント**
>
> - **[Àkàndé ⧉][00]** は、OpenAI Whisper の音声認識、GPT-4 のチャット補完、ローカルの SQLite 応答キャッシュ、および fpdf2 による PDF 書き出しを連携させたオープンソースの Python 音声アシスタントです。クラウドストレージやローカルの AI モデル重みを一切必要としない、音声駆動型の単一ワークフローを実現しています。
> - **SQLiteキャッシュには**、正規化されたクエリ文字列と生のAPI応答テキストとの対応関係を示すSHA-256ハッシュが格納されています。キャッシュヒットの場合、トークン消費はゼロで、10ミリ秒以内に結果が返されるため、繰り返しクエリ（例えば、会議の序盤の決定事項を確認する場合など）は実質的に無料となります。
> - **複数ターンにわたる会話は**、メモリ内に`messages`リストを構築し、Chat Completions APIの呼び出しごとにそれを渡すことで維持されます。これにより、モデルはセッションの全履歴を受け取り、以前のやり取りを参照できるようになりますが、その代償として、1ターンあたりのトークン使用量が徐々に増加することになります。
> - **PDF要約の生成では**、セッションの`messages`リストが、書式設定済みのfpdf2ドキュメントとしてシリアライズされます。具体的には、ユーザーターンとアシスタントターンにラベルが付けられ、タイムスタンプが挿入され、自動ページネーション機能により、どのような長さのセッションにも対応します。生成されたファイルは、アップロードされるのではなく、ローカルのファイルシステムに書き込まれます。
> - **プライバシーの境界：**デバイスから送信されるのは、リアルタイムのクエリ（およびコンテキストウィンドウの制限範囲内のセッション履歴）のみです。音声録音、文字起こし、キャッシュされた応答は、OpenAIのAPI以外のいかなるリモートサービスにも送信されません。

[**Àkàndé ⧉**][00] は、3つの組み合わせ可能なコンポーネントを中核として構築されたオープンソースの Python 音声アシスタントです。そのコンポーネントとは、音声認識用の OpenAI Whisper、言語理解および生成用の GPT-4 Chat Completions API、そして応答のキャッシュとセッションの永続化のためのローカル SQLite データベースです。 その結果、ローカルモデルウェイトやオフラインストレージインフラ、コンテナスタックを必要とせず、ノートパソコン上で実行可能な音声駆動型のワークフローが実現されています。

この記事では、各コンポーネントの技術的アーキテクチャ、キャッシュやマルチターンコンテキストに関する設計上の判断、およびPDFエクスポートパイプラインについて解説します。

## パイプラインの概要

Àkàndéの単一のやり取りは、次のような順序で進みます：

1. **音声の取得**：ユーザーが話すと、アプリケーションは`sounddevice`または互換性のあるオーディオライブラリを使用して、音声を一時的なWAVファイルに記録します。
2. **音声認識**：WAVファイルが`openai.audio.transcriptions.create()`（Whisper API）に送信され、文字起こし結果がプレーンテキストとして返されます。
3. **キャッシュ検索**：トランスクリプトは正規化（小文字化、空白の削除）され、SHA-256ハッシュが算出されます。そのハッシュ値を、ローカルのSQLiteテーブル`response_cache`で検索します。
4. **API呼び出しまたはキャッシュヒット**：キャッシュミスの場合、トランスクリプトはセッションの`messages`リストに追加され、`openai.chat.completions.create()`に送信されます。応答テキストはキャッシュに保存されます。
5. **テキスト読み上げ**：応答テキストは、`openai.audio.speech.create()`エンドポイント（TTS）またはローカルのTTSライブラリを使用して音声に変換され、再生されます。
6. **PDF への書き出し**（オンデマンド）：`messages`のリスト全体が、フォーマット済みの fpdf2 ドキュメントとしてシリアライズされ、ディスクに書き込まれます。

## OpenAIとの連携：チャット補完機能とWhisper

Àkàndéでは、音声認識とテキスト生成の両方に、`openai`Python SDKを使用しています。Whisperによる文字起こしの呼び出しは以下の通りです：

```python
with open(audio_file_path, "rb") as f:
    transcript = openai.audio.transcriptions.create(
        model="whisper-1",
        file=f,
        language=None  # auto-detect
    )
user_text = transcript.text
```

「Chat Completions」コールは、セッションスコープの`messages`リストを保持しています：

```python
messages.append({"role": "user", "content": user_text})

response = openai.chat.completions.create(
    model="gpt-4-turbo-preview",
    messages=messages,
    temperature=0.2,
    max_tokens=1024
)

assistant_text = response.choices[0].message.content
messages.append({"role": "assistant", "content": assistant_text})
```

システムプロンプトはセッション開始時に一度だけ先頭に追加され、Àkàndéのパーソナリティ、出力形式、およびドメイン固有の制約を制御します：

```python
messages = [
    {
        "role": "system",
        "content": (
            "You are Àkàndé, a concise executive assistant. "
            "Respond in plain prose. Do not use markdown. "
            "If asked to summarise, produce three bullet points maximum."
        )
    }
]
```

`temperature=0.2`を設定すると、創造的なバリエーションが犠牲になりますが、その代わりに決定論的な動作が得られます。これは、セッションの初期段階での決定を思い出すといった、事実に基づくクエリにおいて重要です。

## SQLiteのレスポンスキャッシュ

キャッシュのスキーマは最小限です：

```sql
CREATE TABLE IF NOT EXISTS response_cache (
    query_hash  TEXT PRIMARY KEY,
    response    TEXT NOT NULL,
    created_at  INTEGER NOT NULL  -- Unix timestamp
);
```

検索および書き込みのパス：

```python
import hashlib, sqlite3, time

def _normalise(text: str) -> str:
    return " ".join(text.lower().split())

def cache_get(conn: sqlite3.Connection, query: str) -> str | None:
    h = hashlib.sha256(_normalise(query).encode()).hexdigest()
    row = conn.execute(
        "SELECT response FROM response_cache WHERE query_hash = ?", (h,)
    ).fetchone()
    return row[0] if row else None

def cache_set(conn: sqlite3.Connection, query: str, response: str) -> None:
    h = hashlib.sha256(_normalise(query).encode()).hexdigest()
    conn.execute(
        "INSERT OR REPLACE INTO response_cache VALUES (?, ?, ?)",
        (h, response, int(time.time()))
    )
    conn.commit()
```

`INSERT OR REPLACE`は、モデルのアップグレード後に同じクエリが送信された場合、キャッシュされたレスポンスが確実に更新されるようにします。TTL に基づくエヴィクションクエリ（`DELETE WHERE created_at < ?`）を起動時にスケジュールすることで、キャッシュサイズを制限することができます。

キャッシュヒットのパフォーマンス：ローカルのSSD上でのSQLite検索では、最大約10万行のテーブルでも1ミリ秒未満で結果が返されます。GPT-4 APIへの実際の呼び出しにおける往復遅延は、短い応答の場合、通常600～900ミリ秒です。 毎日行われる、いくつかの繰り返しクエリを含むブリーフィングの場合、キャッシュにより、最初のセッション以降はAPI呼び出しのほとんどが不要になります。

## PDF要約の生成

PDFのエクスポートには、バイナリ依存関係のない、メンテナンスが行われているPython用PDFライブラリ「[fpdf2](https://py-pdf.github.io/fpdf2/)」を使用しています：

```python
from fpdf import FPDF
from datetime import datetime

def export_session_pdf(messages: list[dict], output_path: str) -> None:
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=11)
    pdf.set_margins(20, 20, 20)

    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 10, f"Àkàndé Session：{datetime.now():%Y-%m-%d %H:%M}", ln=True)
    pdf.ln(4)

    for msg in messages:
        if msg["role"] == "system":
            continue
        label = "You" if msg["role"] == "user" else "Àkàndé"
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(0, 6, label, ln=True)
        pdf.set_font("Helvetica", size=10)
        pdf.multi_cell(0, 5, msg["content"])
        pdf.ln(3)

    pdf.output(output_path)
```

`multi_cell()`は、行の折り返しや自動改ページを処理するため、セッションの長さにかかわらず、手動でのページ分割処理を必要とせずに、見栄えの良い文書を生成します。出力されるのは、標準のHelveticaメトリクス以外のフォントが埋め込まれていない、PDF/A準拠のファイルです。

## プライバシーモデル

Àkàndéにおけるプライバシーの境界は、次の3つの事実によって定義されます：

1. 音声データはHTTPS経由でWhisper APIに送信され、API呼び出し終了後はOpenAIによって保持されることはありません（2024年2月時点のOpenAIのAPIデータ利用ポリシーに基づく）。
2. Chat Completions API の呼び出しでは、セッションの `messages` リストが送信されます。このリストには、マルチターンセッションの場合、会話の全履歴が含まれている場合があります。
3. SQLiteデータベースとPDFファイルは、すべてローカルのファイルシステム上に保存されており、いかなるクラウドサービスへのバックグラウンド同期も行われません。

M&Aの協議、人事問題、規制戦略など、機密性の高いトピックを扱う経営陣向けのユースケースにおいては、APIに送信されるセッション履歴について、導入前に組織のAI利用ポリシーに照らして確認する必要があります。システムプロンプトの`max_tokens`制限を活用することで、意図した開示範囲を超えるコンテキストが誤って送信されるのを防ぐことができます。

## よくあるご質問

**Àkàndéは、セッション終了後も会話履歴を保持しますか？** メモリ内の`messages`リストは、プロセスが終了すると破棄されます。会話履歴が保持されるのは、ユーザーがPDFエクスポートを実行した場合、またはカスタム永続化レイヤーが追加された場合のみです。SQLiteキャッシュには、クエリのハッシュと応答テキストが保存されますが、会話のコンテキスト全体は保存されません。

**キャッシュは、類似しているが完全に同一ではないクエリをどのように処理するのでしょうか？** キャッシュは、正規化されたクエリ文字列に対して完全一致ハッシュ処理を行います。1語だけ異なる2つのクエリは、異なるハッシュ値を生成し、別々のAPI呼び出しとなります。セマンティックキャッシュ（埋め込みの類似度を用いて、ほぼ重複するクエリを照合する手法）には、追加のベクトル検索ステップが必要となるため、基本実装には含まれていません。

**Àkàndéでは、デフォルトでどのGPTモデルが使用されていますか？**2024年2月現在、デフォルトは`gpt-4-turbo-preview`です。モデル名は設定パラメータであるため、OpenAIのチャット補完モデルであればどれでも置き換えることができます。`gpt-3.5-turbo`に切り替えると、トークンあたりのAPIコストは約20倍削減されますが、複雑な多段階のクエリに対する推論の質は低下します。

**PDFのエクスポート形式はカスタマイズできますか？**はい。 fpdf2のエクスポート関数は、`messages`リストを唯一の必須入力として受け入れます。そのため、フォント、余白、ページサイズ、ヘッダーの内容、ラベルなどは、すべてエクスポート関数を編集することで変更可能です。また、fpdf2は画像、表、Unicodeフォントの追加にも対応しており、特定のブランディング要件を持つ組織においても、より豊かなドキュメントレイアウトを実現できます。

## 参考文献

1. OpenAI. *音声文字起こし：Whisper API*. OpenAI Platform ドキュメント、2024年。https://platform.openai.com/docs/api-reference/audio/createTranscription
2. OpenAI。*Chat Completions API*。OpenAI Platform ドキュメント、2024年。https://platform.openai.com/docs/api-reference/chat/create
3. Voss, J. ほか. *fpdf2: Python 向けの最新 PDF 生成ツール*. GitHub, 2024. https://github.com/py-pdf/fpdf2
4. SQLite Consortium. 『*SQLite ドキュメント*』. sqlite.org, 2024. https://www.sqlite.org/docs.html

[00]: https://akande.co "Àkàndé Voice Assistant"
