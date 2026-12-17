---
title: "libmake:反復作業を削減し、高品質な Rust ライブラリを構築するコードジェネレータ"
subtitle: "ライブラリ作成の決まり仕事を排除するコードジェネレータ"
description: "libmake は、高品質な Rust ライブラリを迅速に作成するためのコードジェネレータで、定型コードを排除し、ベストプラクティスを組み込みます。"
date: "October 26, 2023"
language: "ja-JP"
locale: "ja_JP"
banner: "https://cloudcdn.pro/stocks/images/markus-winkler-IrRbSND5EUc-unsplash.webp"
banner_alt: "コードエディタを使用する開発者"
keywords: "libmake, コードジェネレータ, Rust, Cargo, ライブラリ, テンプレート, 開発者ツール, ベストプラクティス"
last_reviewed: "2026-05-11"
---


[**LibMake ⧉**][00] は、1回の実行で完全なライブラリプロジェクトの骨組みを生成する、オープンソースの Rust CLI およびライブラリです。 これは、`cargo new --lib`（最小限の Cargo.toml と src/lib.rs のみを作成する）と、本番環境向けのライブラリ環境（ドキュメントコメント、CI、テストハネス、ベンチマーク構造、CONTRIBUTING.md、およびライセンスファイルを手動で追加する必要がある）との間のギャップを埋めることを目的としています。

この記事では、LibMakeが何を生成するか、設定ファイルモードとCLIモードの仕組み、生成されるCI構造、およびテンプレートシステムについて解説します。

## インストールと基本的な使い方

