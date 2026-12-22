// SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
// SPDX-License-Identifier: Apache-2.0 OR MIT

"use strict";

/**
 * Class to handle registration of a service worker.
 */
class ServiceWorkerSetup {
    /**
     * Constructor for the ServiceWorkerSetup class.
     * Checks if service workers are supported and initiates registration if they are.
     * If not, logs a warning to the console.
     */
    constructor() {
        // The worker precaches host-root paths (/, /offline/index.html, the
        // _csp/ assets), so it only works where this script is served from
        // the host root. A copy served under a sub-path, such as the theme
        // gallery's demo, skips registration instead of requesting a /sw.js
        // that host does not have. Read while this script is executing:
        // document.currentScript is null once the load event fires.
        const script = document.currentScript;
        this.rootServed = !script || new URL("sw.js", script.src).pathname === "/sw.js";
        if (!this.rootServed) return;
        if ("serviceWorker" in navigator) {
            // Deferring service worker registration until after the page has loaded.
            window.addEventListener('load', () => {
                this.registerServiceWorker();
            });
        } else {
            console.warn("Service workers are not supported by this browser");
        }
    }

    /**
     * Method to register a service worker.
     * Logs a success message with the registration scope if registration succeeds,
     * or an error message if registration fails.
     * Also checks for a new service worker installation and triggers an update if found.
     */
    registerServiceWorker() {
        // Whether a worker already controlled this page before registration.
        // A first visit has none; the worker that installs then claims the
        // page, which fires controllerchange, and reloading for that would
        // load every first view twice. Only a replaced worker warrants it.
        const hadController = Boolean(navigator.serviceWorker.controller);
        navigator.serviceWorker.register("/sw.js", {scope: './'})
            .then(registration => {
                console.log("ServiceWorker registration successful with scope: ", registration.scope);

                // If there's no controller, this page wasn't loaded via a service worker, so they're looking at the latest version.
                // Exit early
                if (!navigator.serviceWorker.controller) return;

                // If there's a worker waiting, that means a new version has been found and the waiting worker can be updated
                if (registration.waiting) {
                    this.updateServiceWorker(registration.waiting);
                    return;
                }

                // If there's a worker installing, track its progress. If it becomes "installed", we can update the service worker.
                if (registration.installing) {
                    this.trackInstallingWorker(registration.installing);
                    return;
                }

                // If none of the above, then listen for new installing workers arriving.
                // If one arrives, track its progress.
                // If it becomes "installed", our service worker code can be updated.
                registration.addEventListener('updatefound', () => {
                    this.trackInstallingWorker(registration.installing);
                });
            })
            .catch(error => {
                console.error("ServiceWorker registration failed: ", error);
            });

        // Ensure refresh is only called once.
        // This works around a bug in "force update on reload".
        let refreshing;
        navigator.serviceWorker.addEventListener('controllerchange', () => {
            if (refreshing || !hadController) return;
            window.location.reload();
            refreshing = true;
        });
    }

    /**
     * Sends a 'skipWaiting' message to a service worker indicating that it should activate immediately.
     * @param {ServiceWorker} worker - The service worker that should be updated.
     */
    updateServiceWorker(worker) {
        worker.postMessage({action: 'skipWaiting'});
    }

    /**
     * Listens for a state change on a service worker. If the state becomes 'installed',
     * this means the service worker is ready to take over from the current one.
     * Call updateServiceWorker() to trigger the new service worker to become active immediately.
     * @param {ServiceWorker} worker - The service worker that is being installed.
     */
    trackInstallingWorker(worker) {
        worker.addEventListener('statechange', () => {
            if (worker.state === 'installed') {
                this.updateServiceWorker(worker);
            }
        });
    }
}

// Create an instance of the ServiceWorkerSetup class and attach it to the global window object.
// This makes the instance accessible from anywhere in your code that has access to the global scope.
window.serviceWorkerSetup = new ServiceWorkerSetup();

/**
 * Fetches the webfonts once a page has loaded, for the views after it.
 *
 * A first view paints in the metric-matched system faces, so no font
 * download sits between the visitor and the first paint. After `load`,
 * this asks the browser for the three families (the latin files, the
 * ones every page uses), and once all three are in the HTTP cache it
 * records "wf"; theme-init.js then adds .wf to <html> before the next
 * page paints, and the stylesheet switches to the webfonts there. The
 * current page is never switched, so nothing reflows under the reader.
 */
(function warmWebfonts() {
    var root = document.documentElement;
    if (root.classList.contains("wf") || !document.fonts || !document.fonts.load) {
        return;
    }
    function warm() {
        Promise.all([
            document.fonts.load('400 1em "Newsreader"'),
            document.fonts.load('400 1em "Inter"'),
            document.fonts.load('400 1em "JetBrains Mono"')
        ]).then(function (sets) {
            var all = sets.every(function (faces) { return faces.length > 0; });
            if (!all) return;
            try {
                localStorage.setItem("wf", "1");
            } catch (e) {
                /* Storage disabled: every view stays in the system faces. */
            }
        }).catch(function () {
            /* Offline or blocked: stay in the system faces. */
        });
    }
    if (document.readyState === "complete") {
        warm();
    } else {
        window.addEventListener("load", warm);
    }
})();

/**
 * On-site search bootstrap (DX plan Phase 2, ADR-0010).
 *
 * The search runtime (/search.js + /search.css) is LAZY-LOADED on first
 * invocation only: Cmd/Ctrl-K, a click on the in-nav .ap-search button, or
 * landing on the /search page, so it adds 0 to initial LCP everywhere else.
 * Both assets are same-origin (script-src/style-src 'self'); no inline handlers,
 * no CSP change. With JS off, the nav button is inert and /search shows its
 * static fallback: progressive enhancement preserved.
 */
(function () {
    var loading = null;

    function injectOnce(tag, attrs) {
        var el = document.createElement(tag);
        for (var k in attrs) if (attrs.hasOwnProperty(k)) el.setAttribute(k, attrs[k]);
        document.head.appendChild(el);
        return el;
    }

    // Returns a promise that resolves once /search.js has booted.
    function ensureSearch() {
        if (window.SiteSearch) return Promise.resolve();
        if (loading) return loading;
        loading = new Promise(function (resolve) {
            document.addEventListener("sitesearch:ready", function () { resolve(); }, { once: true });
            injectOnce("link", { rel: "stylesheet", href: "/search.css" });
            injectOnce("script", { src: "/search.js", defer: "" });
        });
        return loading;
    }

    function openSearch() {
        if (window.SiteSearch) {
            window.SiteSearch.open();
            return;
        }
        // Remember the intent so /search.js opens as soon as it boots.
        window.__ssPendingOpen = true;
        ensureSearch().then(function () {
            if (window.__ssPendingOpen && window.SiteSearch) {
                window.__ssPendingOpen = false;
                window.SiteSearch.open();
            }
        });
    }

    // Nav search button → open the command palette.
    document.addEventListener("click", function (event) {
        var trigger = event.target.closest && event.target.closest(".ap-search");
        if (!trigger) return;
        event.preventDefault();
        openSearch();
    });

    // Cmd/Ctrl-K anywhere (except while typing into another field, where the OS
    // shortcut shouldn't be hijacked mid-entry unless it's our own input).
    document.addEventListener("keydown", function (event) {
        var k = event.key;
        if ((event.metaKey || event.ctrlKey) && (k === "k" || k === "K")) {
            event.preventDefault();
            openSearch();
        }
    });

    // The /search page self-enhances: eagerly (but idle) load the runtime so the
    // page turns into a live search box without a click. Still off the LCP path.
    if (document.getElementById("search-page")) {
        var idle = window.requestIdleCallback || function (fn) { return setTimeout(fn, 200); };
        idle(function () { ensureSearch(); });
    }
})();

/**
 * Listing filter: `/articles/` page <select>s update data-filter-*
 * attributes on the .tag-landing-list container. CSS in the layout
 * uses attribute selectors to hide non-matching cards. Empty value
 * means "show all". Updates a counter + empty-state marker so screen
 * readers can announce the filtered count.
 */
