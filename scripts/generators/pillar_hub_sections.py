#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Authority pillar-hub template sections (WP-G1) for the four flagship hubs.

Renders the answer-first 40-to-60-word summary, key-dates table with primary
sources, self-contained explainer sections, visible HTML FAQ (without FAQPage
JSON-LD rich-result markup), primary sources list, deterministic updated date,
and Formspree POST newsletter CTA for the four flagship ``/topics/<slug>/``
hubs while preserving their frozen URLs under ADR-0015.
"""

from __future__ import annotations

import html
from typing import TypedDict


class PillarSpec(TypedDict):
    summary: str
    key_dates: list[str]
    explainers: list[tuple[str, str]]
    faqs: list[tuple[str, str]]
    sources: list[tuple[str, str]]


PILLAR_HUB_SLUGS: tuple[str, ...] = (
    "iso-20022-payments",
    "post-quantum-cryptography",
    "ai-governance-regulation",
    "rust-open-source",
)

PILLAR_DATA: dict[str, PillarSpec] = {
    "iso-20022-payments": {
        "summary": (
            "ISO 20022 is the structured XML and data-dictionary standard governing "
            "cross-border correspondent payments, domestic RTGS clearing, and instant "
            "account-to-account rails. Following Swift CBPR+ coexistence completion in "
            "November 2025 and structured postal-address enforcement in November 2026, "
            "banks and corporate treasuries must validate schema rules, UETR identifiers, "
            "and party records end to end."
        ),
        "key_dates": [
            "2023-03-20|Swift CBPR+ and Eurosystem T2 live cutover to ISO 20022|Swift / ECB|ECB T2 System|https://www.ecb.europa.eu/paym/target/t2/html/index.en.html",
            "2023-06-19|CHAPS high-value sterling RTGS direct cutover to ISO 20022|Bank of England|BoE CHAPS|https://www.bankofengland.co.uk/payment-and-settlement/chaps",
            "2025-07-14|Fedwire Funds Service single-day cutover from FAIM to ISO 20022|Federal Reserve|Fedwire ISO 20022|https://www.frbservices.org/financial-services/wires/iso-20022-implementation-center",
            "2025-11-22|End of Swift CBPR+ MT/MX coexistence for payment instructions|Swift|Swift ISO 20022|https://www.swift.com/standards/iso-20022",
            "2026-11-14|Swift CBPR+ enforcement of structured or hybrid postal addresses|Swift / CPMI|Swift Standards|https://www.swift.com/standards/iso-20022",
        ],
        "explainers": [
            (
                "From format translation to native structured data",
                "Translating legacy MT payloads into ISO 20022 XML at a perimeter gateway "
                "preserves truncation and free-text ambiguity. Straight-through processing, "
                "sanctions screening precision, and automated ERP cash application require "
                "native structured party, postal-address, purpose-code, and UETR fields "
                "originating inside corporate treasury and core-banking systems.",
            ),
            (
                "End-to-end lifecycle across pain, pacs, and camt",
                "A single wholesale payment spans corporate initiation (pain.001 and "
                "pain.002), interbank clearing and return settlement (pacs.008, pacs.009, "
                "pacs.002, and pacs.004), and ledger reconciliation (camt.052, camt.053, "
                "and camt.054). Preserving EndToEndId and UUIDv4 UETR across every hop "
                "eliminates manual nostro and receivables repair.",
            ),
        ],
        "faqs": [
            (
                "What changed at the November 2026 Swift CBPR+ address milestone?",
                "Cross-border ISO 20022 payment messages must carry party postal addresses "
                "in fully structured fields or the permitted hybrid format combining "
                "structured town name (TwnNm) and ISO country code (Ctry), rather than "
                "unstructured free-text address lines alone.",
            ),
            (
                "How do pain.001 and pacs.008 relate in a corporate payment?",
                "A corporate debtor sends pain.001 to its account-servicing bank to request "
                "execution; once validated and funded, the bank emits pacs.008 across the "
                "interbank clearing rail or correspondent chain to settle with the "
                "beneficiary's bank.",
            ),
            (
                "Why is the UETR critical in wholesale ISO 20022 flows?",
                "The Unique End-to-End Transaction Reference is a 36-character lowercase "
                "UUIDv4 carried unchanged across Swift gpi, RTGS hops, status reports, "
                "returns, and camt.053 statements, allowing deterministic tracking.",
            ),
        ],
        "sources": [
            ("ISO 20022 Message Scheme", "https://www.iso20022.org/"),
            ("Swift ISO 20022 Programme", "https://www.swift.com/standards/iso-20022"),
            (
                "ECB T2 Wholesale System",
                "https://www.ecb.europa.eu/paym/target/t2/html/index.en.html",
            ),
            (
                "Bank of England CHAPS",
                "https://www.bankofengland.co.uk/payment-and-settlement/chaps",
            ),
            (
                "Fedwire ISO 20022 Center",
                "https://www.frbservices.org/financial-services/wires/iso-20022-implementation-center",
            ),
        ],
    },
    "post-quantum-cryptography": {
        "summary": (
            "Post-quantum cryptography replaces RSA and elliptic-curve key agreement and "
            "signatures with lattice-based and hash-based standards finalised by NIST in "
            "FIPS 203 (ML-KEM), FIPS 204 (ML-DSA), and FIPS 205 (SLH-DSA). Because "
            "adversaries harvest encrypted wholesale-payment archives today for future "
            "decryption, banks must build automated cryptographic inventories, deploy "
            "hybrid transport, and enforce crypto-agility before 2030."
        ),
        "key_dates": [
            "2024-08-13|NIST publishes final FIPS 203 (ML-KEM), FIPS 204 (ML-DSA), and FIPS 205 (SLH-DSA)|NIST|NIST FIPS 203|https://csrc.nist.gov/pubs/fips/203/final",
            "2024-09-24|G7 Cyber Expert Group advises financial institutions to inventory cryptography and plan PQC migration|G7 CEG|US Treasury G7|https://home.treasury.gov/news/press-releases/jy2613",
            "2024-11-12|NIST IR 8547 draft proposes 2030 deprecation and 2035 disallowance of quantum-vulnerable primitives|NIST|NIST IR 8547|https://csrc.nist.gov/pubs/ir/8547/ipd",
            "2025-03-20|UK NCSC sets 2028 discovery, 2031 priority migration, and 2035 full PQC completion milestones|UK NCSC|NCSC Timelines|https://www.ncsc.gov.uk/guidance/pqc-migration-timelines",
            "2025-09-01|EPAA publishes Quantum-Safe Payments white paper for payment operators and banks|EPAA|EPAA Working Group|https://emergingpaymentsasia.org/",
        ],
        "explainers": [
            (
                "Harvest-now-decrypt-later exposure on payment archives",
                "Confidentiality risk precedes a cryptographically relevant quantum computer "
                "whenever a recorded TLS session or archive carries data whose statutory or "
                "commercial sensitivity outlives the migration horizon. Deploying hybrid "
                "X25519 plus ML-KEM-768 transport closes the archival interception window "
                "immediately while retaining classical assurances.",
            ),
            (
                "Cryptographic Bills of Materials and interface agility",
                "Boards cannot govern unknown keys or hard-coded RSA calls scattered across "
                "microservices. Automated CycloneDX v1.6 CBOM discovery paired with policy-driven "
                "cryptographic abstraction layers lets engineering teams rotate algorithms and "
                "key sizes without core-ledger rewrites.",
            ),
        ],
        "faqs": [
            (
                "Which NIST post-quantum algorithms apply first to banking infrastructure?",
                "FIPS 203 ML-KEM protects transport confidentiality in hybrid TLS 1.3 "
                "handshakes against harvest-now-decrypt-later capture, while FIPS 204 ML-DSA "
                "and FIPS 205 SLH-DSA address code, PKI, and ledger digital signatures.",
            ),
            (
                "Why deploy hybrid key exchange during transition?",
                "Hybrid key exchange combines X25519 with ML-KEM so session confidentiality "
                "holds as long as either primitive remains unbroken, aligning with ANSSI, "
                "BSI, and FIPS transition profiles.",
            ),
            (
                "How should a bank board measure post-quantum migration progress?",
                "Track CBOM inventory completeness, long-lived harvest-now-decrypt-later "
                "exposure rate, critical-system FIPS 203/204 adoption rate, and the share "
                "of core applications behind abstracted crypto-agile interfaces.",
            ),
        ],
        "sources": [
            ("NIST FIPS 203 ML-KEM", "https://csrc.nist.gov/pubs/fips/203/final"),
            ("NIST FIPS 204 ML-DSA", "https://csrc.nist.gov/pubs/fips/204/final"),
            ("NIST IR 8547 Transition Draft", "https://csrc.nist.gov/pubs/ir/8547/ipd"),
            ("UK NCSC PQC Timelines", "https://www.ncsc.gov.uk/guidance/pqc-migration-timelines"),
            ("BIS Project Leap", "https://www.bis.org/publ/othp67.htm"),
        ],
    },
    "ai-governance-regulation": {
        "summary": (
            "AI governance in banking binds generative and autonomous agent workflows to "
            "model-risk and operational-resilience supervision under Federal Reserve SR 11-7, "
            "PRA SS1/23, EU DORA, and the EU AI Act. Defensible deployment requires per-agent "
            "least-privilege identity, deterministic policy gates, human-in-the-loop controls, "
            "immutable WORM audit logs, and workflow-level unit economics ready for "
            "supervisory examination."
        ),
        "key_dates": [
            "2011-04-04|Federal Reserve and OCC issue SR 11-7 supervisory guidance on Model Risk Management|Fed / OCC|Fed SR 11-7|https://www.federalreserve.gov/supervisionreg/srletters/sr1107.htm",
            "2023-05-17|Bank of England PRA publishes SS1/23 model risk management principles for banks|UK PRA|PRA SS1/23|https://www.bankofengland.co.uk/prudential-regulation/publication/2023/may/model-risk-management-principles-for-banks-ss",
            "2024-08-01|EU Artificial Intelligence Act (Regulation (EU) 2024/1689) enters into force|European Union|EUR-Lex AI Act|https://eur-lex.europa.eu/eli/reg/2024/1689/oj",
            "2025-01-17|EU Digital Operational Resilience Act (DORA) applies to financial entities|EU / ESAs|EUR-Lex DORA|https://eur-lex.europa.eu/eli/reg/2022/2554/oj",
            "2026-08-02|EU AI Act general application milestone for Annex III high-risk AI obligations|European Union|EUR-Lex 2024/1689|https://eur-lex.europa.eu/eli/reg/2024/1689/oj",
        ],
        "explainers": [
            (
                "The five-component control plane for autonomous banking workflows",
                "Foundation models are probabilistic components, not governance boundaries. "
                "Supervisable agent execution wraps every model invocation in dedicated "
                "OAuth service identities, deterministic schema validation, policy-as-code "
                "gates, write-once-read-many cryptographic audit traces, and a tested "
                "operational kill switch.",
            ),
            (
                "Third-party AI concentration and existing accountability regimes",
                "Even where regulators supervise without a standalone banking AI rulebook, "
                "senior-manager accountability, outsourcing rules, and DORA ICT concentration "
                "registers hold the regulated institution responsible for vendor-hosted models, "
                "prompts, and delegated decisions.",
            ),
        ],
        "faqs": [
            (
                "How do SR 11-7 and PRA SS1/23 apply to LLM and agentic workflows?",
                "Both frameworks require a complete model inventory, independent conceptual "
                "soundness validation, ongoing drift monitoring, and board-approved risk "
                "appetite covering in-house and vendor-supplied AI systems.",
            ),
            (
                "Which banking AI systems are high-risk under the EU AI Act?",
                "Annex III classifies AI systems evaluating creditworthiness or credit scores "
                "of natural persons (excluding financial-fraud detection) and certain "
                "insurance pricing systems as high-risk, triggering Article 12 logging.",
            ),
            (
                "What evidence does an examiner expect for an agent-assisted decision?",
                "An immutable trace recording the exact model version, system prompt, "
                "retrieved context, proposed tool payload, deterministic policy verdict, "
                "and human approver identity with timestamp.",
            ),
        ],
        "sources": [
            (
                "Federal Reserve SR 11-7",
                "https://www.federalreserve.gov/supervisionreg/srletters/sr1107.htm",
            ),
            (
                "Bank of England PRA SS1/23",
                "https://www.bankofengland.co.uk/prudential-regulation/publication/2023/may/model-risk-management-principles-for-banks-ss",
            ),
            ("EU AI Act (2024/1689)", "https://eur-lex.europa.eu/eli/reg/2024/1689/oj"),
            ("EU DORA (2022/2554)", "https://eur-lex.europa.eu/eli/reg/2022/2554/oj"),
            ("NIST AI RMF 1.0", "https://www.nist.gov/itl/ai-risk-management-framework"),
        ],
    },
    "rust-open-source": {
        "summary": (
            "Open-source financial infrastructure gives regulated banks inspectable, "
            "permissively licensed Rust and Python implementations for ISO 20022 messaging, "
            "bank-statement parsing, and NIST post-quantum primitives without proprietary "
            "lock-in. Meeting DORA third-party controls and EU Cyber Resilience Act duties "
            "requires reproducible builds, CycloneDX software bills of materials, SLSA "
            "provenance attestations, and Sigstore release verification."
        ),
        "key_dates": [
            "2024-04-09|OWASP CycloneDX v1.6 standardises unified SBOM and Cryptographic BOM schemas|OWASP / Ecma|CycloneDX 1.6|https://cyclonedx.org/specification/overview/",
            "2024-08-13|NIST FIPS 203 ML-KEM finalised for standards-aligned Rust KEM libraries|NIST|NIST FIPS 203|https://csrc.nist.gov/pubs/fips/203/final",
            "2024-12-10|EU Cyber Resilience Act (Regulation (EU) 2024/2847) enters into force|European Union|EUR-Lex CRA|https://eur-lex.europa.eu/eli/reg/2024/2847/oj",
            "2025-01-17|DORA ICT risk-management and supply-chain controls take effect across EU finance|European Union|EUR-Lex DORA|https://eur-lex.europa.eu/eli/reg/2022/2554/oj",
            "2026-09-11|EU Cyber Resilience Act Article 14 vulnerability reporting obligations apply|EU / ENISA|EUR-Lex 2024/2847|https://eur-lex.europa.eu/eli/reg/2024/2847/oj",
        ],
        "explainers": [
            (
                "Memory safety and deterministic parsing in financial pipelines",
                "Payment gateways, statement parsers, and cryptographic libraries sit directly "
                "on untrusted external byte streams. Writing core primitives in safe Rust with "
                "bounded allocations and zero undefined behaviour eliminates whole classes of "
                "memory-corruption vulnerabilities before audit.",
            ),
            (
                "Verifiable supply-chain provenance for regulated adoption",
                "Regulated procurement evaluates bus factor, licence clarity, and build "
                "integrity. Dual Apache-2.0 / MIT licensing, hash-pinned dependency locks, "
                "CycloneDX SBOMs, SLSA build-provenance attestations, and OpenSSF Scorecard "
                "checks allow banks to verify and vendor every release independently.",
            ),
        ],
        "faqs": [
            (
                "How do banks evaluate single-maintainer open-source libraries?",
                "Risk teams verify permissive Apache-2.0 or MIT licensing for internal "
                "forking, reproducible CI builds, signed SLSA provenance, CycloneDX SBOMs, "
                "zero open vulnerability alerts, and test coverage.",
            ),
            (
                "Why use Rust for financial parsers and post-quantum cryptography?",
                "Rust enforces compile-time memory and thread safety without garbage-collection "
                "pauses, supporting deterministic XML parsing, constant-time lattice arithmetic, "
                "and Python or WebAssembly bindings.",
            ),
            (
                "Where are this site's supply-chain artefacts published?",
                "Every deployment publishes a CycloneDX SBOM at /sbom.cdx.json, SLSA "
                "provenance verification commands on /trust/, and per-article Sigstore bundles.",
            ),
        ],
        "sources": [
            ("OWASP CycloneDX Specification", "https://cyclonedx.org/specification/overview/"),
            ("SLSA Framework", "https://slsa.dev/"),
            ("OpenSSF Scorecard", "https://scorecard.dev/"),
            ("Sigstore Artifact Signing", "https://www.sigstore.dev/"),
            ("EU Cyber Resilience Act", "https://eur-lex.europa.eu/eli/reg/2024/2847/oj"),
        ],
    },
}


def _esc(val: str) -> str:
    return html.escape(val, quote=True)


def _render_key_dates_table(rows: list[str]) -> str:
    parsed = [row.split("|", 4) for row in rows]
    body_rows = "".join(
        "<tr>"
        f'<td><time datetime="{_esc(dt)}">{_esc(dt)}</time></td>'
        f"<td>{_esc(ms)}</td><td>{_esc(auth)}</td>"
        f'<td><a href="{_esc(url)}" rel="noopener">{_esc(lbl)}</a></td>'
        "</tr>"
        for dt, ms, auth, lbl, url in parsed
    )
    return (
        '<section class="pillar-dates-section" aria-labelledby="pillar-dates-h">'
        '<h2 id="pillar-dates-h">Key regulatory and standards dates</h2>'
        '<div class="table-wrap"><table class="pillar-key-dates">'
        "<thead><tr>"
        '<th scope="col">Date</th><th scope="col">Milestone</th>'
        '<th scope="col">Authority</th><th scope="col">Primary source</th>'
        f"</tr></thead><tbody>{body_rows}</tbody></table></div></section>"
    )


def _render_explainers(explainers: list[tuple[str, str]]) -> str:
    return "".join(
        f'<section class="pillar-explainer" aria-labelledby="pillar-exp-{idx}">'
        f'<h2 id="pillar-exp-{idx}">{_esc(heading)}</h2>'
        f"<p>{_esc(prose)}</p></section>"
        for idx, (heading, prose) in enumerate(explainers, start=1)
    )


def _render_faq(faqs: list[tuple[str, str]]) -> str:
    items = "".join(f"<dt>{_esc(q)}</dt><dd>{_esc(a)}</dd>" for q, a in faqs)
    return (
        '<section class="pillar-faq" aria-labelledby="pillar-faq-h">'
        '<h2 id="pillar-faq-h">Frequently asked questions</h2>'
        f"<dl>{items}</dl></section>"
    )


def _render_sources(sources: list[tuple[str, str]]) -> str:
    items = "".join(
        f'<li><a href="{_esc(url)}" rel="noopener">{_esc(label)}</a></li>' for label, url in sources
    )
    return (
        '<section class="pillar-sources" aria-labelledby="pillar-sources-h">'
        '<h2 id="pillar-sources-h">Primary standards and regulatory sources</h2>'
        f"<ul>{items}</ul></section>"
    )


def _render_newsletter_cta(slug: str, title: str) -> str:
    input_id = f"pillar-email-{_esc(slug)}"
    return (
        '<section class="pillar-cta-section" aria-labelledby="pillar-cta-h">'
        f'<h2 id="pillar-cta-h">{_esc(title)} research briefings</h2>'
        "<p>Receive new primary-source analysis, tracker updates, and open-source "
        "releases directly by email. No spam; unsubscribe in one click.</p>"
        '<form class="ap-newsletter pillar-newsletter" '
        'action="https://formspree.io/f/xkgwopbd" method="post" '
        f'aria-label="{_esc(title)} newsletter signup">'
        f'<label for="{input_id}" class="visually-hidden">Email address</label>'
        '<div class="ap-newsletter-row">'
        f'<input id="{input_id}" type="email" name="email" required '
        'autocomplete="email" placeholder="you@example.com" />'
        f'<input type="hidden" name="_subject" value="Pillar subscriber: {_esc(slug)}" />'
        f'<input type="hidden" name="_resource" value="pillar-{_esc(slug)}" />'
        '<button type="submit">Subscribe</button>'
        "</div></form></section>"
    )


def is_pillar_hub(slug: str) -> bool:
    """Return True when ``slug`` is one of the four flagship WP-G1 pillar hubs."""
    return slug in PILLAR_DATA


def render_pillar_topic_body(
    slug: str, title: str, lede: str, cards: list[str], updated_iso: str
) -> str:
    """Render the full WP-G1 pillar template body for a flagship pillar hub."""
    spec = PILLAR_DATA[slug]
    return (
        '<section class="newsroom pillar-hub">'
        '<nav aria-label="Breadcrumb" class="topic-breadcrumb">'
        '<a href="/">Home</a> &middot; <a href="/topics/">Topics</a> &middot; '
        f"<span>{_esc(title)}</span></nav>"
        '<header class="newsroom-section-head">'
        '<p class="newsroom-kicker">AUTHORITY PILLAR HUB</p>'
        f"<h1>{_esc(title)}</h1>"
        f'<p class="topic-lede">{_esc(lede)}</p>'
        f'<p class="pillar-answer-summary">{_esc(spec["summary"])}</p>'
        f'<p class="pillar-updated">Updated <time datetime="{_esc(updated_iso)}">{_esc(updated_iso)}</time></p>'
        "</header>"
        + _render_key_dates_table(spec["key_dates"])
        + _render_explainers(spec["explainers"])
        + '<section class="pillar-cluster" aria-labelledby="pillar-cluster-h">'
        f'<h2 id="pillar-cluster-h">Cluster research and analysis ({len(cards)})</h2>'
        '<div class="newsroom-grid">'
        + "".join(cards)
        + "</div></section>"
        + _render_faq(spec["faqs"])
        + _render_sources(spec["sources"])
        + _render_newsletter_cta(slug, title)
        + "</section>"
    )
