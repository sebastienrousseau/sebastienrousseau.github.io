<!-- SPDX-License-Identifier: Apache-2.0 OR MIT -->

<p align="center">
  <img src="https://cloudcdn.pro/clients/sebastienrousseau/v1/logos/sebastienrousseau.svg" alt="sebastienrousseau.com logo" width="128" />
</p>

<h1 align="center">sebastienrousseau.com</h1>

<p align="center">
  A secure, five-language static-site pipeline for research on applied AI,
  wholesale payments, and post-quantum cryptography: a Rust SSG core with automated
  Python generators and postbuild passes.
</p>

<p align="center">
  <a href="https://github.com/sebastienrousseau/sebastienrousseau.github.io/actions"><img src="https://img.shields.io/github/actions/workflow/status/sebastienrousseau/sebastienrousseau.github.io/ci.yml?style=for-the-badge&logo=github" alt="Build" height="28" /></a>
  <a href="https://github.com/sebastienrousseau/sebastienrousseau.github.io/releases"><img src="https://img.shields.io/github/v/release/sebastienrousseau/sebastienrousseau.github.io?style=for-the-badge&logo=github" alt="Release" height="28" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache--2.0%20OR%20MIT-blue.svg?style=for-the-badge" alt="License: Apache-2.0 OR MIT" height="28" /></a>
  <a href="https://scorecard.dev/viewer/?uri=github.com/sebastienrousseau/sebastienrousseau.github.io"><img src="https://img.shields.io/ossf-scorecard/github.com/sebastienrousseau/sebastienrousseau.github.io?style=for-the-badge&label=OpenSSF%20Scorecard&logo=openssf" alt="OpenSSF Scorecard" height="28" /></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/python-3.12+-93450a.svg?style=for-the-badge&logo=python" alt="Python 3.12+" height="28" /></a>
</p>

<p align="center">
  <img src=".github/demo.gif" alt="sebastienrousseau.com demo" width="100%" />
</p>

---

## Contents

**Getting started**