LibMakeは[crates.io](https://crates.io/crates/libmake)で公開されており、Cargoを介してインストールします：

```bash
cargo install libmake
```

最小限のCLIコマンドを実行すると、現在のディレクトリに名前付きライブラリが生成されます：

```bash
libmake \
  --author "Jane Smith" \
  --email "jane@example.com" \
  --name "my_library" \
  --description "A Rust library for doing useful things" \
  --version "0.1.0" \
  --licence "MIT OR Apache-2.0" \
  --repository "https://github.com/example/my_library" \
  --rustversion "1.70.0" \
  --edition "2021" \
  --output "my_library"
```

その他のオプションのフラグには、`--categories`、`--keywords`、`--homepage`、`--documentation`、`--readme`、および`--build`があります。

## 設定ファイルモード

チームでの利用においては、すべての CLI フラグを TOML 設定ファイルで記述することができます：

```toml
# libmake.toml


author      = "Jane Smith"
email       = "jane@example.com"
name        = "my_library"
description = "A Rust library for doing useful things"
version     = "0.1.0"
licence     = "MIT OR Apache-2.0"
repository  = "https://github.com/example/my_library"
rustversion = "1.70.0"
edition     = "2021"
output      = "my_library"
categories  = ["algorithms", "data-structures"]
keywords    = ["rust", "library"]
```

呼び出し方法：

```bash
libmake --config libmake.toml
```

LibMakeでは、`--config-json`、`--config-yaml`、`--config-csv`の各フラグを通じて、それぞれJSON、YAML、CSV形式の設定ファイルも受け付けます。`libmake.toml`をリポジトリのルートにコミットすることで、すべての貢献者に再現可能な基本テンプレートが提供され、テンプレートの設定変更はGitの差分表示で確認できるようになります。

## 生成されたプロジェクト構造

LibMake を実行すると、次のようなレイアウトが生成されます：

```
my_library/
├── .github/
│   └── workflows/
│       └── release.yml     # full CI matrix
├── benches/
│   └── lib_benchmarks.rs   # Criterion benchmark stub
├── src/
│   └── lib.rs              # doc-commented, deny(missing_docs)
├── tests/
│   └── lib_tests.rs        # integration test stub
├── CONTRIBUTING.md
├── Cargo.toml              # complete metadata
├── LICENSE-APACHE
├── LICENSE-MIT
└── README.md
```

生成された`src/lib.rs`には、クレートレベルのドキュメントコメント、READMEをrustdocに取り込むための`#![deny(missing_docs)]`および`#![doc = include_str!("../README.md")]`、ならびに関連するドキュメントコメントを持つスタブ公開型が含まれています。これらの選択は、すべての公開項目にドキュメントを付けるというRust APIガイドラインの要件に従ったものです。

生成された`benches/lib_benchmarks.rs`[はCriterion.rs](https://github.com/bheisler/criterion.rs)を使用しており、開発用依存関係として`criterion`を追加する必要があります。LibMakeはこれを`Cargo.toml`に自動的に挿入します。

## GitHub Actions の CI ワークフロー

生成された`.github/workflows/release.yml`は、プッシュリクエストおよびプルリクエストが行われるたびに、5つのジョブを実行します：

| 求人 | ツールチェーン | チェック内容 |
|---|---|---|
| `test` | stable、beta、nightly（matrix） | `cargo test --all-features` |
| `clippy` | 安定した | `cargo clippy -- -D warnings` |
| `fmt` | 安定した | `cargo fmt --check` |
| `audit` | 安定した | `cargo audit`（ジョブにcargo-auditがインストールされています） |
| `doc` | 安定した | `cargo doc --no-deps`（ドキュメントがない場合は表示されません） |

ナイトリージョブには`continue-on-error: true`が含まれているため、ナイトリー回帰テストはマージをブロックしませんが、ワークフローの実行時には失敗が検出されます。

## Tera を使ったテンプレート作成

LibMakeでは、生成されるすべてのファイルをレンダリングするために、[Tera](https://keats.github.io/tera/)テンプレートエンジン（Rust向けのJinja2風の構文）を使用しています。各テンプレートには、コンテキストとして完全なconfig構造体が渡されます：

```
{{ name }}            → my_library
{{ author }}          → Jane Smith
{{ edition }}         → 2021
{{ description }}     → A Rust library for doing useful things
```

`--template`フラグを使用することで、カスタムテンプレートディレクトリがサポートされています：

```bash
libmake --config libmake.toml --template ./my_templates/
```

カスタムディレクトリは、デフォルトのテンプレート構造（同じファイル名）と一致している必要があります。 カスタムディレクトリに存在するファイルは、対応する組み込みテンプレートを上書きします。カスタムディレクトリに存在しないファイルについては、組み込みバージョンが使用されます。これにより、部分的な上書きが可能になります。例えば、デフォルトの src/lib.rs および Cargo.toml テンプレートはそのままに、CI ワークフローテンプレートのみを置き換えるといったことが可能です。

## よくあるご質問

**LibMakeは`cargo new --lib`とどのように異なるのでしょうか？**`cargo new --lib`は、`Cargo.toml`と`src/lib.rs`（単一の`#[cfg(test)]`ブロックを含む）のみからなる最小限のプロジェクトを作成します。 LibMakeは、プレースホルダーではなくプロジェクトの実際のメタデータに基づいて構成された、統合テスト、ベンチマーク、CI、CONTRIBUTING.md、デュアルライセンスファイル、そして適切にドキュメント化されたsrc/lib.rsを含む完全な構造を生成します。

**LibMakeは既存のCargoワークスペースで使用できますか？**LibMakeは独立したcrateディレクトリを生成します。生成されたcrateを既存のワークスペースに追加するには、ルート`Cargo.toml`内のワークスペース`members`配列に出力パスを追加してください。LibMakeは既存のワークスペースファイルを変更しません。

**最初の生成後に、スキャフォールドテンプレートを更新することはできますか？** LibMake はファイルを一度生成するだけで、以前に生成されたプロジェクトを追跡したり更新したりすることはありません。更新されたテンプレートを適用するには、一時ディレクトリで LibMake を再実行し、その結果と既存の crate を比較して、必要な変更を選択的に適用することをお勧めします。

**LibMake はどの Rust エディションおよび MSRV 値に対応していますか？**LibMake は、`--edition` および `--rustversion` に対して任意の文字列を受け付け、その値を `Cargo.toml` に直接書き込みます。指定されたエディションや MSRV が実際の Rust バージョンであるかどうかは検証されないため、正しい値を指定するのは呼び出し側の責任となります。

## 参考文献

1. Rousseau, S. *『LibMake：反復的な作業を削減し、高品質なRustライブラリを構築するためのコードジェネレータ』*。GitHub、2023年。https://github.com/sebastienrousseau/libmake
2. プログラミング言語Rust。*Rust APIガイドライン*。GitHub、2023年。https://rust-lang.github.io/api-guidelines/
3. 『The Cargo Book』。*パッケージのレイアウト*。『The Rust Programming Language』、2023年。https://doc.rust-lang.org/cargo/guide/project-layout.html
4. Keats, V. ほか. *Tera：Jinja2 および Django テンプレートに着想を得たテンプレートエンジン*。GitHub, 2023. https://keats.github.io/tera/

[00]: https://github.com/sebastienrousseau/libmake "LibMake：Rust library scaffold generator"
