<!-- SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau -->
<!-- SPDX-License-Identifier: Apache-2.0 OR MIT -->

# ADR-0018: Serve each project site from its own Worker

**Site:** sebastienrousseau.com
**Author:** Sebastien Rousseau
**Status:** Accepted
**Date:** 2026-12-28
**Related:** [ADR-0016](0016-worker-deployed-from-ci.md), [ADR-0017](0017-hash-only-csp.md), plan item P0.1, decision D30

---

## Context

GitHub Pages serves 98 project documentation sites under
`sebastienrousseau.com/<project>/`, because their repositories inherit this
site's custom domain. The main site has left Pages, but Pages cannot be
switched off while they depend on it, and its certificate for the domain
has expired.

## Decision

1. **One Worker per project**, `<project>-docs` in lowercase, with two
   routes on the zone: `/<project>` and `/<project>/*`. All run the same script,
   `workers/project-site.js`, over that project's own files.
2. **Projects keep building their own site.** `project-sites.yml` in this
   repository takes the Pages build each one uploads and deploys it. No
   project repository changes, and none holds a Cloudflare token.
3. **Only a successful run of the project's default branch, or of one of its
   version tags, counts.** Some projects publish their manual when they
   release. Pull requests, including forks with a branch named `main` or
   `v1.2.3`, upload an artifact of the same name; `find_build` refuses them.
4. **A project moves only after it matches.** Its build is compared with
   the live Pages site, then with a preview that has no route, then with
   the live address. If the last comparison fails, the Worker is deleted
   and Pages answers again.
5. **The list grows in batches**, in `workers/project-sites.json`.
6. **A page may run the scripts of its own build, and no others.** Projects
   sit under the site's policy (ADR-0017), which refuses inline scripts, so
   MkDocs search and mdBook pages failed. `collect` lists the SHA-256 of each
   page's inline scripts in `build.json`, and the Worker adds those to that
   page's `script-src`. `'wasm-unsafe-eval'` is added only for a build that
   ships WebAssembly. Without the list, the strict policy stays.

7. **A file over 25 MiB is stored compressed.** Cloudflare refuses larger
   static files, and Pumkin Raid's WebAssembly is 45 MiB (18 MiB compressed).
   `collect` moves such a file to `packed/`, and the Worker passes it on with
   `Content-Encoding: gzip` without unpacking it, which would cost too much CPU.

## Consequences

- A script runs on every request, as `lang-router` did before. Plain
  static assets were rejected: they redirect every `/page.html` address,
  which Sphinx sites link to throughout, and would need a copy of the
  security headers.
- The project routes win over `lang-router`'s, so its redirects and logs no
  longer cover these paths. The security headers are imported from it.
- GitHub keeps a Pages build for one day. A build missed for that long needs
  the project's docs run started again; `plan` names it in the log.
- A new docs build reaches the site within about six hours, not at once.
- Inline event handlers (`onclick=`) stay refused. Doxygen and Javadoc pages
  use some; allowing them would also need `'unsafe-hashes'`.
- Pages stays on in this repository until no project depends on it.