document.addEventListener("change", function (event) {
    var target = event.target;
    if (!target || target.tagName !== "SELECT") return;
    var which = target.getAttribute("data-filter-target");
    if (!which) return;
    // Navigate-mode selects (e.g. Year on the paged listing) jump to a
    // dedicated archive URL instead of mutating filter attributes:
    // see _render_filter_form() for why.
    if (target.getAttribute("data-filter-mode") === "navigate") {
        // Both the base path and the option value are DOM-sourced, so both are
        // validated against strict allow-lists before they reach location.href:
        // a crafted attribute or option value can never inject a URL
        // (js/xss-through-dom). Either failing its check falls back to the
        // safe default listing.
        var base = target.getAttribute("data-navigate-base") || "/articles";
        var v = target.value;
        // Each DOM value is used only inside the branch where its allow-list
        // test passed, so no unchecked text can reach the URL. The base must
        // be a single-slash site-relative path whose first character is
        // alphanumeric: this rejects protocol-relative ("//host") and scheme
        // ("javascript:") URLs that the previous ^\/[a-z0-9/-]+$ allowed.
        var dest = "/articles/";
        if (/^\/[a-z0-9][a-z0-9/-]*$/.test(base)) {
            dest = base + "/";
        }
        if (/^[a-z0-9-]+$/.test(v)) {
            dest += v + "/";
        }
        window.location.assign(dest);
        return;
    }
    var list = document.querySelector(".tag-landing-list");
    if (!list) return;
    if (target.value) {
        list.setAttribute("data-filter-" + which, target.value);
    } else {
        list.removeAttribute("data-filter-" + which);
    }
    // Empty-state: after each filter change, count VISIBLE cards via
    // getBoundingClientRect (cheaper than getComputedStyle); flip a
    // marker that the CSS shows in a sibling `.listing-empty` block.
    var visible = 0;
    Array.prototype.forEach.call(list.children, function (card) {
        if (card.offsetParent !== null) visible++;
    });
    if (visible === 0) {
        list.setAttribute("data-empty", "1");
    } else {
        list.removeAttribute("data-empty");
    }
    var counter = document.getElementById("listing-count");
    if (counter) {
        counter.textContent = visible;
    }
});

/**
 * Action-rail "Save PDF": a [data-print] button that opens the browser
 * print dialog. The @media print stylesheet (transparent inline code,
 * sources-as-footnotes, links shown inline) lays the article out for
 * "Save as PDF"; no server renders PDFs.
 */
document.addEventListener("click", function (event) {
    var trigger = event.target.closest("[data-print]");
    if (!trigger) return;
    event.preventDefault();
    window.print();
});

/**
 * Copy-to-clipboard handler: single delegate for every [data-copy]
 * button inside the cite popover (BibTeX / RIS / Vancouver / Chicago /
 * APA) and the reuse / republish panel. The target is the CSS selector
 * in data-copy, typically "#cite-bibtex" or "#reuse-attribution". On
 * success we flip data-copied="1" for 2s so the CSS can render a
 * "Copied ✓" affordance; on failure (Clipboard API unavailable,
 * insecure context) we fall back to a transient textarea + execCommand.
 */
document.addEventListener("click", function (event) {
    var btn = event.target.closest("[data-copy]");
    if (!btn) return;
    event.preventDefault();
    var target = document.querySelector(btn.getAttribute("data-copy"));
    if (!target) return;
    var text = target.innerText || target.textContent || "";
    var done = function () {
        btn.setAttribute("data-copied", "1");
        setTimeout(function () { btn.removeAttribute("data-copied"); }, 2000);
    };
    if (navigator.clipboard && window.isSecureContext) {
        navigator.clipboard.writeText(text).then(done).catch(function () {
            fallbackCopy(text, done);
        });
    } else {
        fallbackCopy(text, done);
    }
});

/**
 * Per-card "Copy link": every .card-share-rail emits a
 * <button data-copy-link="https://…/<slug>/"> so readers can paste the
 * canonical URL anywhere. Same Clipboard API + textarea fallback as the
 * cite popover handler above. data-copied="1" flips for 2s so CSS can
 * render a "Copied ✓" affordance on top of the icon.
 */
document.addEventListener("click", function (event) {
    var btn = event.target.closest("[data-copy-link]");
    if (!btn) return;
    event.preventDefault();
    var text = btn.getAttribute("data-copy-link");
    if (!text) return;
    var done = function () {
        btn.setAttribute("data-copied", "1");
        setTimeout(function () { btn.removeAttribute("data-copied"); }, 2000);
    };
    if (navigator.clipboard && window.isSecureContext) {
        navigator.clipboard.writeText(text).then(done).catch(function () {
            fallbackCopy(text, done);
        });
    } else {
        fallbackCopy(text, done);
    }
});

function fallbackCopy(text, done) {
    var ta = document.createElement("textarea");
    ta.value = text;
    ta.setAttribute("readonly", "");
    ta.style.cssText = "position:fixed;top:-9999px;left:-9999px";
    document.body.appendChild(ta);
    ta.select();
    try { document.execCommand("copy"); done(); }
    catch (err) { console.warn("copy fallback failed", err); }
    document.body.removeChild(ta);
}

/**
 * Back-to-top floating button. Reveals after the user scrolls past one viewport
 * height and scrolls smoothly to the top on click.
 */
(function () {
    "use strict";
    var btn = document.querySelector(".ap-totop");
    if (!btn) return;
    btn.removeAttribute("hidden");
    var threshold = function () { return window.innerHeight; };
    var onScroll = function () {
        btn.classList.toggle("is-visible", window.scrollY > threshold());
    };
    // No initial call: reading scrollY here forced a layout of the whole page
    // during start-up, and a restored scroll position fires a scroll event.
    window.addEventListener("scroll", onScroll, { passive: true });
    btn.addEventListener("click", function () {
        var reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
        window.scrollTo({ top: 0, behavior: reduced ? "auto" : "smooth" });
    });
})();

/**
 * IntersectionObserver-driven fade-up on first scroll-in for any element with
 * the .reveal class. Respects prefers-reduced-motion (the CSS handles that;
 * we still set is-in so the element is visible).
 */
(function () {
    "use strict";
    var targets = document.querySelectorAll(".reveal");
    if (!targets.length) return;
    if (typeof IntersectionObserver !== "function") {
        targets.forEach(function (el) { el.classList.add("is-in"); });
        return;
    }
    var io = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
            if (entry.isIntersecting) {
                entry.target.classList.add("is-in");
                io.unobserve(entry.target);
            }
        });
    }, { rootMargin: ["0px", "0px", "-10%", "0px"].join(String.fromCharCode(32)), threshold: 0.05 });
    targets.forEach(function (el) { io.observe(el); });
})();

/**
 * Scroll-reveal for [data-reveal] elements (Apple-HIG primitive).
 * Fades + slides up on first intersection. Separate from .reveal so the
 * existing landing-page reveal-on-scroll behaviour stays untouched.
 */
(function () {
    "use strict";
    var targets = document.querySelectorAll("[data-reveal]");
    if (!targets.length) return;
    if (typeof IntersectionObserver !== "function") {
        targets.forEach(function (el) { el.classList.add("is-revealed"); });
        return;
    }
    var io = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
            if (entry.isIntersecting) {
                entry.target.classList.add("is-revealed");
                io.unobserve(entry.target);
            }
        });
    }, { rootMargin: ["0px", "0px", "-8%", "0px"].join(String.fromCharCode(32)), threshold: 0.08 });
    targets.forEach(function (el) { io.observe(el); });
})();

/**
 * Colour-scheme control: three states, not two. "system" is the absence of
 * data-theme, so a visitor can hand the choice back to the operating system;
 * light and dark are set explicitly and persisted. theme-init.js restores a
 * persisted choice in <head> before paint. The control is #mode-toggle with
 * a #mode-state text that announces the current state; the icon is drawn by
 * CSS so its box exists before this deferred script runs. The
 * meta[name="theme-color"] tags are media-scoped, so no sync is needed.
 */
(function () {
    "use strict";

    var ORDER = ["system", "light", "dark"];

    function announce(message) {
        var live = document.getElementById("ap-live");
        if (!live) {
            live = document.createElement("div");
            live.id = "ap-live";
            live.setAttribute("role", "status");
            live.setAttribute("aria-live", "polite");
            live.setAttribute("aria-atomic", "true");
            live.className = "visually-hidden";
            document.body.appendChild(live);
        }
        // Clear then set, so the same message is re-announced on repeat toggles.
        live.textContent = "";
        setTimeout(function () {
            live.textContent = message;
        }, 16);
    }

    function currentMode() {
        var set = document.documentElement.getAttribute("data-theme");
        return set === "light" || set === "dark" ? set : "system";
    }

    function labelFor(mode, btn, state) {
        if (mode === "system") {
            return (state && state.getAttribute("data-label-system")) || "System";
        }
        return btn.getAttribute("data-label-" + mode) || (mode === "light" ? "Light theme" : "Dark theme");
    }

    function setMode(mode, announceIt) {
        if (mode === "system") {
            document.documentElement.removeAttribute("data-theme");
            try { localStorage.removeItem("theme"); } catch (e) { /* storage disabled */ }
        } else {
            document.documentElement.setAttribute("data-theme", mode);
            try { localStorage.setItem("theme", mode); } catch (e) { /* storage disabled */ }
        }
        var btn = document.getElementById("mode-toggle");
        if (!btn) return;
        var state = document.getElementById("mode-state");
        var label = labelFor(mode, btn, state);
        if (state) state.textContent = label;
        // Localised pages carry their own templates; English is the fallback.
        var ariaTpl = btn.getAttribute("data-aria-template") || "Colour scheme: {label}";
        var onTpl = btn.getAttribute("data-announce-template") || "{label} on.";
        btn.setAttribute("aria-label", ariaTpl.replace("{label}", label));
        if (announceIt) announce(onTpl.replace("{label}", label));
    }

    setMode(currentMode(), false);

    document.addEventListener("click", function (event) {
        var btn = event.target.closest("#mode-toggle");
        if (!btn) return;
        event.preventDefault();
        setMode(ORDER[(ORDER.indexOf(currentMode()) + 1) % ORDER.length], true);
    });
})();

