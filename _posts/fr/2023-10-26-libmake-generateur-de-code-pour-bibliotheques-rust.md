---
title: "Rationaliser le développement de bibliothèques Rust par la génération de code"
seo_title: "LibMake : générer le code des bibliothèques Rust"
subtitle: "LibMake : un générateur de code Rust qui impose les bonnes pratiques dès le premier jour"
description: "LibMake génère d'une seule commande la structure complète d'une bibliothèque Rust, conforme aux bonnes pratiques, pour gagner du temps dès le départ."
date: "October 26, 2023"
language: "fr"
locale: "fr_FR"
banner: "https://cloudcdn.pro/stocks/images/tarik-haiga-3637943.webp"
banner_alt: "Grandes colonnes blanches"
keywords: "Rust, bibliothèque, développement, code, générateur, boilerplate, bonnes pratiques, qualité, fiable"
---



[**LibMake ⧉**][00] est une interface en ligne de commande (CLI) et une bibliothèque Rust open source qui génère une structure complète de projet de bibliothèque à partir d'un seul appel. Elle vise à combler le fossé entre `cargo new --lib` (qui ne crée qu'un fichier Cargo.toml minimal et un fichier src/lib.rs) et une configuration de bibliothèque prête pour la production (qui nécessite l'ajout manuel de commentaires de documentation, d'une intégration continue (CI), de harnais de test, d'une structure de benchmark, d'un fichier CONTRIBUTING.md et de fichiers de licence).

Cet article décrit ce que génère LibMake, le fonctionnement du fichier de configuration et du mode CLI, la structure CI générée, ainsi que le système de modèles.

## Installation et utilisation de base

