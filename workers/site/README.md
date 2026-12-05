# workers/site

Configuration of `sebastienrousseau-site`, the Worker whose static assets
are the built site in `public/`. It has no route: `lang-router` (routed on
`sebastienrousseau.com/*`) reads pages from it through the `SITE` service
binding, and falls back to the GitHub Pages origin when the binding is
absent (`useOrigin` in `../edge-routes.js`).

- Deploy: the `site-worker` job in `.github/workflows/ci.yml`, after
  `finalise` on every push to `main`, once the `CLOUDFLARE_API_TOKEN`
  secret exists.
- Preview: `https://sebastienrousseau-site.team-rousseau-account.workers.dev/`.
- Cut over: `../wrangler.toml` declares the `SITE` service binding;
  deploy `lang-router` with `wrangler deploy` from `workers/` (a dashboard
  paste drops it, and `ASSETS`). Check it with
  `curl -sI https://sebastienrousseau.com/`: GitHub Pages' `via: 1.1
  varnish` header is gone once pages come from this Worker.
- Not found: this Worker answers a missing path with an empty 404
  (`not_found_handling: "none"`). For a GET or HEAD, lang-router then asks
  the GitHub Pages origin for the same path (`useOrigin` in
  `../edge-routes.js`), because Pages also serves the owner's project
  sites under this domain (`/pain001-lsp/`, `/pain001/`, ...), which are
  not in this Worker; Pages' 200 or redirect is passed through, redirects
  unfollowed. Only when Pages answers 404 too does lang-router serve the
  not-found page in the path's locale, else English, for pages and assets
  alike (`fetchOrigin`), as GitHub Pages answered. Other methods keep this
  Worker's 404.
- Roll back: delete the `[[services]]` block and deploy `lang-router`
  again, or `wrangler rollback` to the previous version.