/**
 * Spotify players load on request. The playlist layout ships a link per
 * player (the playlist on Spotify, usable without JavaScript); a click swaps
 * it for the embed it describes, so the page carries no third-party frame
 * until the visitor asks for one.
 */
(function () {
    "use strict";
    // Only a Spotify playlist id is taken from the page; the embed URL is
    // built from a fixed origin, so no attribute value ever becomes a frame
    // source (a javascript: or foreign URL in the markup cannot load).
    var PLAYLIST = /^https:\/\/open\.spotify\.com\/playlist\/([A-Za-z0-9]{22})$/;
    document.addEventListener("click", function (event) {
        var link = event.target.closest(".pl-frame-load");
        if (!link) return;
        var match = PLAYLIST.exec(link.getAttribute("href") || "");
        if (!match) return;
        event.preventDefault();
        var frame = document.createElement("iframe");
        frame.className = "pl-frame";
        frame.src = "https://open.spotify.com/embed/playlist/" + match[1] + "?utm_source=generator&theme=0";
        frame.width = "100%";
        frame.height = link.getAttribute("data-height") || "152";
        frame.title = link.getAttribute("data-title") || "Spotify player";
        frame.setAttribute("allow", "autoplay; clipboard-write; encrypted-media; fullscreen; picture-in-picture");
        frame.setAttribute("loading", "lazy");
        link.replaceWith(frame);
        frame.focus();
    });
})();

/**
 * Reading progress bar: sticky 2px line at the top of the viewport that
 * fills as the user scrolls through the article body. Renders only on
 * pages with substantive <main.content>; nav/listing pages opt out.
 */
(function readingProgress() {
    "use strict";
    var main = document.querySelector("main.content");
    if (!main) return;
    var minHeight = window.innerHeight * 1.5;
    if (main.offsetHeight < minHeight) return;

    var bar = document.createElement("div");
    bar.className = "reading-progress";
    bar.setAttribute("role", "progressbar");
    bar.setAttribute("aria-label", "Reading progress");
    bar.setAttribute("aria-valuemin", "0");
    bar.setAttribute("aria-valuemax", "100");
    bar.setAttribute("aria-valuenow", "0");
    document.body.appendChild(bar);

    var ticking = false;
    function update() {
        var rect = main.getBoundingClientRect();
        var totalScroll = rect.height - window.innerHeight;
        var current = Math.min(Math.max(-rect.top, 0), totalScroll);
        var pct = totalScroll > 0 ? (current / totalScroll) * 100 : 0;
        bar.style.transform = "scaleX(" + (pct / 100) + ")";
        bar.setAttribute("aria-valuenow", Math.round(pct));
        ticking = false;
    }
    function schedule() {
        if (!ticking) {
            window.requestAnimationFrame(update);
            ticking = true;
        }
    }
    window.addEventListener("scroll", schedule, { passive: true });
    window.addEventListener("resize", schedule, { passive: true });
    update();
})();

/**
 * Language selector: wires up the .ap-lang button + flag-grid menu in
 * the nav.
 *   - Reflects the current language on the toggle (globe + code).
 *   - Marks the current language item with aria-current="true".
 *   - Active live languages (those with real /{lang}/ routes) get their
 *     hrefs rewired to the per-page hreflang alternate when one exists.
 *   - Disabled placeholder languages stay non-clickable.
 *   - Toggle: button click + outside-click close + Escape close.
 */
(function langSelector() {
    "use strict";
    var box = document.querySelector(".ap-lang");
    if (!box) return;
    var toggle = box.querySelector(".ap-lang-toggle");
    var menu = box.querySelector(".ap-lang-menu");
    if (!toggle || !menu) return;

    var current = (document.documentElement.getAttribute("lang") || "en").slice(0, 2).toLowerCase();
    var items = box.querySelectorAll(".ap-lang-item");
    items.forEach(function (a) {
        var lang = a.getAttribute("data-lang");
        if (lang === current || lang.indexOf(current + "-") === 0) {
            a.setAttribute("aria-current", "true");
            a.classList.add("active");
        }
        // Per-page hreflang override (live links only: placeholders
        // are <span> with no href and aria-disabled, skipped here).
        // Extract just the pathname so the link is origin-relative:
        // a localhost click shouldn't navigate to prod.
        if (a.tagName !== "A") return;
        var alt = document.querySelector(
            'link[rel="alternate"][hreflang="' + lang + '"]'
        );
        if (!alt) return;
        try {
            var url = new URL(alt.getAttribute("href"), window.location.href);
            a.setAttribute("href", url.pathname + url.search + url.hash);
        } catch (err) {
            a.setAttribute("href", alt.getAttribute("href"));
        }
    });
    // Visible label + aria-label come from the SSR + chrome patches:
    // JS leaves them alone.

    function setOpen(open) {
        if (open) {
            menu.removeAttribute("hidden");
            toggle.setAttribute("aria-expanded", "true");
        } else {
            menu.setAttribute("hidden", "");
            toggle.setAttribute("aria-expanded", "false");
        }
    }

    toggle.addEventListener("click", function (e) {
        e.stopPropagation();
        setOpen(toggle.getAttribute("aria-expanded") !== "true");
    });
    document.addEventListener("click", function (e) {
        if (toggle.getAttribute("aria-expanded") !== "true") return;
        if (!box.contains(e.target)) setOpen(false);
    });
    document.addEventListener("keydown", function (e) {
        if (e.key === "Escape" && toggle.getAttribute("aria-expanded") === "true") {
            setOpen(false);
            toggle.focus();
        }
    });
})();

/**
 * Pre-fill the contact form from URL query parameters. The footer
 * newsletter widget submits as GET to /contact/?email=…&subject=newsletter
 * &message=…, so on arrival we pull those values into the matching
 * form fields and focus the Name field (the only one not pre-filled).
 * The contact form's own reCAPTCHA flow then takes over from there:
 * no AJAX shenanigans, no formspree interstitial, no tracker-blocker
 * conflicts. Acts only on the contact page (or any page hosting the
 * full ap-form contact form); silently no-ops elsewhere.
 */
(function contactPrefill() {
    "use strict";
    var form = document.querySelector("form.ap-form");
    if (!form) return;
    var params = new URLSearchParams(window.location.search);
    var email = params.get("email");
    var subject = params.get("subject");
    var message = params.get("message");
    if (!email && !subject && !message) return;
    if (email) {
        var emailEl = form.querySelector('input[name="email"]');
        if (emailEl) emailEl.value = email;
    }
    if (subject) {
        var subjectEl = form.querySelector('select[name="subject"]');
        if (subjectEl) {
            var match = Array.prototype.find.call(
                subjectEl.options,
                function (opt) { return opt.value === subject; }
            );
            if (match) subjectEl.value = subject;
        }
    }
    if (message) {
        var messageEl = form.querySelector('textarea[name="message"]');
        if (messageEl && !messageEl.value) messageEl.value = message;
    }
    var nameEl = form.querySelector('input[name="name"]');
    if (nameEl) nameEl.focus();
    // Strip the query string from the address bar so a refresh doesn't
    // re-prefill and the URL stays canonical.
    if (history && typeof history.replaceState === "function") {
        history.replaceState({}, "", window.location.pathname + window.location.hash);
    }
})();

/**
 * Lazy-load Google reCAPTCHA only when the visitor engages the contact
 * form. api.js is ~800 KB of third-party JS that otherwise loads on every
 * /contact/ view, pushing LCP to ~2.7 s (Lighthouse 0.75). Injecting it on
 * first focus/pointer keeps the widget ready before submit while removing it
 * from the initial load. api.js auto-renders any .g-recaptcha element once it
 * boots; same www.google.com script-src the eager tag used, so no CSP change.
 */