LibMake est disponible sur [crates.io](https://crates.io/crates/libmake) et s'installe via Cargo :

```bash
cargo install libmake
```

L'appel minimal de l'interface en ligne de commande génère une bibliothèque nommée dans le répertoire courant :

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

Parmi les autres options facultatives, on trouve `--categories`, `--keywords`, `--homepage`, `--documentation`, `--readme` et `--build`.

## Mode fichier de configuration

Pour une utilisation en équipe, toutes les options CLI peuvent être définies dans un fichier de configuration TOML :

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

Appelé sous le nom de :

```bash
libmake --config libmake.toml
```

LibMake prend également en charge les formats de configuration JSON, YAML et CSV via les options `--config-json`, `--config-yaml` et `--config-csv` respectivement. En validant `libmake.toml` à la racine du dépôt, chaque contributeur dispose d'une base de référence reproductible, et les modifications apportées à la configuration du modèle sont visibles dans les diffs Git.

## Structure du projet générée

L'exécution de LibMake génère la structure suivante :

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

L'élément `src/lib.rs` généré comprend un commentaire de documentation au niveau de la crate, `#![deny(missing_docs)]`, `#![doc = include_str!("../README.md")]` pour intégrer le fichier README dans rustdoc, ainsi qu'un type public factice accompagné d'un commentaire de documentation associé. Ces choix respectent les exigences des directives relatives à l'API Rust, selon lesquelles tous les éléments publics doivent disposer d'une documentation.

L'élément `benches/lib_benchmarks.rs` généré utilise [Criterion.rs](https://github.com/bheisler/criterion.rs) et nécessite l'ajout de `criterion` en tant que dépendance de développement, que LibMake insère automatiquement dans `Cargo.toml`.

## Workflow CI de GitHub Actions

L'élément `.github/workflows/release.yml` généré exécute cinq tâches à chaque requête de push et de pull request :

| Tâche | Chaîne d'outils | Ce qu'il vérifie |
|---|---|---|
| `test` | stable, bêta, nightly (matrix) | `cargo test --all-features` |
| `clippy` | stable | `cargo clippy -- -D warnings` |
| `fmt` | stable | `cargo fmt --check` |
| `audit` | stable | `cargo audit` (cargo-audit installé dans la tâche) |
| `doc` | stable | `cargo doc --no-deps` (échec en cas de documents manquants) |

La tâche nocturne comporte un `continue-on-error: true` ; ainsi, une régression nocturne ne bloque pas les fusions, tout en signalant l'échec lors de l'exécution du workflow.

## Création de modèles avec Tera

LibMake utilise le moteur de modèles [Tera](https://keats.github.io/tera/) — dont la syntaxe, similaire à celle de Jinja2, est adaptée à Rust — pour générer tous les fichiers créés. Chaque modèle reçoit la structure de configuration complète en tant que contexte :

```
{{ name }}            → my_library
{{ author }}          → Jane Smith
{{ edition }}         → 2021
{{ description }}     → A Rust library for doing useful things
```

Les répertoires de modèles personnalisés sont pris en charge via l'option `--template` :

```bash
libmake --config libmake.toml --template ./my_templates/
```

Le répertoire personnalisé doit reproduire la structure du modèle par défaut (avec les mêmes noms de fichiers). Tout fichier présent dans le répertoire personnalisé remplace le modèle intégré correspondant ; les fichiers absents du répertoire personnalisé utilisent par défaut la version intégrée. Cela permet des remplacements partiels — par exemple, remplacer uniquement le modèle de workflow CI tout en conservant les modèles par défaut src/lib.rs et Cargo.toml.

## Foire aux questions

**En quoi LibMake diffère-t-il de `cargo new --lib` ?** `cargo new --lib` crée un projet minimal comprenant uniquement `Cargo.toml` et `src/lib.rs` (contenant un seul bloc `#[cfg(test)]`). LibMake génère la structure complète — tests d'intégration, benchmarks, CI, CONTRIBUTING.md, fichiers de double licence et un fichier src/lib.rs correctement documenté — configurée avec les métadonnées réelles du projet plutôt qu'avec des espaces réservés.

**LibMake peut-il être utilisé avec un espace de travail Cargo existant ?** LibMake génère un répertoire de crate autonome. Pour ajouter la crate générée à un espace de travail existant, ajoutez le chemin de sortie au tableau `members` de l'espace de travail situé à la racine `Cargo.toml`. LibMake ne modifie pas les fichiers existants de l'espace de travail.

**Puis-je mettre à jour les modèles de structure après leur génération initiale ?** LibMake génère les fichiers une seule fois ; il ne suit pas et ne met pas à jour les projets déjà générés. Pour adopter des modèles mis à jour, il est recommandé de relancer LibMake dans un répertoire temporaire, puis de comparer le résultat avec la crate existante à l'aide d'un outil de comparaison (diff), et d'appliquer les modifications souhaitées de manière sélective.

**Quelles éditions de Rust et quelles valeurs MSRV LibMake prend-il en charge ?** LibMake accepte n'importe quelle chaîne de caractères pour `--edition` et `--rustversion`, et écrit les valeurs directement dans `Cargo.toml`. Il ne vérifie pas si l'édition ou la valeur MSRV spécifiée correspond à une véritable version de Rust ; il incombe donc aux utilisateurs de fournir des valeurs correctes.

## Références

1. Rousseau, S. *LibMake — Un générateur de code permettant de réduire les tâches répétitives et de créer des bibliothèques Rust de haute qualité*. GitHub, 2023. https://github.com/sebastienrousseau/libmake
2. Le langage de programmation Rust. *Directives relatives à l'API Rust*. GitHub, 2023. https://rust-lang.github.io/api-guidelines/
3. The Cargo Book. *Structure des paquets*. Le langage de programmation Rust, 2023. https://doc.rust-lang.org/cargo/guide/project-layout.html
4. Keats, V. et al. *Tera — Un moteur de modèles inspiré de Jinja2 et des modèles Django*. GitHub, 2023. https://keats.github.io/tera/

[00]: https://github.com/sebastienrousseau/libmake "LibMake — Rust library scaffold generator"
