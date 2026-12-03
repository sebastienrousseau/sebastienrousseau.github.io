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
- Cut over: add the `SITE` service binding to `lang-router`
  (`[[services]]` in `../wrangler.toml`) and deploy it.
- Roll back: remove the binding and deploy `lang-router` again.