(function recaptchaLazy() {
    "use strict";
    var box = document.querySelector(".g-recaptcha");
    if (!box) return;
    // A site key is 40 characters starting "6L". A copy of the theme ships a
    // placeholder, for which Google can only render an error widget.
    if (!/^6L[0-9A-Za-z_-]{38}$/.test(box.getAttribute("data-sitekey") || "")) return;
    // Tab moves focus into the widget's cross-origin frame, and the browser
    // does not scroll this page for that, so a widget below the fold took
    // focus out of sight (WCAG 2.4.11). Bring it into view on focus.
    box.addEventListener("focusin", function () {
        box.scrollIntoView({ block: "nearest" });
    });
    var form = box.closest("form") || document;
    var loaded = false;
    var load = function () {
        if (loaded) return;
        loaded = true;
        var s = document.createElement("script");
        s.src = "https://www.google.com/recaptcha/api.js";
        s.async = true;
        s.defer = true;
        document.head.appendChild(s);
    };
    form.addEventListener("focusin", load, { once: true });
    form.addEventListener("pointerdown", load, { once: true });
})();

/**
 * Mermaid theme, written against the site's colour tokens so a diagram
 * follows the light/dark toggle without being redrawn. The page CSP
 * (style-src 'self') drops every <style> element and style attribute
 * Mermaid writes, so these rules, and Mermaid's own per-diagram rules,
 * are adopted as constructed stylesheets, which style-src does not cover.
 */
var MERMAID_CSS = [
    // The layout's `main.content pre` rule paints a code-block card; a
    // diagram sits flush on the page instead, centred in the column.
    "pre.mermaid { background: transparent !important; border: 0 !important; padding: 0 !important; margin: 32px auto !important; width: 100% !important; overflow-x: auto; text-align: center; }",
    "pre.mermaid svg { max-width: 100%; height: auto; fill: var(--ink) !important; color: var(--ink); }",
    // Flowchart: nodes, labels, edges and subgraphs.
    "pre.mermaid .node rect, pre.mermaid .node circle, pre.mermaid .node ellipse, pre.mermaid .node path { fill: var(--card) !important; stroke: var(--border) !important; stroke-width: 1px !important; }",
    "pre.mermaid .node polygon { fill: var(--bg-alt) !important; stroke: var(--accent) !important; stroke-width: 1px !important; }",
    "pre.mermaid .node [style*='--tone'] { fill: color-mix(in srgb, var(--tone) 18%, var(--card)) !important; stroke: color-mix(in srgb, var(--tone) 65%, var(--ink)) !important; }",
    "pre.mermaid .node .label, pre.mermaid .nodeLabel, pre.mermaid .node text { color: var(--ink) !important; fill: var(--ink) !important; }",
    "pre.mermaid .flowchart-link, pre.mermaid .edgePath .path { stroke: var(--ink-mute) !important; stroke-width: 1.5px !important; fill: none !important; }",
    "pre.mermaid marker path, pre.mermaid .arrowheadPath, pre.mermaid .marker { fill: var(--ink-mute) !important; stroke: var(--ink-mute) !important; }",
    "pre.mermaid .edgeLabel, pre.mermaid .edgeLabel p, pre.mermaid .edgeLabel span, pre.mermaid .edgeLabel div { color: var(--ink-soft) !important; background-color: var(--bg) !important; }",
    "pre.mermaid .edgeLabel rect, pre.mermaid .labelBkg { fill: var(--bg) !important; background-color: var(--bg) !important; opacity: 1 !important; }",
    "pre.mermaid .cluster rect { fill: none !important; stroke: var(--border) !important; stroke-dasharray: 4 3; }",
    "pre.mermaid .cluster .nodeLabel, pre.mermaid .cluster-label span { color: var(--ink-mute) !important; }",
    // Sequence diagrams.
    "pre.mermaid .actor, pre.mermaid rect.actor { fill: var(--card) !important; stroke: var(--border) !important; }",
    "pre.mermaid text.actor, pre.mermaid text.actor tspan, pre.mermaid .actor-man text { fill: var(--ink) !important; stroke: none !important; }",
    "pre.mermaid .actor-line, pre.mermaid .actor-man line, pre.mermaid .actor-man circle { stroke: var(--border) !important; fill: none !important; }",
    "pre.mermaid .messageLine0, pre.mermaid .messageLine1 { stroke: var(--ink-mute) !important; fill: none !important; }",
    "pre.mermaid .messageText, pre.mermaid .loopText, pre.mermaid .loopText tspan, pre.mermaid .labelText, pre.mermaid .labelText tspan, pre.mermaid .noteText, pre.mermaid .noteText tspan { fill: var(--ink) !important; stroke: none !important; }",
    "pre.mermaid .labelBox { fill: var(--bg-alt) !important; stroke: var(--border) !important; }",
    "pre.mermaid .loopLine { stroke: var(--border) !important; fill: none !important; }",
    "pre.mermaid .note { fill: var(--bg-alt) !important; stroke: var(--border) !important; }",
    "pre.mermaid .activation0, pre.mermaid .activation1, pre.mermaid .activation2 { fill: var(--bg-alt) !important; stroke: var(--border) !important; }",
    "pre.mermaid circle.sequenceNumber, pre.mermaid marker[id$='sequencenumber'] circle { fill: var(--accent) !important; stroke: none !important; }",
    "pre.mermaid text.sequenceNumber { fill: var(--bg) !important; stroke: none !important; font-weight: 700; }",
    "pre.mermaid rect.rect { fill: var(--bg-alt) !important; opacity: 0.6; }"
].join("\n");

/**
 * Mermaid does not wrap a sequence note that already holds a <br/>, and
 * draws it in a fixed-width box, so the lines run past the box. Drop the
 * authored breaks in notes and let Mermaid wrap them to the box.
 */
function unbreakMermaidNotes(pre) {
    pre.textContent = pre.textContent.replace(/^(\s*note\s[^:\n]*:)(.*)$/gim, function (_, head, body) {
        return head + body.replace(/<br\s*\/?>/gi, " ");
    });
}

/** Add CSS to the document as a constructed stylesheet; false if unsupported. */
function adoptCss(text) {
    if (!("adoptedStyleSheets" in document) || typeof CSSStyleSheet !== "function") return false;
    var sheet = new CSSStyleSheet();
    sheet.replaceSync(text);
    document.adoptedStyleSheets = document.adoptedStyleSheets.concat([sheet]);
    return true;
}

/**
 * After Mermaid has drawn, put back what the CSP dropped: each diagram's
 * own id-scoped rules, adopted as a sheet, and every style attribute
 * (natural width, text anchors, unfilled paths), re-applied through
 * CSSOM, which style-src permits.
 */
function settleMermaidSvgs() {
    document.querySelectorAll("pre.mermaid svg").forEach(function (svg) {
        var own = svg.querySelector("style");
        if (own && !own.sheet) adoptCss(own.textContent);
        [svg].concat(Array.prototype.slice.call(svg.querySelectorAll("[style]"))).forEach(function (el) {
            var css = el.getAttribute("style");
            if (css) el.style.cssText = css;
            if (el.closest(".node")) toneNode(el);
        });
    });
}

/**
 * A node an author coloured (`style A fill:#eff5ff,stroke:#0056b3`) keeps
 * that colour as a tone, but its fill and stroke are mixed with the theme
 * tokens, so a pale box does not glare on the dark page.
 */
function toneNode(el) {
    var tone = el.style.getPropertyValue("stroke") || el.style.getPropertyValue("fill");
    ["fill", "stroke", "color"].forEach(function (prop) { el.style.removeProperty(prop); });
    if (tone && el.tagName.toLowerCase() !== "span") el.style.setProperty("--tone", tone);
}

/**
 * Mermaid renderer: lazy-loads the Mermaid library from jsdelivr only
 * when the page actually contains <pre class="mermaid"> blocks. Pages
 * without Mermaid pay no JS / no network cost; pages with Mermaid widen
 * their meta-CSP to allow the import via the postbuild patch.
 */
