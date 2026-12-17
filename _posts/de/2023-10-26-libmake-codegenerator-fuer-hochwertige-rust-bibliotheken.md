---
title: "Rust-Bibliotheksentwicklung mit Codegenerierung straffen"
subtitle: "LibMake: ein Codegenerator für Rust, der Best Practices vom ersten Tag an einfordert"
description: "Beschleunigen Sie die Entwicklung von Rust-Bibliotheken mit LibMake: einem Codegenerator, der Best Practices durchsetzt und den initialen Code erzeugt – das spart Zeit und Aufwand."
date: "October 26, 2023"
language: "de"
locale: "de_DE"
banner: "https://cloudcdn.pro/stocks/images/tarik-haiga-3637943.webp"
banner_alt: "Große weiße Säulen"
keywords: "Rust, Bibliothek, Entwicklung, Code, Generator, Boilerplate, Best Practices, Qualität, zuverlässig"
---


[**LibMake ⧉**][00] ist eine Open-Source-Rust-CLI und -Bibliothek, die mit einem einzigen Aufruf ein vollständiges Bibliotheksprojektgerüst generiert. Es zielt darauf ab, die Lücke zwischen `cargo new --lib` (das lediglich eine minimale `Cargo.toml` und `src/lib.rs` erstellt) und einer produktionsreifen Bibliothekskonfiguration (die das manuelle Hinzufügen von Dokumentationskommentaren, CI, Test-Harnesses, Benchmark-Struktur, `CONTRIBUTING.md` und Lizenzdateien erfordert) zu schließen.

In diesem Artikel wird beschrieben, was LibMake generiert, wie der Konfigurationsdatei- und der CLI-Modus funktionieren, wie die generierte CI-Struktur aussieht und wie das Vorlagensystem funktioniert.

## Installation und grundlegende Bedienung