- [Install](#install) - toolchain prerequisites
- [Quick Start](#quick-start) - clone, build, serve
- [Layout](#layout) - repository folder map

**Pipeline**

- [Pipeline overview](#pipeline-overview) - source -> compile -> generate -> postbuild -> CI
- [Build stages](#build-stages) - the six generator steps
- [Postbuild passes](#postbuild-passes) - per-page transforms
- [Internationalisation](#internationalisation) - 5 languages, translation pipeline, parity gates

**Platform**

- [Security](#security) - CSP/SRI, PQC transport, signed commits, threat model
- [Edge routing Worker](#edge-routing-worker) - Cloudflare language routing
- [WASM labs](#wasm-labs) - Rust -> WebAssembly demos
- [Discovery](#discovery) - Schema.org + AI/agent endpoints

**Operational**

- [When not to use sebastienrousseau.com](#when-not-to-use-sebastienrousseaucom) - architectural boundaries
- [Development](#development) - local build + test loop
- [CI gates](#ci-gates) - what blocks a merge
- [Deployment](#deployment) - GitHub Pages + Cloudflare
- [Documentation](#documentation) - reference manuals and guides
- [Stability guarantees](#stability-guarantees) - SemVer axis and compatibility
- [Reuse](#reuse) - adapting the pipeline for your own site
- [Companion docs](#companion-docs)
- [License](#license)

---

## Install

| Tool | Version | Purpose |
| :--- | :--- | :--- |
| Rust | stable | Runs the `ssg` static-site compiler |
| Python | 3.12 | Runs the generators + postbuild passes |
| Node.js | 22 | Runs the router + accessibility tests |
| Git | any | Version control + signed commits |

Ensure your commit-signing key is active before building.

## Quick Start

With [mise](https://mise.jdx.dev) installed, one command provisions the entire
pinned toolchain (Rust + `ssg`, Python 3.12 + deps, Node 22 + pa11y-ci) and the
dev tools:

```bash
git clone https://github.com/sebastienrousseau/sebastienrousseau.github.io.git
cd sebastienrousseau.github.io
make bootstrap   # provision the pinned toolchain + dependencies (idempotent)
make build       # emits public/ in 5 languages - first build target: under 10 min
```

`make serve` builds and serves on <http://127.0.0.1:8000>. Ensure your
commit-signing key is active before committing.

<details>
<summary>Manual setup (without mise)</summary>

```bash
cargo install ssg --locked --version 0.0.77  # Rust SSG compiler (pinned in ci.yml: ADR-0002)
pip install -r requirements.txt               # Python build dependencies
./build.sh                                     # emits public/ in 5 languages
```

</details>

## Layout

| Path | Contents |
| :--- | :--- |
| `_posts/` | Source articles (EN + active locale subdirs; counts in `project-docs/facts.json`) |
| `_layouts/` | Page templates |
| `_data/` | Locale strings + taxonomy |
| `scripts/` | Build, generator, postbuild, and audit tooling |
| `tests/` | Unit + validation suites |
| `docs/` | Architecture, CI, security, publishing guides |
| `workers/` | Cloudflare edge router |
| `labs/` | Rust -> WebAssembly demos |
| `public/` | Build output (gitignored; deployed as a CI artifact) |
| `sigstore-bundles/` | Committed article signature bundles |

## Pipeline overview

Source files compile, translate, and pass security checks in a linear order of stages: markdown and locale strings in, optimised HTML, sitemaps, and feeds out.

```mermaid
%%{init: {'theme':'neutral'} }%%
flowchart TB
 subgraph SRC["Source (project-docs/facts.json)"]
 EN["_posts/*.md<br/><i>English articles</i>"]
 T["_posts/&lt;lang&gt;/*.md<br/><i>active translations</i>"]
 L["_layouts/*.html<br/><i>theme layouts</i>"]
 D["_data/i18n/&lt;lang&gt;/<br/><i>5 active locales</i>"]
 end

 subgraph SSG["SSG Compile"]
 COMP["ssg<br/>(Rust binary)"]
 end

 subgraph GEN["Generators (Python)"]
 BT["build_topics.py"]
 BR["build_translations"]
 BF["build_lang_feeds.py"]
 BA["build_agent_api.py"]
 end

 subgraph POST["Postbuild (Python)"]
 PB["postbuild.py<br/><i>per-page passes</i>"]
 end

 subgraph CI["CI Gates"]
 G["validation gates<br/>(pytest · Pa11y · CSP · RTL)"]
 end

 subgraph OUT["Output"]
 P["public/<br/><i>build-manifest.json</i>"]
 end

 EN --> COMP
 L --> COMP
 COMP --> BT
 D --> BR
 BR --> BF
 BF --> BA
 BA --> PB
 PB --> CI
 CI --> P
```

## Build stages

Six generator steps turn English source drafts into fully translated pages:

1. **Compile**: `ssg` renders the English pages from templates.
2. **Topics**: `build_topics.py` generates topic landing pages.
3. **Translate**: `build_translations.py` renders every active locale.
4. **Feeds**: `build_lang_feeds.py` writes RSS and Atom feeds.
5. **Agent API**: `build_agent_api.py` emits JSON feeds for crawlers and search tools.
6. **Postbuild**: `postbuild.py` runs the final per-page passes.

## Postbuild passes

`postbuild.py` orchestrates modular single-page passes under `scripts/postbuild/postbuild_lib/` that add author metadata, image dimensions, citation lists, sitemaps, and per-page CSP script hashes. Current script and gate counts are derived in [`project-docs/facts.json`](project-docs/facts.json). See [Postbuild Passes](docs/postbuild.md) for each pass.

## Internationalisation

Five languages are active on the live site: English, French, German, Spanish and Japanese. Thirty more are retired and answer 410 Gone (ADR-0015). The language registry (`scripts/lib/_lang_registry.py`) holds display names and switcher settings; locale strings live under `_data/i18n/<lang>/`.

`build_translations.py` runs locally to render every active non-English locale from the English page shell:

```mermaid
%%{init: {'theme':'neutral'} }%%
sequenceDiagram
 autonumber
 participant SSG as Static Site Generator
 participant FS as "public/<slug>/"
 participant BT as build_translations.py
 participant LR as _lang_registry.py
 participant J as "_data/i18n/<lang>/*.json"
 participant Out as "public/<lang>/"

 SSG->>FS: Emit English HTML
 BT->>LR: load_languages()
 loop for each active non-EN lang
 BT->>J: load strings, labels, …
 BT->>BT: build_chrome_patches(lang): auto-gen 30+ patches from strings.json
 BT->>FS: Read EN page shell
 BT->>BT: apply auto-gen + manual chrome patches
 BT->>BT: apply body patches (home or static)
 BT->>BT: rewrite EN slug links → <lang> slugs
 BT->>BT: set <html lang>, og:locale, JSON-LD inLanguage
 BT->>BT: inject hreflang block (one per indexed language + x-default)
 BT->>Out: write public/<lang>/<lang-slug>/index.html
 end
```

**Parity gates.** Seven checks confirm every active translation matches the reference English page count, author details, and structure. Any failure stops the build.

## Security

The site ships hybrid post-quantum TLS, a strict per-page Content-Security-Policy, Subresource Integrity on every asset, and signed Git commits. Inline scripts are allowed only by a build-time SHA-256 hash; supply-chain integrity rests on a CycloneDX SBOM and asset hashes; the edge preloads HSTS to block downgrades. See [Security](docs/security.md).

```mermaid
%%{init: {'theme':'neutral'} }%%
graph TB
 subgraph EXT["External"]
 V[/"Visitor"/]
 AI[/"AI crawler"/]
 ATK[/"Attacker"/]
 end

 subgraph EDGE["Cloudflare edge"]
 PQ["X25519MLKEM768"]
 CFW["lang-router Worker"]
 TR["Transform Rules"]
 CDN["CDN cache"]
 end

 V --> PQ
 AI --> PQ
 ATK --> PQ
 PQ --> CFW
 CFW --> TR
 TR --> CDN
```

## Edge routing Worker

A Cloudflare Worker (`workers/lang-router.js`) matches visitor `Accept-Language` headers to route to the preferred locale, and sets edge response headers for transport security, referrer policy, permissions, and framing.

## WASM labs

Rust crates compiled to WebAssembly power interactive, client-side demos. Each demo builds a standalone package that loads under a strict CSP. See [`labs/`](labs/).

## Discovery

Every page carries Schema.org JSON-LD (author, article type, breadcrumbs, FAQ entities, cited sources), validated on every build; every Article node is bound to the page's canonical URL. The site also publishes agent endpoints and text indices (`/api/agents/…`, `/feed.jsonl`, `/llms-full.txt`) so AI crawlers can parse content and enumerate articles and topics.

`llms.txt` is published but is not treated as a distribution channel: 2026
field data shows AI crawlers overwhelmingly skip it and fetch HTML directly,
and Google stated in June 2026 that it is not required for Search. The
surfaces that are demonstrably fetched: clean HTML, structured data, the
JSONL corpus and the per-article oEmbed endpoints, are where the effort goes.

## When not to use sebastienrousseau.com

This repository is designed specifically as a high-integrity research publication and static verification pipeline. Do not use this architecture for:

- **Dynamic Content Management**: If your site requires real-time editorial collaboration, inline drafting workflows, or user-submitted comments stored in a database, a static-site generator pipeline requires pre-compilation rather than request-time execution.
- **Client-Rendered Single-Page Apps**: The site delivers pre-rendered semantic HTML across five active languages (with English and human-reviewed French indexed under [ADR-0015](docs/adr/0015-url-freeze-and-english-only-index.md)) rather than hydrating dynamic client-side application states.
- **Private Authenticated Portals**: All assets are served through public content delivery networks (Cloudflare and GitHub Pages); user session stores and private relational databases require dedicated application backends.

## Development

```bash
./build.sh          # compile the full site to public/
./build.sh --serve  # build, then serve public/ on http://127.0.0.1:8000
make test           # run the unit suite
make verify         # full repo-integrity regression suite (mirrors CI)
```

Build, serve, inspect in the browser, and confirm the tests are green before pushing.

`make verify` is the one-command regression gate: it runs lint + type-check +
the complexity ratchet, the full build with its in-build gates (CSP, SRI, i18n
parity/hreflang, slug policy, search-index), the unit suite against the
freshly-built tree, then JSON-LD validation, a strict internal-link audit, and
SBOM generation: the same set CI enforces before deploy.

The build cleans `public/` first, so a local build and a CI build produce the
same tree; `make verify` therefore measures what CI measures. Run it after `make bootstrap` (which installs the current `ssg`).

## CI gates

Static analysis (ruff, mypy, complexity, duplication), the unit + validation suites, an internal-link audit, JSON-LD validation, a 7-shard Pa11y accessibility pass, visual regression, a byte-identical rebuild check, and Lighthouse all run on every pull request. A failing gate blocks the merge. On `main`, a post-deploy check asserts the live origin serves what the build produced. See [CI Gates](docs/ci.md).

The complexity gate covers all of `scripts/` and ratchets: current debt is
enumerated in `scripts/dev/complexity-allowlist.txt`, and the gate fails both
on anything new and on a stale entry, so the list cannot rot.

## Deployment

Pushing to `main` triggers CI, which builds the site, uploads `public/` as a Pages artifact, and publishes it with `actions/deploy-pages`. Cloudflare sits in front of the GitHub Pages origin as the CDN and edge-security layer.

## Documentation

Comprehensive guides and technical documentation:

- [User Guide](docs/daily-publishing.md): Daily publishing and editorial workflow.
- [Architecture](docs/architecture.md): Static compiler, generator stages, postbuild passes, and edge routing.
- [Development](DEVELOPMENT.md): Local toolchain setup, testing loops, and CI reproduction.
- [Security & Policies](SECURITY.md): Vulnerability reporting, security posture, and compliance.

## Stability guarantees

- **Semantic Versioning**: The build pipeline, generator interfaces, and JSON schema graphs adhere strictly to [Semantic Versioning 2.0.0](https://semver.org/).
- **URL Freeze and Indexing Policy**: Published article and hub URLs are frozen under [ADR-0015](docs/adr/0015-url-freeze-and-english-only-index.md) (`check_url_freeze.py` blocks unapproved moves). Search indexing is restricted to human-reviewed locales in `_data/seo/locale-indexing.json` (`en` and reviewed `fr`), with `de`, `es`, and `ja` published `noindex, follow` and 30 retired locales returning `410 Gone`.
- **Output Stability**: Generating the site from the same source tree with pinned toolchains produces byte-reproducible HTML and metadata, verified by CI's byte-identical rebuild check.
- **Toolchain Floor**: Pinned to Python 3.12, Node.js 22 LTS, and the pinned `ssg` compiler recorded in `.github/workflows/ci.yml`. Minimum supported versions are deprecated only across minor releases with a 30-day advance notice.

## Reuse

The pipeline works for a single-language site by disabling the active locales in the language registry; the translation scripts can then be removed. Customise `_layouts/` and the CSS to rebrand.

## Companion docs

**Project**

- [Governance](GOVERNANCE.md): roles, decision-making, bus factor, continuity
- [Roadmap](ROADMAP.md): what the next year holds, and what it deliberately does not
- [Code of Conduct](CODE_OF_CONDUCT.md)
- [Contributing](CONTRIBUTING.md)
- [Security policy](SECURITY.md)

**Technical**

- [Implementation Plan](docs/IMPLEMENTATION-PLAN.md)
- [Architecture](docs/architecture.md)
- [CI Gates](docs/ci.md)
- [Internationalisation](docs/i18n.md)
- [Packaging and Supply Chain](docs/packaging.md)
- [Postbuild Passes](docs/postbuild.md)
- [Publishing](docs/publishing.md)
- [Schemas](docs/schemas.md)
- [Security](docs/security.md)
- [Sigstore](docs/sigstore.md)
- [Daily Publishing](docs/daily-publishing.md)
- [SEO Spec](docs/web-performance-seo-spec.md)

## License

Licensed under [Apache-2.0 OR MIT](LICENSE). See [CHANGELOG.md](CHANGELOG.md) for release history.

<p align="right"><a href="#contents">Back to Top</a></p>