(async function mermaidInit() {
    "use strict";
    if (!document.querySelector("pre.mermaid")) return;
    try {
        var mod = await import(
            "https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.esm.min.mjs"
        );
        // Mermaid measures label text with this exact string: a CSS
        // variable there is measured in a fallback font and the label
        // overflows its box, so pass the resolved body stack.
        var font = getComputedStyle(document.body).fontFamily || "system-ui, sans-serif";
        // Labels are measured inside the <pre> before Mermaid's own rules
        // apply, so it must already carry the drawn font and size.
        if (!adoptCss(MERMAID_CSS + "\npre.mermaid { font: 400 16px/1.5 " + font + "; }")) return;
        if (document.fonts && document.fonts.ready) await document.fonts.ready;
        var isDark = document.documentElement.getAttribute("data-theme") === "dark";
        if (!document.documentElement.getAttribute("data-theme")) {
            isDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
        }
        mod.default.initialize({
            startOnLoad: false,
            securityLevel: "antiscript",
            theme: isDark ? "dark" : "base",
            themeVariables: isDark ? {
                fontFamily: font,
                fontSize: "16px",
                primaryColor: "#161617",
                primaryTextColor: "#f5f5f7",
                primaryBorderColor: "#3a3a3c",
                lineColor: "#b0b0b8",
                textColor: "#f5f5f7",
                actorBorder: "#3a3a3c",
                actorBkg: "#161617",
                actorTextColor: "#f5f5f7",
                actorLineColor: "#3a3a3c",
                labelBoxBkgColor: "#161617",
                labelBoxBorderColor: "#3a3a3c",
                labelTextBkgColor: "#161617",
                labelTextColor: "#f5f5f7",
                loopTextColor: "#f5f5f7",
                noteBorderColor: "#3a3a3c",
                noteBkgColor: "#1d1d1f",
                noteTextColor: "#f5f5f7",
                activationBorderColor: "#3a3a3c",
                activationBkgColor: "#1d1d1f",
                sequenceNumberColor: "#f5f5f7",
            } : {
                fontFamily: font,
                fontSize: "16px",
                primaryColor: "#ffffff",
                primaryTextColor: "#111111",
                primaryBorderColor: "#d2d2d7",
                lineColor: "#505058",
                textColor: "#1d1d1f",
                actorBorder: "#d2d2d7",
                actorBkg: "#fafafc",
                actorTextColor: "#1d1d1f",
                actorLineColor: "#d2d2d7",
                labelBoxBkgColor: "#ffffff",
                labelBoxBorderColor: "#d2d2d7",
                labelTextBkgColor: "#ffffff",
                labelTextColor: "#1d1d1f",
                loopTextColor: "#1d1d1f",
                noteBorderColor: "#d2d2d7",
                noteBkgColor: "#f1f1f3",
                noteTextColor: "#1d1d1f",
                activationBorderColor: "#d2d2d7",
                activationBkgColor: "#f1f1f3",
                sequenceNumberColor: "#1d1d1f",
            },
            fontFamily: font,
            flowchart: { htmlLabels: true, useMaxWidth: true, curve: "basis", wrappingWidth: 220 },
            // Sequence diagrams measure with their own font settings; give
            // them the drawn font too, and wrap long messages so a diagram
            // fits the column at a readable size instead of shrinking.
            sequence: {
                useMaxWidth: true,
                wrap: true,
                width: 170,
                actorFontFamily: font,
                noteFontFamily: font,
                messageFontFamily: font,
                actorFontSize: 16,
                noteFontSize: 16,
                messageFontSize: 16,
            },
        });

        document.querySelectorAll("pre.mermaid").forEach(unbreakMermaidNotes);
        await mod.default.run({ querySelector: "pre.mermaid" });
        settleMermaidSvgs();

        // Dedupe duplicate id attributes across multiple Mermaid SVGs on
        // the same page. Mermaid 10 emits stable IDs (`arrowhead`,
        // `crosshead`, `filled-head`, `sequencenumber`, `computer`,
        // `database`, `clock`, …) in each diagram's <defs>, which
        // collide when more than one diagram lives on the page and
        // produce a WCAG 2.2 AAA Principle 4.1.1 F77 duplicate-id
        // failure under pa11y. Walk every rendered SVG, prefix any
        // duplicate ID with the diagram index, and rewrite same-SVG
        // url(#…) and href="#…" references so the renamed markers
        // still resolve.
        try {
            var seen = Object.create(null);
            var svgs = document.querySelectorAll("pre.mermaid svg");
            svgs.forEach(function (svg, idx) {
                var rename = Object.create(null);
                var nodes = svg.querySelectorAll("[id]");
                nodes.forEach(function (n) {
                    var orig = n.getAttribute("id");
                    if (!orig) return;
                    if (!seen[orig]) { seen[orig] = true; return; }
                    var fresh = "m" + idx + "-" + orig;
                    n.setAttribute("id", fresh);
                    rename[orig] = fresh;
                });
                if (Object.keys(rename).length === 0) return;
                // Fix up url(#orig) / #orig / xlink:href="#orig" inside
                // this SVG so renamed markers keep resolving.
                svg.querySelectorAll("*").forEach(function (el) {
                    for (var i = 0; i < el.attributes.length; i++) {
                        var attr = el.attributes[i];
                        var v = attr.value;
                        if (!v) continue;
                        Object.keys(rename).forEach(function (orig) {
                            var fresh = rename[orig];
                            if (v.indexOf("url(#" + orig + ")") !== -1) {
                                v = v.split("url(#" + orig + ")").join("url(#" + fresh + ")");
                            }
                            if (v === "#" + orig) {
                                v = "#" + fresh;
                            }
                        });
                        if (v !== attr.value) attr.value = v;
                    }
                });
            });
        } catch (dedupErr) {
            console.warn("mermaid id dedup failed", dedupErr);
        }
    } catch (err) {
        console.warn("mermaid load failed", err);
    }
})();

/**
 * Site-wide, cookie-free conversion and interaction event helper.
 * Dispatches CustomEvent("sr:track"), forwards to Plausible/Umami if present,
 * and sends a first-party beacon to POST /api/event (Analytics Engine).
 */
function emitTrack(eventName, props) {
    props = props || {};
    try {
        document.dispatchEvent(
            new CustomEvent("sr:track", {
                detail: { event: eventName, props: props }
            })
        );
    } catch (_) {}
    try {
        if (typeof window.plausible === "function") {
            window.plausible(eventName, { props: props });
        } else if (window.umami && typeof window.umami.track === "function") {
            window.umami.track(eventName, props);
        }
    } catch (_) {}
    try {
        if (navigator && typeof navigator.sendBeacon === "function") {
            var k =
                props.k ||
                props.lens ||
                props.location ||
                props.source ||
                props.paper ||
                props.href ||
                "";
            var payload = {
                e: eventName,
                p: window.location ? window.location.pathname : "/"
            };
            if (typeof props.v === "number" && isFinite(props.v)) {
                payload.v = props.v;
            }
            if (k) {
                payload.k = String(k).slice(0, 200);
            }
            navigator.sendBeacon(
                "/api/event",
                new Blob([JSON.stringify(payload)], { type: "application/json" })
            );
        }
    } catch (_) {}
}
window.__srEmitTrack = emitTrack;

