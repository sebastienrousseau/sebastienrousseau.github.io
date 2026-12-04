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
  (`not_found_handling: "none"`). lang-router replaces it with the
  not-found page in the path's locale, else English, for pages and assets
  alike (`fetchOrigin` in `../edge-routes.js`), as GitHub Pages answered.
- Roll back: delete the `[[services]]` block and deploy `lang-router`
  again, or `wrangler rollback` to the previous version.