LibMake ist auf [crates.io](https://crates.io/crates/libmake) veröffentlicht und wird über Cargo installiert:

```bash
cargo install libmake
```

Der minimale CLI-Aufruf erzeugt eine benannte Bibliothek im aktuellen Verzeichnis:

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

Zu den weiteren optionalen Flags gehören `--categories`, `--keywords`, `--homepage`, `--documentation`, `--readme` und `--build`.

## Konfigurationsdatei-Modus

Für den Einsatz im Team können alle CLI-Flags in einer TOML-Konfigurationsdatei festgelegt werden:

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

Aufgerufen als:

```bash
libmake --config libmake.toml
```

LibMake akzeptiert zudem die Konfigurationsformate JSON, YAML und CSV über die Flags `--config-json`, `--config-yaml` bzw. `--config-csv`. Durch das Committen von `libmake.toml` in das Stammverzeichnis des Repositorys erhalten alle Mitwirkenden eine reproduzierbare Basisvorlage, und Änderungen an der Vorlagenkonfiguration sind in den Git-Diffs sichtbar.

## Generierte Projektstruktur

Ein LibMake-Aufruf erzeugt das folgende Layout:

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

Das generierte `src/lib.rs` enthält einen Dokumentationskommentar auf Crate-Ebene, `#![deny(missing_docs)]`, `#![doc = include_str!("../README.md")]`, um die README-Datei in Rustdoc einzubinden, sowie einen öffentlichen Stub-Typ mit einem zugehörigen Dokumentationskommentar. Diese Entscheidungen entsprechen der Vorgabe der Rust-API-Richtlinien, wonach alle öffentlichen Elemente über eine Dokumentation verfügen müssen.

Das generierte `benches/lib_benchmarks.rs` nutzt [Criterion.rs](https://github.com/bheisler/criterion.rs) und erfordert das Hinzufügen von `criterion` als Entwicklungsabhängigkeit, die LibMake automatisch in `Cargo.toml` einfügt.

## GitHub Actions CI-Workflow

Das generierte `.github/workflows/release.yml` führt bei jedem Push- und Pull-Request fünf Aufgaben aus:

| Stelle | Toolchain | Was dabei geprüft wird |
|---|---|---|
| `test` | Stable, Beta, Nightly (Matrix) | `cargo test --all-features` |
| `clippy` | stabil | `cargo clippy -- -D warnings` |
| `fmt` | stabil | `cargo fmt --check` |
| `audit` | stabil | `cargo audit` (cargo-audit im Job installiert) |
| `doc` | stabil | `cargo doc --no-deps` (schlägt fehl, wenn Dokumente fehlen) |

Der nächtliche Job verfügt über `continue-on-error: true`, sodass eine nächtliche Regressionstestausführung Zusammenführungen nicht blockiert, während der Fehler dennoch im Workflow-Lauf sichtbar wird.

## Vorlagenerstellung mit Tera

LibMake nutzt die [Tera](https://keats.github.io/tera/)-Template-Engine – eine Jinja2-ähnliche Syntax für Rust –, um alle generierten Dateien zu rendern. Jede Vorlage erhält die vollständige Konfigurationsstruktur als Kontext:

```
{{ name }}            → my_library
{{ author }}          → Jane Smith
{{ edition }}         → 2021
{{ description }}     → A Rust library for doing useful things
```

Benutzerdefinierte Vorlagenverzeichnisse werden über das Flag `--template` unterstützt:

```bash
libmake --config libmake.toml --template ./my_templates/
```

Das benutzerdefinierte Verzeichnis muss die Struktur der Standardvorlage widerspiegeln (gleiche Dateinamen). Jede im benutzerdefinierten Verzeichnis vorhandene Datei überschreibt die entsprechende integrierte Vorlage; Dateien, die nicht im benutzerdefinierten Verzeichnis vorhanden sind, greifen auf die integrierte Version zurück. Dies ermöglicht teilweise Überschreibungen – beispielsweise das Ersetzen nur der CI-Workflow-Vorlage bei Beibehaltung der Standardvorlagen „src/lib.rs“ und „Cargo.toml“.

## Häufig gestellte Fragen

**Inwiefern unterscheidet sich LibMake von `cargo new --lib`?** `cargo new --lib` erstellt ein Minimalprojekt, das lediglich aus `Cargo.toml` und `src/lib.rs` (mit einem einzigen `#[cfg(test)]`-Block) besteht. LibMake generiert die vollständige Struktur – Integrationstests, Benchmarks, CI, CONTRIBUTING.md, Dateien mit doppelter Lizenzierung sowie eine ordnungsgemäß dokumentierte Datei „src/lib.rs“ –, die mit den tatsächlichen Metadaten des Projekts anstelle von Platzhaltern konfiguriert ist.

**Kann LibMake mit einem bestehenden Cargo-Arbeitsbereich verwendet werden?** LibMake generiert ein eigenständiges Crate-Verzeichnis. Um die generierte Crate zu einem bestehenden Arbeitsbereich hinzuzufügen, fügen Sie den Ausgabepfad zum Array `members` des Arbeitsbereichs im Stammverzeichnis `Cargo.toml` hinzu. LibMake nimmt keine Änderungen an bestehenden Dateien des Arbeitsbereichs vor.

**Kann ich die Scaffold-Vorlagen nach der erstmaligen Generierung aktualisieren?** LibMake generiert Dateien nur einmal; es verfolgt oder aktualisiert zuvor generierte Projekte nicht. Um aktualisierte Vorlagen zu übernehmen, empfiehlt es sich, LibMake erneut in einem temporären Verzeichnis auszuführen und das Ergebnis mit der bestehenden Crate zu vergleichen, um die gewünschten Änderungen gezielt zu übernehmen.

**Welche Rust-Editionen und MSRV-Werte unterstützt LibMake?** LibMake akzeptiert beliebige Zeichenfolgen für `--edition` und `--rustversion` und schreibt die Werte direkt in `Cargo.toml`. Es wird nicht überprüft, ob es sich bei der angegebenen Edition oder dem MSRV-Wert um eine echte Rust-Version handelt; daher sind die aufrufenden Programme dafür verantwortlich, korrekte Werte anzugeben.

## Literaturverzeichnis

1. Rousseau, S. *LibMake – Ein Codegenerator zur Reduzierung sich wiederholender Aufgaben und zur Erstellung hochwertiger Rust-Bibliotheken*. GitHub, 2023. https://github.com/sebastienrousseau/libmake
2. Die Programmiersprache Rust. *Rust-API-Richtlinien*. GitHub, 2023. https://rust-lang.github.io/api-guidelines/
3. Das Cargo-Buch. *Paketlayout*. Die Programmiersprache Rust, 2023. https://doc.rust-lang.org/cargo/guide/project-layout.html
4. Keats, V. et al. *Tera – Eine Template-Engine, die von Jinja2 und Django-Templates inspiriert ist*. GitHub, 2023. https://keats.github.io/tera/

[00]: https://github.com/sebastienrousseau/libmake "LibMake: Rust library scaffold generator"