(function siteConversionTracking() {
    "use strict";
    document.addEventListener(
        "click",
        function (event) {
            var t = event.target;
            if (!t || typeof t.closest !== "function") return;

            var mcpCopy = t.closest(".mcp-copy");
            if (mcpCopy) {
                var targetSel = mcpCopy.getAttribute("data-copy") || "";
                var clientTab = targetSel.replace(/^#mcp-code-/, "");
                emitTrack("copy_config", { k: clientTab || targetSel });
                return;
            }

            var otherCopy = t.closest("[data-copy],\x20[data-copy-link]");
            if (otherCopy) {
                var copyTarget =
                    otherCopy.getAttribute("data-copy") ||
                    otherCopy.getAttribute("data-copy-link") ||
                    "";
                emitTrack("copy_code", { k: copyTarget });
                return;
            }

            var articleCta = t.closest(".article-cta\x20a");
            if (articleCta) {
                emitTrack("article_cta", {
                    k: articleCta.getAttribute("href") || ""
                });
                return;
            }

            var advisoryCta = t.closest(
                ".mcp-advisory\x20a,\x20.mcp-advisory-card\x20a,\x20#mcp-finale\x20a"
            );
            if (advisoryCta) {
                emitTrack("advisory_cta", {
                    k: advisoryCta.getAttribute("href") || ""
                });
                return;
            }

            var paperLink = t.closest('a[href*="Quantum-Safe-Payments"]');
            if (paperLink) {
                emitTrack("paper_download", {
                    paper: "epaa-quantum-safe-payments-2025",
                    k: "epaa-quantum-safe-payments-2025"
                });
                return;
            }

            var featCta = t.closest(
                ".feat-hero\x20.feat-cta\x20a,\x20.feat-finale\x20.feat-cta\x20a,\x20.ap-cta-mini"
            );
            if (featCta) {
                var href = featCta.getAttribute("href") || "";
                emitTrack("cta_click", {
                    href: href,
                    label: (featCta.textContent || "").trim(),
                    k: href
                });
                if (href.indexOf("contact") !== -1) {
                    var loc = featCta.classList.contains("ap-cta-mini")
                        ? "header"
                        : featCta.closest(".feat-hero")
                        ? "hero"
                        : "band";
                    emitTrack("cta_get_in_touch", { location: loc, k: loc });
                }
            }
        },
        true
    );

    document.addEventListener(
        "submit",
        function (event) {
            var form = event.target;
            if (!form || !form.classList || !form.classList.contains("ap-newsletter")) {
                return;
            }
            var src =
                form.closest && form.closest(".newsletter-band")
                    ? "homepage_band"
                    : "footer";
            emitTrack("newsletter_submit", { source: src, k: src });
        },
        true
    );
})();

/**
 * "Read as…" audience path selector (homepage, Phase 8; extended to the
 * /iso20022-mcp/ hub, whose generator tags every section the same way).
 *
 * Progressive enhancement: the control ships [hidden] in static HTML,
 * so a JS-off reader gets the full page in document order and no
 * inert widget. On load we reveal it, then re-order the tagged sections
 * so the ones tagged for the chosen audience (boards / engineers /
 * regulators) lead: nothing is ever removed, so it's a lens, not a
 * destructive filter.
 *
 * The preference is cookie-free: `?read=<audience>` in the URL (a
 * shareable, bookmarkable permalink) plus `localStorage`. URL wins on
 * load so a shared link always reflects its author's lens. Reorders
 * announce via a polite `role="status"` live region. No inline handlers
 * or styles: CSP-hash-clean, same-origin script only.
 */
(function () {
    var root = document.querySelector(".read-as");
    if (!root) return;
    // The sections container: the homepage content wrap, or the ISO 20022
    // MCP hub wrapper (the only other page whose sections carry
    // [data-audience] tags). Any other page has neither, and bails.
    var homeContent = document.querySelector(".home-content");
    var home =
        homeContent ||
        document.querySelector(".iso20022-mcp-page");
    if (!home) return;

    // Only these three lenses are honoured: everything else (including a
    // crafted ?for= or ?read= value) falls back to the authored "Everyone"
    // order, so a hostile query string can never drive the DOM.
    var ALLOWED = ["boards", "engineers", "regulators"];
    var STORE_KEY = "read-as";
    var buttons = Array.prototype.slice.call(root.querySelectorAll(".read-as-btn"));
    var status = root.querySelector("[data-read-status]");
    var summaryEl = root.querySelector("[data-read-summary]");
    var announce = root.getAttribute("data-announce") || "";
    var heroSub = document.querySelector(".feat-hero\x20.feat-sub");
    var heroSubDefault = heroSub ? heroSub.textContent : "";
    var defaultTitle = document.title || "";
    var metaDesc = document.querySelector('meta[name="description"]');
    var ogDesc = document.querySelector('meta[property="og:description"]');
    var defaultDesc = metaDesc ? (metaDesc.getAttribute("content") || "") : "";
    var isEn = (document.documentElement.getAttribute("lang") || "en")
        .toLowerCase()
        .indexOf("en") === 0;
    var HERO_SUB_LENS = {
        boards: "Fiduciary risk, capital resilience, and board-level governance for AI and post-quantum migration.",
        engineers: "Zero-unsafe Rust crates, ISO 20022 message schemas, and NIST FIPS 203 ML-KEM primitives ready to ship.",
        regulators: "Supervisory evidence, DORA and Cyber Resilience Act alignment, and quantum-safe wholesale payment rails."
    };
    var TITLE_LENS = {
        boards: "Sebastien Rousseau · For Boards: AI & Post-Quantum Banking Governance",
        engineers: "Sebastien Rousseau · For Engineers: ISO 20022 & FIPS 203 Open Source",
        regulators: "Sebastien Rousseau · For Regulators: Quantum-Safe Payments & DORA"
    };

    // Snapshot the authored section order once so "Everyone" restores it.
    // Not `:scope >`: the build can wrap the authored sections in an extra
    // container (e.g. a lang="en" div injected on the homepage), so find
    // them anywhere under the wrap and reorder within their real parent.
    var sections = Array.prototype.slice.call(
        home.querySelectorAll("section[data-audience]")
    );
    if (!sections.length) return;
    var container = sections[0].parentNode;
    // One shared parent only: a split container would make insertBefore
    // teleport sections between wrappers, so bail to the authored order.
    for (var si = 1; si < sections.length; si++) {
        if (sections[si].parentNode !== container) return;
    }
    // Preserve the positions of non-audience content (such as media bands)
    // while changing only which audience section occupies each slot.
    var slots = sections.map(function (sec) {
        var marker = document.createComment("audience slot");
        container.insertBefore(marker, sec);
        return marker;
    });
    var cards = Array.prototype.slice.call(
        home.querySelectorAll(".offer-card[data-audience-card]")
    );

    function sanitize(v) {
        return ALLOWED.indexOf(v) !== -1 ? v : "";
    }

    // Stable partition: sections tagged for `aud` keep their relative
    // order and move to the front; the rest follow in their original
    // order. `aud === ""` leaves the authored order untouched.
    function reorder(aud) {
        var lead = [];
        var rest = [];
        var tail = [];
        sections.forEach(function (sec) {
            var tags = (sec.getAttribute("data-audience") || "").split(/\s+/);
            if (aud && sec.id === "mcp-faq") {
                tail.push(sec);
            } else if (aud && tags.indexOf(aud) !== -1) {
                lead.push(sec);
            } else {
                rest.push(sec);
            }
        });
        lead.concat(rest).concat(tail).forEach(function (sec, index) {
            container.insertBefore(sec, slots[index].nextSibling);
        });
    }

    function labelFor(aud) {
        for (var i = 0; i < buttons.length; i++) {
            if ((buttons[i].getAttribute("data-read") || "") === aud) {
                return buttons[i].textContent.trim();
            }
        }
        return "";
    }

    function apply(aud, opts) {
        aud = sanitize(aud);
        opts = opts || {};
        reorder(aud);
        buttons.forEach(function (b) {
            var on = (b.getAttribute("data-read") || "") === aud;
            b.setAttribute("aria-pressed", on ? "true" : "false");
        });
        cards.forEach(function (c) {
            var match = Boolean(aud && (c.getAttribute("data-audience-card") || "").split(/\s+/).indexOf(aud) !== -1);
            c.classList.toggle("is-lens-match", match);
        });
        if (isEn && homeContent) {
            var nextSub = (aud && HERO_SUB_LENS[aud]) ? HERO_SUB_LENS[aud] : heroSubDefault;
            if (heroSub && heroSubDefault) {
                heroSub.textContent = nextSub;
            }
            if (defaultTitle) {
                document.title = (aud && TITLE_LENS[aud]) ? TITLE_LENS[aud] : defaultTitle;
            }
            if (defaultDesc) {
                var nextDesc = (aud && HERO_SUB_LENS[aud]) ? HERO_SUB_LENS[aud] : defaultDesc;
                if (metaDesc) metaDesc.setAttribute("content", nextDesc);
                if (ogDesc) ogDesc.setAttribute("content", nextDesc);
            }
        }
        if (summaryEl) {
            var customSummary = summaryEl.getAttribute("data-summary-" + (aud || "default"));
            if (customSummary) {
                summaryEl.textContent = customSummary;
            }
        }
        Array.prototype.forEach.call(
            document.querySelectorAll("[data-advisory-headline]"),
            function (el) {
                var text = el.getAttribute("data-" + (aud || "default")) || el.getAttribute("data-default");
                if (text) el.textContent = text;
            }
        );
        Array.prototype.forEach.call(
            document.querySelectorAll("details.mcp-lens-details"),
            function (el) {
                el.open = !(aud === "boards" || aud === "regulators");
            }
        );
        if (status && opts.speak) {
            status.textContent = (announce ? announce + ": " : "") + labelFor(aud);
        }
        if (opts.persist) {
            try {
                if (aud) localStorage.setItem(STORE_KEY, aud);
                else localStorage.removeItem(STORE_KEY);
            } catch (e) { /* private mode: non-fatal */ }
            try {
                var url = new URL(window.location.href);
                url.searchParams.delete("read");
                if (aud) url.searchParams.set("for", aud);
                else url.searchParams.delete("for");
                window.history.replaceState(null, "", url.toString());
            } catch (e2) { /* older engine: non-fatal */ }
            emitTrack("read_as_select", { lens: aud || "everyone" });
        }
    }

    // Reveal the control now that it's wired (was [hidden] for JS-off).
    root.removeAttribute("hidden");

    buttons.forEach(function (b, idx) {
        b.addEventListener("click", function () {
            apply(b.getAttribute("data-read") || "", { persist: true, speak: true });
        });
        b.addEventListener("keydown", function (e) {
            var nextIdx = -1;
            if (e.key === "ArrowRight" || e.key === "ArrowDown") {
                nextIdx = (idx + 1) % buttons.length;
            } else if (e.key === "ArrowLeft" || e.key === "ArrowUp") {
                nextIdx = (idx - 1 + buttons.length) % buttons.length;
            } else if (e.key === "Home") {
                nextIdx = 0;
            } else if (e.key === "End") {
                nextIdx = buttons.length - 1;
            }
            if (nextIdx !== -1) {
                e.preventDefault();
                buttons[nextIdx].focus();
                apply(buttons[nextIdx].getAttribute("data-read") || "", { persist: true, speak: true });
            }
        });
    });

    // Initial lens: URL param (?for= or ?read=) wins (shared link), else stored preference.
    var initial = "";
    try {
        var sp = new URL(window.location.href).searchParams;
        initial = sp.get("for") || sp.get("read") || "";
    } catch (e) { /* no URL support: stays "" */ }
    if (!initial) {
        try { initial = localStorage.getItem(STORE_KEY) || ""; } catch (e3) {}
    }
    // Only announce on load when a non-default lens is actually applied,
    // so the default homepage doesn't fire a spurious live-region update.
    apply(initial, { persist: false, speak: sanitize(initial) !== "" });
})();

// ---------------------------------------------------------------------------
// Primary-nav submenu disclosure: drives the per-item .ap-sub-toggle
// buttons (Topics / Insights / Open source / About). Progressive
// enhancement on top of the CSS-only fallback:
//   - With JS off, html has no .has-js class, so the stylesheet's
//     :hover / :focus-within rules open the panels on their own.
//   - With JS on, .has-js scopes the :focus-within fallback out and the
//     buttons take over: click (and native Enter/Space on <button>)
//     toggles aria-expanded, which the CSS maps to panel visibility.
//     Escape closes the open panel and returns focus to its button;
//     clicking or focusing outside closes everything. Hover stays as a
//     pure-CSS enhancement for mouse users. Same-origin, CSP-safe.
// ---------------------------------------------------------------------------
(function () {
    "use strict";
    // ``\x20`` preserves the descendant-combinator space through the SSG's
    // CSS-aware string minifier (same workaround as the Mermaid styles).
    var SUB_SEL = ".ap-menu\x20.has-sub";
    var items = document.querySelectorAll(SUB_SEL);
    if (!items.length) return;
    document.documentElement.classList.add("has-js");

    var pairs = [];
    items.forEach(function (li) {
        var btn = li.querySelector("button.ap-sub-toggle[aria-controls]");
        if (!btn) return;
        var panel = document.getElementById(btn.getAttribute("aria-controls"));
        if (!panel) return;
        pairs.push({ li: li, btn: btn });
    });
    if (!pairs.length) return;

    function closeAll(except) {
        pairs.forEach(function (p) {
            if (p.btn !== except) p.btn.setAttribute("aria-expanded", "false");
        });
    }

    pairs.forEach(function (p) {
        p.btn.addEventListener("click", function () {
            var open = p.btn.getAttribute("aria-expanded") === "true";
            closeAll(p.btn);
            p.btn.setAttribute("aria-expanded", open ? "false" : "true");
        });
        // Escape inside the item: close the panel, hand focus back to
        // the button so keyboard users don't lose their place.
        p.li.addEventListener("keydown", function (e) {
            if (e.key !== "Escape" && e.key !== "Esc") return;
            if (p.btn.getAttribute("aria-expanded") !== "true") return;
            e.stopPropagation();
            p.btn.setAttribute("aria-expanded", "false");
            p.btn.focus();
        });
        // Tabbing out of the item closes its panel.
        p.li.addEventListener("focusout", function (e) {
            if (e.relatedTarget && p.li.contains(e.relatedTarget)) return;
            p.btn.setAttribute("aria-expanded", "false");
        });
    });

    // Click anywhere outside the nav items closes every open panel.
    document.addEventListener("click", function (e) {
        var inside = e.target.closest && e.target.closest(SUB_SEL);
        if (!inside) closeAll(null);
    });
})();

// ---------------------------------------------------------------------------
// Mobile nav toggle: expose disclosure state to assistive technology.
// The menu itself is a CSS `:has(.ap-toggle:checked)` disclosure that works
// with JavaScript disabled; this pass only mirrors the checkbox state into
// `aria-expanded` (valid on role=checkbox per WAI-ARIA 1.2) and wires
// `aria-controls`, so screen readers announce expanded / collapsed without
// changing the no-JS behaviour.
// ---------------------------------------------------------------------------
(function () {
    "use strict";
    var toggle = document.getElementById("ap-menu-toggle");
    if (!toggle) return;
    var nav = document.querySelector('.ap-nav nav[aria-label="Primary navigation"]');
    if (nav && !nav.id) nav.id = "ap-primary-nav";
    if (nav) toggle.setAttribute("aria-controls", nav.id);
    var sync = function () {
        toggle.setAttribute("aria-expanded", toggle.checked ? "true" : "false");
    };
    sync();
    toggle.addEventListener("change", sync);
})();

// ---------------------------------------------------------------------------
// Progressive-enhancement WAI-ARIA tabs for .mcp-tabs (Fix 2.1).
// Upgrades the CSS-only radio/label pattern into role=tablist / role=tab /
// role=tabpanel with roving tabindex, ArrowLeft/Right/Home/End navigation,
// and localStorage + ?client= persistence.
// ---------------------------------------------------------------------------
(function () {
    "use strict";
    var wrap = document.querySelector(".mcp-tabs");
    if (!wrap) return;
    var tablist = wrap.querySelector(".mcp-tab-labels");
    if (!tablist) return;
    var labels = Array.prototype.slice.call(tablist.querySelectorAll("label[for]"));
    if (!labels.length) return;

    var STORE_KEY = "mcp-client";
    tablist.setAttribute("role", "tablist");
    tablist.setAttribute("aria-label", "MCP client");

    var tabs = [];
    labels.forEach(function (lbl) {
        var forId = lbl.getAttribute("for") || "";
        var slug = forId.replace(/^mcp-tab-/, "");
        var radio = document.getElementById(forId);
        var panel = document.getElementById("mcp-panel-" + slug);
        if (!radio || !panel) return;
        radio.setAttribute("aria-hidden", "true");
        radio.setAttribute("tabindex", "-1");
        var btnId = "mcp-tab-btn-" + slug;
        lbl.id = btnId;
        lbl.setAttribute("role", "tab");
        lbl.setAttribute("aria-controls", panel.id);
        lbl.setAttribute("data-client", slug);
        panel.setAttribute("role", "tabpanel");
        panel.setAttribute("aria-labelledby", btnId);
        panel.setAttribute("tabindex", "0");
        tabs.push({ slug: slug, radio: radio, tab: lbl, panel: panel });
    });
    if (!tabs.length) return;

    function activate(slug, opts) {
        opts = opts || {};
        var chosen = tabs[0];
        for (var i = 0; i < tabs.length; i++) {
            if (tabs[i].slug === slug) {
                chosen = tabs[i];
                break;
            }
        }
        tabs.forEach(function (t) {
            var on = t.slug === chosen.slug;
            t.radio.checked = on;
            t.tab.setAttribute("aria-selected", on ? "true" : "false");
            t.tab.setAttribute("tabindex", on ? "0" : "-1");
            if (on) {
                t.panel.setAttribute("data-active", "1");
                t.panel.removeAttribute("hidden");
            } else {
                t.panel.removeAttribute("data-active");
                t.panel.setAttribute("hidden", "");
            }
        });
        if (opts.focus) chosen.tab.focus();
        if (opts.persist) {
            try { localStorage.setItem(STORE_KEY, chosen.slug); } catch (e) {}
            try {
                var u = new URL(window.location.href);
                u.searchParams.set("client", chosen.slug);
                window.history.replaceState(null, "", u.toString());
            } catch (e2) {}
            emitTrack("tab_select", { k: chosen.slug });
        }
    }

    tabs.forEach(function (t, idx) {
        t.tab.addEventListener("click", function (e) {
            e.preventDefault();
            activate(t.slug, { persist: true, focus: false });
        });
        t.tab.addEventListener("keydown", function (e) {
            var next = -1;
            if (e.key === "ArrowRight" || e.key === "ArrowDown") {
                next = (idx + 1) % tabs.length;
            } else if (e.key === "ArrowLeft" || e.key === "ArrowUp") {
                next = (idx - 1 + tabs.length) % tabs.length;
            } else if (e.key === "Home") {
                next = 0;
            } else if (e.key === "End") {
                next = tabs.length - 1;
            } else if (e.key === String.fromCharCode(32) || e.key === "Enter") {
                e.preventDefault();
                activate(t.slug, { persist: true, focus: false });
                return;
            }
            if (next !== -1) {
                e.preventDefault();
                activate(tabs[next].slug, { persist: true, focus: true });
            }
        });
    });

    var initial = "";
    try {
        initial = new URL(window.location.href).searchParams.get("client") || "";
    } catch (e) {}
    if (!initial) {
        try { initial = localStorage.getItem(STORE_KEY) || ""; } catch (e2) {}
    }
    activate(initial || tabs[0].slug, { persist: false, focus: false });
})();


/* Playlists: Spotify players load only on request. Each player is a
   button carrying the embed URL; pressing it swaps in the iframe, so no
   request (and no Spotify cookie) reaches Spotify until the reader asks. */
document.addEventListener("click", function (event) {
  var btn = event.target.closest && event.target.closest("button.pl-load");
  if (!btn || !btn.dataset.src) return;
  var frame = document.createElement("iframe");
  frame.className = "pl-frame";
  frame.src = btn.dataset.src;
  frame.width = "100%";
  frame.height = btn.dataset.height || "152";
  frame.title = btn.dataset.title || "Spotify player";
  frame.setAttribute("frameborder", "0");
  frame.setAttribute("allow", "autoplay; clipboard-write; encrypted-media; fullscreen; picture-in-picture");
  btn.replaceWith(frame);
  frame.focus();
});

/* Card shelves (the latest stories on the profile page, the product shelves
   on /projects/) stay native scrollable lists without JavaScript; this adds
   previous/next buttons that step one card at a time. */
(function () {
    var language = (document.documentElement.lang || 'en').toLowerCase();
    var french = language === 'fr' || language.indexOf('fr-') === 0;
    var labels = french ? ['Élément précédent', 'Élément suivant'] : ['Previous item', 'Next item'];
    function button(controls, track, index) {
        var el = document.createElement('button');
        el.type = 'button';
        el.setAttribute('aria-label', labels[index]);
        el.setAttribute('aria-controls', track.id);
        var svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
        svg.setAttribute('viewBox', '0 0 24 24');
        svg.setAttribute('aria-hidden', 'true');
        var path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
        path.setAttribute('d', index ? 'M9 5l7 7-7 7' : 'M15 5l-7 7 7 7');
        svg.appendChild(path);
        el.appendChild(svg);
        controls.appendChild(el);
        return el;
    }
    function position(track, cards) {
        var box = track.getBoundingClientRect();
        var style = getComputedStyle(track);
        var rtl = style.direction === 'rtl';
        var edge = rtl ? box.right - parseFloat(style.paddingRight) : box.left + parseFloat(style.paddingLeft);
        var nearest = 0, distance = Infinity;
        cards.forEach(function (card, index) {
            var rect = card.getBoundingClientRect();
            var delta = Math.abs((rtl ? rect.right : rect.left) - edge);
            if (delta < distance) { distance = delta; nearest = index; }
        });
        return { index: nearest, edge: edge, rtl: rtl };
    }
    function carousel(track, id) {
        var cards = Array.prototype.slice.call(track.children).filter(function (el) { return el.tagName === 'ARTICLE'; });
        if (cards.length < 2) return;
        var controls = document.createElement('div');
        controls.className = 'profile-carousel-controls';
        if (!french && language.indexOf('en') !== 0) controls.lang = 'en';
        track.id = track.id || id;
        track.setAttribute('tabindex', '0');
        var enclosingRegion = track.parentElement && track.parentElement.closest('section[aria-labelledby], [role="region"][aria-labelledby]');
        track.setAttribute('role', enclosingRegion ? 'group' : 'region');
        var previous = button(controls, track, 0), next = button(controls, track, 1);
        track.insertAdjacentElement('afterend', controls);
        track.classList.add('profile-carousel-ready');
        function update() {
            var box = track.getBoundingClientRect();
            var index = position(track, cards).index;
            var last = cards[cards.length - 1].getBoundingClientRect();
            var end = position(track, cards).rtl ? last.left >= box.left - 1 : last.right <= box.right + 1;
            previous.setAttribute('aria-disabled', String(index === 0 && track.scrollLeft === 0));
            next.setAttribute('aria-disabled', String(index === cards.length - 1 || end));
            controls.hidden = index === 0 && track.scrollLeft === 0 && end;
        }
        function move(step) {
            var state = position(track, cards);
            var target = cards[Math.max(0, Math.min(cards.length - 1, state.index + step))].getBoundingClientRect();
            var left = (state.rtl ? target.right : target.left) - state.edge;
            var reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
            track.scrollBy({ left: left, behavior: reduced ? 'auto' : 'smooth' });
        }
        previous.addEventListener('click', function () { move(-1); });
        next.addEventListener('click', function () { move(1); });
        track.addEventListener('scroll', update, { passive: true });
        window.addEventListener('resize', update, { passive: true });
        update();
    }
    var latest = document.querySelector('.profile-home-story section[aria-labelledby="latest"] .feat-latest-grid');
    if (latest) {
        if (document.getElementById('latest')) latest.setAttribute('aria-labelledby', 'latest');
        carousel(latest, 'profile-latest-track');
    }
    Array.prototype.forEach.call(document.querySelectorAll('.store .store-track'), function (track, index) {
        carousel(track, 'store-track-' + (index + 1));
    });
})();

// Enhance the research feature only when motion and bandwidth are appropriate.
(function () {
    function init() {
        var frame = document.querySelector('[data-feature-video]');
        if (!frame) return;
        var button = frame.querySelector('.feature-video-control');
        var wide = window.matchMedia('(min-width: 48em)');
        var reduced = window.matchMedia('(prefers-reduced-motion: reduce)');
        var video, visible = false, pausedByUser = false;
        function eligible() {
            return wide.matches && !reduced.matches && !(navigator.connection && navigator.connection.saveData);
        }
        function update() {
            if (!eligible() || !visible || pausedByUser) {
                if (video) {
                    video.pause();
                    if (!eligible()) video.classList.remove('is-playing');
                }
                if (button) button.hidden = !eligible() || !video;
                return;
            }
            if (!video) {
                video = document.createElement('video');
                video.className = 'feature-video';
                video.muted = true;
                video.loop = true;
                video.playsInline = true;
                video.preload = 'none';
                video.setAttribute('aria-hidden', 'true');
                video.src = frame.dataset.featureVideo;
                video.addEventListener('playing', function () {
                    video.classList.add('is-playing');
                    button.hidden = false;
                    button.textContent = button.dataset.labelPause || 'Pause video';
                });
                video.addEventListener('error', function () {
                    video.classList.remove('is-playing');
                    button.hidden = true;
                });
                frame.insertBefore(video, frame.querySelector('.feat-card-overlay'));
            }
            var playing = video.play();
            if (playing && playing.catch) playing.catch(function () { button.hidden = true; });
        }
        button.addEventListener('click', function () {
            pausedByUser = !pausedByUser;
            if (pausedByUser) {
                video.pause();
                button.textContent = button.dataset.labelPlay || 'Play video';
            } else update();
        });
        if ('IntersectionObserver' in window) {
            new IntersectionObserver(function (entries) {
                visible = entries[0].isIntersecting;
                update();
            }, { threshold: 0.05 }).observe(frame);
        } else {
            visible = true;
            update();
        }
        [wide, reduced].forEach(function (query) {
            if (query.addEventListener) query.addEventListener('change', update);
            else if (query.addListener) query.addListener(update);
        });
    }
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
    else init();
})();
(function () {
  function init() {
    var frame = document.querySelector('[data-feature-video]');
    var reading = document.querySelector('.read-as');
    if (!frame || !reading) return;
    var content = frame.querySelector('.feat-card-overlay-content');
    var section = frame.closest('section');
    var desktop = matchMedia('(min-width: 60em)');
    var pending = 0;
    function measure() {
      pending = 0;
      if (!desktop.matches || reading.nextElementSibling !== section) {
        frame.style.removeProperty('--feature-view-height');
        return;
      }
      var top = 0;
      for (var el = frame; el; el = el.offsetParent) top += el.offsetTop;
      var rootSize = parseFloat(getComputedStyle(document.documentElement).fontSize) || 16;
      var minimum = Math.max(15 * rootSize, Math.ceil(content.getBoundingClientRect().height));
      var available = innerHeight - top;
      var height = Math.max(minimum, Math.min(innerWidth * 9 / 16, available));
      frame.style.setProperty('--feature-view-height', Math.floor(height) + 'px');
    }
    function schedule() {
      if (!pending) pending = requestAnimationFrame(measure);
    }
    if ('ResizeObserver' in window) {
      var observer = new ResizeObserver(schedule);
      ['.home-intro', '.profile-home-sidebar', '.read-as']
        .forEach(function (selector) {
          var element = document.querySelector(selector);
          if (element) observer.observe(element);
        });
    }
    if ('MutationObserver' in window && reading.parentElement) {
      new MutationObserver(schedule).observe(reading.parentElement, { childList: true });
    }
    addEventListener('resize', schedule, { passive: true });
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(schedule);
    schedule();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
