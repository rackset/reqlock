"""Build the ReqLock documentation pages under site/docs/ (English).

Self-contained static HTML (no external requests), matching the landing site's
visual language. Called from build.py after the localized landing pages render.
"""
import html as html_lib
import re
from pathlib import Path

BASE = "https://reqlock.com/"

PAGES = [
    ("", "Documentation", "ReqLock documentation: installation, configuration, how it works, features, Pro, developer hooks and troubleshooting."),
    ("configuration/", "Configuration reference", "Every ReqLock setting explained: master switch, modes, privacy preset, timeout cap, server/browser layers, allow-list, block-list, logging and wp-config control."),
    ("how-it-works/", "How ReqLock works", "How ReqLock intercepts server-side HTTP calls and browser-side HTML, applies the privacy preset and timeout cap, and works with full-page caches."),
    ("speed-optimization/", "Speed optimization guide", "How ReqLock speeds up WordPress by blocking slow external calls, localizing fonts/JS/CSS, lazy-loading embeds and detecting slow hosts — and when to use a cache plugin or CDN."),
    ("features/", "Features overview", "Everything ReqLock Free provides, plus the ReqLock Pro modules: localize, lazy-load, slow-host auto-block, unlimited block-list, curated privacy list, stats & alerts, optimizer layer and licensing."),
    ("pro/", "ReqLock Pro guide", "ReqLock Pro configuration and behavior: localize assets, lazy-load embeds/images, slow-host detection, wildcard block-list, curated privacy list, stats dashboard & alerts, optimizer layer and Keyward licensing."),
    ("developers/", "Developer hooks", "ReqLock hooks, filters, actions and public methods: extend blocking, add modes, customize the privacy host list and integrate companion plugins."),
    ("troubleshooting/", "Troubleshooting & FAQ", "Common ReqLock questions and fixes: blocked resources, allow-listing, caching plugins, timeout cap, privacy preset exceptions, fonts and offline setups."),
]

NAV = [
    ("", "Overview"),
    ("configuration/", "Configuration"),
    ("how-it-works/", "How it works"),
    ("speed-optimization/", "Speed optimization"),
    ("features/", "Features"),
    ("pro/", "ReqLock Pro"),
    ("developers/", "Developer hooks"),
    ("troubleshooting/", "Troubleshooting & FAQ"),
]

CSS = r"""
:root{
  --purple:#5e16eb; --blue:#3858e9; --amber:#f4a91e;
  --ink:#14161c; --muted:#5b6470; --soft:#f6f7fb; --soft2:#eef0f6;
  --line:#e6e8ec; --line2:#dfe2ea; --white:#fff;
  --grad:linear-gradient(135deg,var(--purple),var(--blue));
  --radius:14px; --maxw:1180px; --green:#1e9e5a;
}
*{box-sizing:border-box;margin:0;padding:0}
html{scroll-behavior:smooth}
body{font:16px/1.7 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",Arial,"Noto Sans",Tahoma,sans-serif;color:var(--ink);background:var(--white);-webkit-font-smoothing:antialiased}
a{color:var(--purple);text-decoration:none}
a:hover{text-decoration:underline}
code{background:var(--soft2);border-radius:5px;padding:1px 6px;font-size:.88em;font-family:ui-monospace,SFMono-Regular,Menlo,monospace;color:#3a3f49}
pre{background:#10131b;color:#e6eaf2;border-radius:12px;padding:16px 18px;overflow:auto;font:13px/1.6 ui-monospace,SFMono-Regular,Menlo,monospace;margin:14px 0}
pre code{background:transparent;color:inherit;padding:0;font-size:inherit}
.wrap{max-width:var(--maxw);margin:0 auto;padding:0 22px}
header.nav{position:sticky;top:0;z-index:50;background:rgba(255,255,255,.92);backdrop-filter:saturate(160%) blur(12px);border-bottom:1px solid var(--line)}
.nav-in{display:flex;align-items:center;justify-content:space-between;gap:18px;height:64px}
.brand{display:flex;align-items:center;gap:10px;font-weight:800;font-size:19px;letter-spacing:-.02em;color:var(--ink)}
.brand .logo{width:32px;height:32px;border-radius:9px;flex:none}
.nav-links{display:flex;align-items:center;gap:20px;flex-wrap:wrap}
.nav-links a{color:var(--muted);font-weight:600;font-size:14px}
.nav-links a:hover,.nav-links a.on{color:var(--ink);text-decoration:none}
.nav-links a.on{color:var(--purple)}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;padding:10px 16px;border-radius:10px;font-weight:700;font-size:14px;border:1.5px solid transparent;cursor:pointer;white-space:nowrap}
.btn:hover{text-decoration:none}
.btn-primary{background:var(--grad);color:#fff;box-shadow:0 6px 18px rgba(94,22,235,.25)}
.btn-ghost{background:#fff;color:var(--ink);border-color:var(--line2)}
.btn-ghost:hover{border-color:var(--purple);color:var(--purple)}
@media(max-width:900px){.nav-links{display:none}}

.docs-hero{background:radial-gradient(110% 100% at 85% 0,rgba(94,22,235,.08),transparent 55%),var(--soft);border-bottom:1px solid var(--line);padding:38px 0 34px}
.docs-hero .kicker{font-weight:700;font-size:12px;letter-spacing:.09em;text-transform:uppercase;color:var(--purple);margin-bottom:9px}
.docs-hero h1{font-size:clamp(30px,4vw,42px);letter-spacing:-.03em;line-height:1.1;font-weight:850;margin-bottom:10px}
.docs-hero p{color:var(--muted);max-width:760px;font-size:16.5px}
.docs-layout{display:grid;grid-template-columns:250px minmax(0,1fr);gap:36px;align-items:start;padding:34px 0 64px}
.sidebar{position:sticky;top:84px;border:1px solid var(--line);border-radius:var(--radius);padding:14px;background:#fff}
.sidebar h2{font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);margin:2px 8px 8px}
.sidebar a{display:block;padding:8px 10px;border-radius:8px;font-size:14px;font-weight:600;color:var(--muted)}
.sidebar a:hover{background:var(--soft);color:var(--ink);text-decoration:none}
.sidebar a.on{background:linear-gradient(135deg,rgba(94,22,235,.11),rgba(56,88,233,.11));color:var(--purple)}
.sidebar .sep{height:1px;background:var(--line);margin:10px 4px}
.sidebar .back{font-size:13px}
main.doc{min-width:0}
main.doc h2{font-size:25px;letter-spacing:-.02em;margin:34px 0 12px;padding-top:4px}
main.doc h2:first-child{margin-top:0}
main.doc h3{font-size:18px;margin:22px 0 8px;letter-spacing:-.01em}
main.doc p{color:#333a45;margin:10px 0}
main.doc ul,main.doc ol{margin:10px 0 10px 22px;color:#333a45}
main.doc li{margin:5px 0}
main.doc blockquote{border-left:3px solid var(--purple);background:var(--soft);padding:12px 16px;border-radius:0 10px 10px 0;margin:14px 0;color:#333a45}
.table-wrap{overflow-x:auto;margin:14px 0}
table{width:100%;border-collapse:collapse;font-size:14px;background:#fff}
th,td{border:1px solid var(--line);padding:9px 11px;text-align:left;vertical-align:top}
th{background:var(--soft);font-size:12.5px;text-transform:uppercase;letter-spacing:.04em;color:var(--muted)}
td code{white-space:nowrap}
.cards{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;margin:16px 0}
.card{border:1px solid var(--line);border-radius:12px;padding:16px 18px;background:#fff}
.card h3{margin:0 0 6px;font-size:16px}
.card p{margin:0;color:var(--muted);font-size:14.5px}
.card a{font-weight:700;font-size:14px}
.pill{display:inline-block;font-size:11.5px;font-weight:700;padding:3px 8px;border-radius:999px;background:rgba(94,22,235,.1);color:var(--purple);vertical-align:middle;margin-left:6px}
.pill.green{background:rgba(30,158,90,.12);color:var(--green)}
.callout{border:1px solid #cfc2f5;background:#faf8ff;border-radius:12px;padding:14px 16px;margin:16px 0}
.callout strong{color:var(--purple)}
.faq{border-top:1px solid var(--line);padding:16px 0}
.faq:first-of-type{border-top:0;padding-top:0}
.faq h3{margin:0 0 6px;font-size:17px}
.toc{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:4px 18px;margin:12px 0;font-size:14.5px}
footer{border-top:1px solid var(--line);padding:32px 0 40px;color:var(--muted);font-size:14px}
.foot-in{display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap}
.foot-links{display:flex;gap:18px;flex-wrap:wrap;font-weight:600}
.foot-links a{color:var(--muted)}
.foot-links a:hover{color:var(--purple);text-decoration:none}
@media(max-width:850px){.docs-layout{grid-template-columns:1fr;gap:18px}.sidebar{position:static}.cards,.toc{grid-template-columns:1fr}}
"""

TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>{{TITLE}} — ReqLock Docs</title>
<script async src="https://www.googletagmanager.com/gtag/js?id=G-SMYNCH360S"></script>
<script>
window.dataLayer = window.dataLayer || [];
function gtag(){dataLayer.push(arguments);}
gtag('js', new Date());
gtag('set', 'linker', {'domains': ['reqlock.com', 'www.reqlock.com', 'my.rackset.com']});
gtag('config', 'G-SMYNCH360S');
gtag('config', 'AW-17017909520');
</script>
<meta name="description" content="{{DESC}}" />
<meta name="theme-color" content="#5e16eb" />
<link rel="canonical" href="{{CANON}}" />
<meta name="robots" content="index,follow,max-image-preview:large,max-snippet:-1" />
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'><defs><linearGradient id='g' x1='0' y1='0' x2='1' y2='1'><stop offset='0' stop-color='%235e16eb'/><stop offset='1' stop-color='%233858e9'/></linearGradient></defs><rect width='64' height='64' rx='14' fill='url(%23g)'/><path d='M22 28v-4a10 10 0 0 1 20 0v4h3a3 3 0 0 1 3 3v14a3 3 0 0 1-3 3H19a3 3 0 0 1-3-3V31a3 3 0 0 1 3-3h3zm5 0h10v-4a5 5 0 0 0-10 0v4z' fill='%23fff'/><circle cx='32' cy='38' r='3.4' fill='%23f4a91e'/><rect x='30.4' y='38' width='3.2' height='6' rx='1.6' fill='%23f4a91e'/></svg>" />
<style>{{CSS}}</style>
</head>
<body>
<header class="nav">
  <div class="wrap nav-in">
    <a href="{{BASE}}" class="brand">
      <svg class="logo" viewBox="0 0 64 64" aria-hidden="true"><defs><linearGradient id="lg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#5e16eb"/><stop offset="1" stop-color="#3858e9"/></linearGradient></defs><rect width="64" height="64" rx="14" fill="url(#lg)"/><path d="M22 28v-4a10 10 0 0 1 20 0v4h3a3 3 0 0 1 3 3v14a3 3 0 0 1-3 3H19a3 3 0 0 1-3-3V31a3 3 0 0 1 3-3h3zm5 0h10v-4a5 5 0 0 0-10 0v4z" fill="#fff"/><circle cx="32" cy="38" r="3.4" fill="#f4a91e"/><rect x="30.4" y="38" width="3.2" height="6" rx="1.6" fill="#f4a91e"/></svg>
      ReqLock
    </a>
    <nav class="nav-links">
      <a href="{{BASE}}">Home</a>
      <a href="{{BASE}}#features">Features</a>
      <a href="{{BASE}}#pricing">Pricing</a>
      <a href="{{BASE}}docs/" class="on">Docs</a>
      <a href="https://github.com/rackset/reqlock">GitHub</a>
    </nav>
    <a class="btn btn-primary" href="https://wordpress.org/plugins/reqlock/">Get the plugin</a>
  </div>
</header>
<section class="docs-hero">
  <div class="wrap">
    <div class="kicker">ReqLock Documentation</div>
    <h1>{{H1}}</h1>
    <p>{{LEAD}}</p>
  </div>
</section>
<div class="wrap docs-layout">
  <aside class="sidebar">
    <h2>Documentation</h2>
    {{SIDEBAR}}
    <div class="sep"></div>
    <a class="back" href="{{BASE}}">← Back to reqlock.com</a>
    <a class="back" href="https://wordpress.org/plugins/reqlock/">WordPress.org plugin page</a>
  </aside>
  <main class="doc">
    {{CONTENT}}
  </main>
</div>
<footer>
  <div class="wrap foot-in">
    <div>ReqLock is free software, GPL-2.0-or-later — by <a href="https://rackset.com/">Rackset DevOps Team</a>.</div>
    <div class="foot-links">
      <a href="{{BASE}}">Home</a>
      <a href="{{BASE}}docs/">Docs</a>
      <a href="https://wordpress.org/plugins/reqlock/">WordPress.org</a>
      <a href="https://github.com/rackset/reqlock">GitHub</a>
      <a href="{{BASE}}#pricing">ReqLock Pro</a>
    </div>
  </div>
</footer>
</body>
</html>
"""


def sidebar(slug):
    out = []
    for path, label in NAV:
        cls = ' class="on"' if path == slug else ""
        out.append(f'<a href="/docs/{path}"{cls}>{label}</a>')
    return "\n    ".join(out)


INDEX = """
<p>ReqLock is an <strong>outbound (egress) firewall for WordPress</strong>. It governs every call your site makes <em>out</em> to the internet — server-side through the WP HTTP API and browser-side through the rendered HTML — so you can stay online during an outage, stop slow third-party calls from stalling pages, strip trackers, and audit what your site contacts.</p>

<div class="callout"><strong>New in ReqLock 1.1:</strong> one-click Privacy preset (blocks curated trackers, analytics and external fonts while leaving functional calls intact), a configurable per-request timeout cap for allowed external calls, Block-list mode, and a developer hook API. <a href="/docs/configuration/">Configuration reference →</a></div>

<h2>Quick start</h2>
<ol>
  <li><strong>Install &amp; activate</strong> ReqLock from WordPress.org or upload the <code>reqlock</code> folder to <code>wp-content/plugins/</code>.</li>
  <li>Open <strong>ReqLock</strong> in the WordPress admin menu (the padlock icon).</li>
  <li>Choose a mode: <strong>Block all external</strong> for outage insurance, <strong>Block-list</strong> to block specific hosts, or click <strong>Enable privacy preset</strong> to block trackers, analytics and external fonts while keeping functional calls working.</li>
  <li>Optionally tune <strong>Server-side</strong>, <strong>Browser-side</strong>, the <strong>timeout cap</strong>, and your <strong>allow-list</strong>, then save.</li>
</ol>

<h2>Documentation map</h2>
<div class="cards">
  <div class="card"><h3><a href="/docs/configuration/">Configuration reference</a></h3><p>Every switch, mode, list and numeric field on the ReqLock settings screen — what it does, how it works and what it provides.</p></div>
  <div class="card"><h3><a href="/docs/how-it-works/">How it works</a></h3><p>The request lifecycle: server-side interception, HTML output buffering, the central block decision, the privacy preset matcher and the timeout cap.</p></div>
  <div class="card"><h3><a href="/docs/speed-optimization/">Speed optimization guide</a></h3><p>What ReqLock can and cannot fix for slow WordPress sites, how to test it, and how Pro localize, lazy-load and slow-host detection work alongside cache and CDN.</p></div>
  <div class="card"><h3><a href="/docs/features/">Features overview</a></h3><p>What Free and Pro provide, how each feature behaves, and what is planned next.</p></div>
  <div class="card"><h3><a href="/docs/pro/">ReqLock Pro guide</a></h3><p>Localize assets, lazy-load embeds/images, slow-host auto-block, unlimited + wildcard block-list, optimizer layer and Keyward licensing.</p></div>
  <div class="card"><h3><a href="/docs/developers/">Developer hooks</a></h3><p>Filters, actions and public methods for extending ReqLock, adding modes or customizing the privacy host list.</p></div>
  <div class="card"><h3><a href="/docs/troubleshooting/">Troubleshooting &amp; FAQ</a></h3><p>Common fixes: allow-listing a host, cache flushing, timeout values, privacy preset exceptions, fonts and offline setups.</p></div>
</div>

<h2>Core concepts</h2>
<h3>Modes</h3>
<div class="table-wrap"><table>
<thead><tr><th>Mode</th><th>What gets blocked</th><th>Best for</th></tr></thead>
<tbody>
<tr><td><strong>Block all external</strong> (<code>all</code>)</td><td>Every external host, except hosts you put on the allow-list. Your own domain and subdomains are always allowed.</td><td>Outage resilience, offline/staging copies, a hard privacy baseline.</td></tr>
<tr><td><strong>Block-list</strong> (<code>blocklist</code>)</td><td>Only hosts explicitly listed in the Block-list field. Everything else external is allowed.</td><td>Blocking a slow CDN, a specific tracker or a broken third-party service.</td></tr>
<tr><td><strong>Privacy preset</strong> (<code>privacy</code>)</td><td>Curated tracker, analytics, ad-network and third-party font hosts only; other external calls are allowed.</td><td>Everyday privacy without breaking payments, maps, APIs or embeds.</td></tr>
</tbody></table></div>

<h3>The single decision gate</h3>
<p>Every blocking layer — server-side WP HTTP API, external scripts, styles, resource hints, iframes, images and inline analytics — asks the same question: <code>should_block_host()</code> / <code>should_block_url()</code>. That makes behavior consistent across the page, and gives add-ons a single filter (<code>reqlock_should_block_host</code>) to influence every layer.</p>

<h3>What you get</h3>
<ul>
  <li><strong>Resilience:</strong> pages keep rendering when external services are cut or slow.</li>
  <li><strong>Performance:</strong> dead requests fail instantly; allowed slow requests are capped by the timeout setting.</li>
  <li><strong>Privacy:</strong> strip trackers and external fonts with one click, or block everything externally.</li>
  <li><strong>Visibility:</strong> the Detected-hosts panel logs every external host seen and where it came from.</li>
  <li><strong>Safety:</strong> inert when the master switch is off; own domain always allowed; reversible settings.</li>
</ul>
"""

CONFIGURATION = """
<p>This page documents every configuration option on the <strong>ReqLock</strong> admin screen. Settings are saved together; saving also flushes page/object caches so changes take effect immediately. The plugin is inert until the master switch is enabled.</p>

<h2>Master switch — Block external requests</h2>
<p><strong>Option:</strong> <code>master_enabled</code> (default <code>0</code>, off).</p>
<p><strong>What it does:</strong> turns the ReqLock firewall on or off globally. When off, ReqLock attaches no blocking hooks and removes no HTML; it is safe to leave installed.</p>
<p><strong>How it works:</strong> the constructor returns early when <code>master_enabled</code> is empty, so the <code>pre_http_request</code> blocker, browser dequeuing/output filtering and the timeout cap are not registered. The admin bar shows a closed green padlock when on, an open blue padlock when off but an optimizer add-on (Pro) is active, and a grey open padlock when idle.</p>
<p><strong>What it provides:</strong> a single reversible kill-switch for all ReqLock blocking, and a clear admin indicator of the current state.</p>

<h2>Mode</h2>
<p><strong>Option:</strong> <code>mode</code> — one of <code>all</code> (default), <code>blocklist</code>, or <code>privacy</code>.</p>
<p><strong>How it works:</strong> <code>should_block_host()</code> normalizes the host (<code>www.</code> stripped, lowercased), checks whether it belongs to your own site/subdomains (always allowed), logs it to the detected-hosts list, and then applies the active mode:</p>
<ul>
  <li><strong>Block all external (<code>all</code>):</strong> blocks every external host unless it matches the allow-list.</li>
  <li><strong>Block-list (<code>blocklist</code>):</strong> allows all external hosts except those matching the Block-list field.</li>
  <li><strong>Privacy preset (<code>privacy</code>):</strong> blocks only hosts in the curated privacy list (matching the host and its subdomains), unless the host is on the allow-list. Other external calls pass through untouched.</li>
</ul>
<p><strong>What it provides:</strong> choose between maximum isolation, precise host blocking, or everyday tracker/font privacy. Add-ons can register additional modes with the <code>reqlock_modes</code> filter.</p>

<h2>One-click Privacy preset</h2>
<p><strong>Button:</strong> <em>Enable privacy preset</em> (inside the Mode card).</p>
<p><strong>What it does:</strong> in one click it enables the master switch, sets mode to <code>privacy</code>, and enables every blocking layer: server-side WP HTTP API, external scripts, stylesheets, resource hints, iframes, inline analytics and external images. Your allow-list, Block-list field, logging and admin scope stay under your control.</p>
<p><strong>How it works:</strong> the button submits the settings form with a preset flag. The save handler overrides the mode/master/layer values before writing options, then flushes caches. In privacy mode the block decision checks the allow-list first, then checks the host (and its subdomains) against the curated list from <code>privacy_hosts()</code> — currently covering major analytics/tag managers (Google Analytics, Tag Manager, DoubleClick, Clarity, Hotjar, Mixpanel, Segment…), social/ad pixels (Meta, X/Twitter, TikTok, Pinterest, LinkedIn, Snap, Reddit, ad networks), and third-party font hosts (Google Fonts, Typekit, Bunny Fonts, Fast Fonts, cdnfonts…).</p>
<p><strong>What it provides:</strong> a safe privacy baseline that removes trackers and external fonts without breaking functional calls such as payment gateways, maps, APIs or WordPress updates. Put any host on the Allow-list to exempt it, or extend the preset with the <code>reqlock_privacy_hosts</code> filter.</p>

<h2>Server-side</h2>
<h3>Block outbound WP HTTP API</h3>
<p><strong>Option:</strong> <code>block_http_api</code> (default <code>1</code>).</p>
<p><strong>What it does:</strong> blocks outbound WordPress HTTP API calls (<code>wp_remote_*</code>, Requests) to external hosts before the request leaves the server.</p>
<p><strong>How it works:</strong> hooks <code>pre_http_request</code> at priority 0; if <code>should_block_url($url, 'http')</code> is true, returns a <code>WP_Error</code> with code <code>reqlock_blocked</code> instead of performing the request. Internal/site requests and allow-listed hosts continue normally. It does not intercept raw <code>curl</code>/<code>file_get_contents</code> in standalone scripts outside WordPress.</p>
<p><strong>What it provides:</strong> instant failure for dead/slow external APIs, license pings, update checks and analytics, without waiting for timeouts, and prevents server-side data leakage.</p>

<h3>External request timeout cap (seconds)</h3>
<p><strong>Option:</strong> <code>timeout_cap</code> (default <code>5</code>; range <code>0–60</code>, decimals allowed; <code>0</code> disables).</p>
<p><strong>What it does:</strong> limits how long an external WP HTTP API request may wait when it is allowed through (for example in Block-list or Privacy preset mode, or an allow-listed host in Block all mode).</p>
<p><strong>How it works:</strong> while the master switch is on, ReqLock hooks <code>http_request_args</code>. For external hosts only (own-site requests are skipped), it compares the cap with the request's current <code>timeout</code>: if no timeout is set or the existing timeout is larger, it lowers <code>timeout</code> to the cap; an already-shorter timeout is preserved. Requests that ReqLock blocks fail earlier in <code>pre_http_request</code>, so the cap affects only allowed calls.</p>
<p><strong>What it provides:</strong> bounded latency for slow third-party calls that must stay reachable, preventing 30–60 second hangs from stalling admin or front-end requests. Raise it for slow APIs your site genuinely depends on; set <code>0</code> to disable.</p>

<h2>Browser-side options</h2>
<p>Each browser toggle independently controls one layer of the rendered HTML sanitizer and dequeuing. The outer output buffer is registered when the firewall is on and any layer is active.</p>
<div class="table-wrap"><table>
<thead><tr><th>Option</th><th>Default</th><th>What it removes / replaces</th><th>How it works</th></tr></thead>
<tbody>
<tr id="block-scripts"><td><code>block_scripts</code></td><td>1</td><td>External <code>&lt;script src&gt;</code> tags</td><td>Dequeues/deregisters external WP scripts and replaces external script tags in HTML with a traceable comment.</td></tr>
<tr id="block-styles"><td><code>block_styles</code></td><td>1</td><td>External stylesheets (e.g. Google Fonts CSS)</td><td>Dequeues/deregisters external styles and removes external <code>&lt;link rel=stylesheet&gt;</code> tags; canonical/alternate/icon links are left alone.</td></tr>
<tr id="block-preconnect"><td><code>block_preconnect</code></td><td>1</td><td>External resource hints</td><td>Removes <code>preconnect</code>, <code>dns-prefetch</code>, <code>prefetch</code>, <code>preload</code> and <code>prerender</code> links to blocked hosts.</td></tr>
<tr id="block-iframes"><td><code>block_iframes</code></td><td>1</td><td>External iframes</td><td>Replaces blocked iframe elements with a styled local placeholder and comment (no browser request).</td></tr>
<tr id="block-inline-analytics"><td><code>block_inline_analytics</code></td><td>1</td><td>Inline analytics/pixel snippets</td><td>Matches known signatures (GA/GTM, Clarity, Meta Pixel, Hotjar, Yandex, TikTok, Pinterest, LinkedIn, X, Snap, Segment, Plausible, Ahrefs, etc.) and removes those inline script blocks.</td></tr>
<tr id="block-images"><td><code>block_images</code></td><td>0</td><td>External <code>&lt;img src&gt;</code></td><td>Replaces blocked external images with a transparent 1×1 GIF data URI. The privacy preset turns this on (only privacy-listed hosts match in that mode).</td></tr>
</tbody></table></div>
<p><strong>What these provide:</strong> no external browser requests for blocked resources, faster rendering and privacy protection, while preserving internal assets and allowed hosts.</p>

<h2>Scope &amp; logging</h2>
<ul>
  <li id="apply-in-admin"><strong>Also sanitize wp-admin</strong> (<code>apply_in_admin</code>, default <code>0</code>): extends browser-side HTML sanitization to wp-admin pages. Off by default to avoid disrupting admin tools; server-side blocking still applies everywhere.</li>
  <li id="logging"><strong>Log detected hosts</strong> (<code>logging</code>, default <code>1</code>): stores newly seen external hosts in the <code>reqlock_seen_hosts</code> option with first-seen time and best-effort source attribution. Writes happen once per request only when a new host appears. The panel shows Host, Source (plugin/theme/WordPress core/front-end context) and First seen; use <strong>Clear list</strong> to reset. <strong>What it provides:</strong> an audit of every external host your site talks to, making allow-list and block-list decisions easy.</li>
</ul>

<h2>Allow-list</h2>
<p><strong>Option:</strong> <code>allowlist</code> — newline/comma-separated hosts (bare hostnames or full URLs; <code>www.</code> is normalized).</p>
<p><strong>How it works:</strong> matches the host and all its subdomains. Used in <strong>Block all external</strong> mode to keep specific services reachable, and in <strong>Privacy preset</strong> mode to exempt a host from the curated privacy list. Ignored in Block-list mode (where everything not listed is allowed). Own domain and subdomains are always allowed regardless.</p>
<p><strong>What it provides:</strong> surgical exceptions — e.g. allow <code>api.openai.com</code> while blocking the rest of the internet, or allow <code>fonts.googleapis.com</code> if you intentionally use Google Fonts under the privacy preset.</p>

<h2>Block-list</h2>
<p><strong>Option:</strong> <code>blocklist</code> — newline/comma-separated hosts, used when Mode is <strong>Block-list</strong>.</p>
<p><strong>How it works:</strong> free entries match the <strong>exact host</strong> only, up to <strong>2 hosts</strong>; wildcard entries (<code>*.example.com</code>) and excess hosts are removed on save with a notice. ReqLock Pro raises the limit to unlimited and enables <code>*.example.com</code> matching for the apex and all subdomains via the <code>reqlock_blocklist_limit</code> and <code>reqlock_blocklist_wildcards</code> filters.</p>
<p><strong>What it provides:</strong> keep the site online and block just the problematic external hosts (for example a slow CDN or a noisy tracker) without cutting everything off.</p>

<h2>Detected external hosts panel</h2>
<p>Lists seen external hosts with source attribution and first-seen timestamps. It works in every mode, logs every external host seen (including allow-listed ones), and persists across requests. Use it with the Allow-list and Block-list fields to make data-driven decisions.</p>

<h2>wp-config.php conflict control</h2>
<p>ReqLock scans for a hard-coded <code>WP_HTTP_BLOCK_EXTERNAL</code> constant in <code>wp-config.php</code> or drop-in files. If found and writable, <strong>Disarm</strong> comments the line out safely (with an integrity check that only the prefix changed); <strong>Re-arm</strong> restores it. <strong>What it provides:</strong> makes ReqLock the single reversible switch for external blocking instead of an always-on core constant that blocks requests even when ReqLock is off.</p>

<h2>Admin bar indicator &amp; language</h2>
<p>A padlock in the WordPress admin bar reflects state: closed green = firewall blocking, open blue = firewall off but an optimizer add-on is active, open grey = idle. Bundled translations cover English, German, Spanish, French, Persian, Japanese and Simplified Chinese; they load locally so they work offline.</p>
"""

HOW = """
<p>ReqLock sits between WordPress and the outside world on two sides: PHP outbound HTTP requests, and the HTML the browser receives. Both sides share one block decision so behavior is predictable everywhere.</p>

<h2>1. Boot and mode selection</h2>
<p>On <code>plugins_loaded</code>, ReqLock loads settings (<code>reqlock_settings</code>) merged over defaults. When the master switch is off, it registers only the admin UI, the output-buffer bootstrap and admin-bar hooks — no blocking filters run. When on, it registers the server-side blocker, optional timeout cap, browser asset dequeuing and the output buffer.</p>

<h2>2. Server-side interception (WP HTTP API)</h2>
<p>ReqLock hooks <code>pre_http_request</code> at priority 0. For each outbound call it parses the URL; relative/data/blob/javascript URLs and own-domain hosts pass through. Otherwise it calls the central decision gate <code>should_block_host($host, 'http')</code>. If blocked, it returns a <code>WP_Error</code> immediately — no DNS lookup, socket, timeout or data transfer occurs. Allowed calls continue to WordPress's transport.</p>

<h2>3. Timeout cap for allowed calls</h2>
<p>While ReqLock is on and <code>timeout_cap &gt; 0</code>, the <code>http_request_args</code> filter runs before transport for every WP HTTP API request. It ignores own-site/internal hosts, and for external hosts sets <code>$args['timeout']</code> to the cap only when the current timeout is missing or larger than the cap. This means allow-listed hosts and hosts allowed in Block-list/Privacy modes cannot hang a page for a minute; requests with a deliberately shorter timeout keep their shorter value. Blocked requests never reach transport because <code>pre_http_request</code> already returned an error.</p>

<h2>4. The central block decision</h2>
<p><code>should_block_host($host, $context)</code> normalizes the host (lowercase, leading <code>www.</code> removed), determines whether it is external relative to the site host, and logs newly seen hosts with a best-effort source (<code>classify_file()</code>/call-stack for server-side; resource tag type for browser-side). Each mode resolves a verdict:</p>
<pre><code>all        → block = external &amp;&amp; !allowlisted
blocklist  → block = external &amp;&amp; matches block-list (exact free; wildcard Pro)
privacy    → block = external &amp;&amp; !allowlisted &amp;&amp; matches privacy host list (host + subdomains)</code></pre>
<p>The verdict is passed through the <code>reqlock_should_block_host</code> filter, so Pro modules or custom code can override or add blocks (for example slow-host auto-blocking). Every layer calls the same gate: HTTP, scripts, styles, hints, iframes, images and inline analytics.</p>

<h2>5. Privacy preset host matching</h2>
<p>The privacy list is a curated array of base hostnames. Matching treats each entry as the domain itself plus all subdomains: <code>google-analytics.com</code> matches <code>www.google-analytics.com</code> and <code>ssl.google-analytics.com</code>, while unrelated domains like <code>api.openai.com</code> do not match. The list is filterable through <code>reqlock_privacy_hosts</code>. The one-click button switches into privacy mode and enables every blocking layer; the preserve-functional promise comes from the list only containing trackers/analytics/ad networks and third-party font hosts, not generic API or service domains.</p>

<h2>6. Browser-side sanitizing and output buffering</h2>
<p>On <code>template_redirect</code> at priority <code>-9999</code>, ReqLock starts an output buffer when blocking is active and at least one HTML layer is on, or when an add-on has registered an HTML transform. That very early priority makes it the outermost buffer, so it also captures full-page-cache output. AJAX, REST, feeds and JSON requests are skipped.</p>
<ul>
  <li><strong>Dequeueing:</strong> on <code>wp_enqueue_scripts</code> and <code>wp_footer</code>, external registered scripts/styles are dequeued and deregistered before printing.</li>
  <li><strong>HTML pass:</strong> full HTML documents are processed with conservative regular expressions: external script tags, inline analytics snippets, external stylesheet/hint links, iframes and optional images are checked via <code>should_block_url()</code> and replaced with comments or placeholders. Canonical/alternate/icon links and internal URLs are untouched.</li>
  <li><strong>Extensibility:</strong> <code>reqlock_prefilter_html</code> lets add-ons rewrite URLs before blocking (Pro localize), and <code>reqlock_filter_html</code> transforms final HTML even when the firewall is off (Pro lazy-load).</li>
</ul>

<h2>7. Logging and admin experience</h2>
<p>New hosts are recorded once per request at shutdown (no per-request write unless new). The settings save handler validates the nonce/capability, enforces block-list policy, saves options, flushes page caches, and reloads settings immediately. The wp-config conflict scanner checks constants and drop-ins with explicit disarm/re-arm actions.</p>

<h2>8. Offline &amp; performance properties</h2>
<ul>
  <li>No external requests are made by the settings page itself — assets and translations are bundled locally.</li>
  <li>Blocked calls fail in PHP without network I/O; allowed calls get bounded by the timeout cap.</li>
  <li>Output filtering uses string transforms (no DOM parse), keeping overhead low while handling full-page caches.</li>
  <li>Own-site hosts and subdomains are whitelisted by construction; add-ons can extend decisions without patching core.</li>
</ul>
"""

FEATURES = """
<p>ReqLock is organized around four jobs — resilience, performance, privacy and development — with Free covering the complete outbound firewall and Pro adding automation and asset optimization on top.</p>

<h2>Free features</h2>
<div class="table-wrap"><table>
<thead><tr><th>Feature</th><th>What it provides</th><th>How it works</th></tr></thead>
<tbody>
<tr><td><strong>Master switch</strong></td><td>Instant, reversible global control over all outbound blocking.</td><td>Boolean setting; when off, ReqLock registers no blocking filters/output transforms.</td></tr>
<tr><td><strong>Block all external mode</strong></td><td>Outage insurance / hard offline privacy: stops every external server and browser call except your allow-list.</td><td>Central decision gate blocks any external host not allow-listed; server hook returns <code>WP_Error</code>; HTML transforms strip tags.</td></tr>
<tr><td><strong>Block-list mode</strong></td><td>Block only the hosts you name while the rest of the site stays online (free: 2 exact hosts).</td><td>Exact host matching in <code>should_block_host()</code>; excess/wildcards trimmed on save; Pro lifts both limits.</td></tr>
<tr><td><strong>Privacy preset</strong> <span class="pill green">1.1</span></td><td>One-click tracker/analytics/ad/font blocking without breaking functional calls.</td><td>Curated host list matched on host + subdomains; allow-list exceptions; enables all layers on click; filterable via <code>reqlock_privacy_hosts</code>.</td></tr>
<tr><td><strong>Per-category browser toggles</strong></td><td>Independent control over scripts, stylesheets, resource hints, iframes, inline analytics and external images.</td><td>Each layer has its own option checked during dequeueing and HTML filtering.</td></tr>
<tr><td><strong>Timeout cap</strong> <span class="pill green">1.1</span></td><td>Prevents slow allowed external HTTP calls from stalling pages.</td><td><code>http_request_args</code> filter lowers external request timeout to the configured seconds (default 5; 0 disables).</td></tr>
<tr><td><strong>Allow-list</strong></td><td>Keep selected external services reachable.</td><td>Host + subdomain matching; used in Block all and privacy modes.</td></tr>
<tr><td><strong>Detected-hosts panel</strong></td><td>Audit what external hosts your site contacts and where they originate.</td><td><code>reqlock_host_seen</code> + shutdown persistence; call-stack/enqueue classification for source labels.</td></tr>
<tr><td><strong>wp-config conflict control</strong></td><td>Reconciles hard-coded <code>WP_HTTP_BLOCK_EXTERNAL</code> so ReqLock remains the single switch.</td><td>Scans config/drop-ins; commented prefix disarm/re-arm with integrity and atomic writes.</td></tr>
<tr><td><strong>Full-page-cache compatibility</strong></td><td>Blocking also applies to cached HTML pages.</td><td>Outermost output buffer registered at <code>template_redirect</code> priority -9999.</td></tr>
<tr><td><strong>Admin bar indicator</strong></td><td>At-a-glance state (blocking / optimizing / idle).</td><td>Inline SVG padlock node in the WP admin bar.</td></tr>
<tr><td><strong>Developer hook API</strong> <span class="pill green">1.1</span></td><td>Companion plugins can extend blocking, modes, UI and HTML transforms without forking.</td><td>Filters/actions documented in <a href="/docs/developers/">Developer hooks</a>.</td></tr>
<tr><td><strong>Bundled translations</strong></td><td>Offline-ready UI in 7 languages (en, de, es, fr, fa, ja, zh).</td><td>Local <code>load_plugin_textdomain()</code> + compiled <code>.mo</code> files.</td></tr>
</tbody></table></div>

<h2>ReqLock Pro (add-on)</h2>
<p>Pro is a separate plugin that requires the free ReqLock plugin (minimum 1.1.0) and extends it through the hook API. Current build: <code>1.1.0</code>. Full configuration details are on the <a href="/docs/pro/">ReqLock Pro guide</a>.</p>
<div class="table-wrap"><table>
<thead><tr><th>Module</th><th>What it provides</th><th>How it works</th></tr></thead>
<tbody>
<tr><td><strong>Localize external assets</strong></td><td>Self-host fonts/JS/CSS/images: faster pages, GDPR-friendly fonts, and assets that keep working during an outage.</td><td>Queues remote URLs and downloads them on a cron tick into <code>uploads/reqlock-cache/</code>, rewrites enqueued URLs and HTML, and rewrites nested CSS <code>url()</code> references; serves cached copies while blocked.</td></tr>
<tr><td><strong>Lazy-load iframes &amp; images</strong></td><td>Defers heavy third-party embeds until clicked and adds native lazy-loading to images.</td><td>HTML filter replaces iframes with a click-to-load facade (+ small inline script) and adds <code>loading="lazy"</code> to images.</td></tr>
<tr><td><strong>Slow-host detection &amp; auto-block</strong></td><td>Finds slow external hosts, records latency history, attributes the source and optionally blocks them automatically.</td><td>Times requests via <code>http_request_args</code> + <code>http_api_debug</code>, stores per-host rolling samples, compares average to threshold/min samples, and hooks <code>reqlock_should_block_host</code> when auto-block is on.</td></tr>
<tr><td><strong>Unlimited + wildcard block-list</strong></td><td>No host cap and <code>*.example.com</code> matches apex + subdomains.</td><td>Raises <code>reqlock_blocklist_limit</code> to 0 and returns true from <code>reqlock_blocklist_wildcards</code>.</td></tr>
<tr><td><strong>Curated privacy list</strong> <span class="pill green">Pro 1.1</span></td><td>Expands the free Privacy preset with a categorized tracker/analytics/ad/social/replay/font list and daily remote updates.</td><td>Filters <code>reqlock_privacy_hosts</code> with bundled + cached categories; category toggles add/remove categories; daily feed fetch from <code>reqlock.com/trackers.json</code> is gated on an active license.</td></tr>
<tr><td><strong>Stats dashboard &amp; alerts</strong> <span class="pill green">Pro 1.1</span></td><td>Shows blocked/allowed calls, estimated HTTP wait avoided, top blocked hosts, slowest hosts and recent alerts; alerts on slow/failed hosts via email or webhook/Slack.</td><td>Hooks the central block decision and <code>http_api_debug</code>; batches counters once on <code>shutdown</code>; per-host cooldown and log; alert webhooks bypass the firewall.</td></tr>
<tr><td><strong>Optimizer vs Firewall layers</strong></td><td>Performance/privacy optimizers can run independently of the blocking switch; activity reporting shows effect.</td><td>Pro modules hook <code>reqlock_filter_html</code>/<code>reqlock_prefilter_html</code> and <code>reqlock_addon_active</code>; optimizers are on by default.</td></tr>
<tr><td><strong>Keyward licensing</strong></td><td>Verifies Pro licenses with offline grace; wrong/invalid status pauses updates/premium data without breaking the site.</td><td>Embedded Keyward client SDK (protocol v2) with signed local-key cache and periodic cron revalidation; fail-open on transport errors.</td></tr>
</tbody></table></div>

<h2>Planned / roadmap</h2>
<ul>
  <li><strong>Free 1.2+ candidates:</strong> per-page “what was blocked” report, auto-enable on detected outage (heartbeat), standalone-script guard, WP-CLI + REST toggle, per-page/post rules, multisite network controls.</li>
  <li><strong>Pro 1.x remaining:</strong> per-host action rules (Block · Localize · Allow · Monitor), settings import/export/profiles, WP update delivery bridge tied to license, priority support.</li>
  <li><strong>Pro post-1.0:</strong> auto-enable on outage, per-page/post rules, WP-CLI + REST, multisite network controls.</li>
</ul>
"""

PRO = """
<p>ReqLock Pro is a separate premium add-on plugin (<code>reqlock-pro</code>) that requires the free ReqLock plugin (1.1.0 or later) and extends it through the public hooks. It turns ReqLock from a kill-switch into an everyday egress manager. Premium code never ships in the WordPress.org free plugin.</p>
<p><strong>Get ReqLock Pro:</strong> monthly or annual plans — Solo ($4.90/mo or $49/yr, 1 site), Team ($9.90/mo or $99/yr, 5 sites), Business ($17.90/mo or $179/yr, 100 sites), Agency ($29.90/mo or $299/yr, unlimited sites) — are available at <a href="https://my.rackset.com/app/reqlock">my.rackset.com/app/</a>. The Speed Bundle adds RACKSET CDN Starter Edge for $9.90/mo or $99/yr. No setup fee. Your license key is issued automatically after payment and activates under Settings → ReqLock → License.</p>

<h2>Installation &amp; activation</h2>
<ol>
  <li>Install and activate the free <strong>ReqLock</strong> plugin first.</li>
  <li>Install and activate <strong>ReqLock Pro</strong>; it waits on <code>plugins_loaded</code> priority 20 after ReqLock registers.</li>
  <li>If ReqLock is missing or older than 1.1.0, an admin notice explains the requirement and Pro does nothing.</li>
  <li>Open ReqLock settings; Pro renders its cards in the add-on panel and replaces free upsell cards. Add your license key under License.</li>
</ol>

<h2>Localize external assets (flagship)</h2>
<p><strong>What it provides:</strong> downloads remote CSS/JS/images/fonts and serves them from your own site — faster pages, GDPR-friendly self-hosted Google Fonts, and assets that keep rendering when the internet is cut (fixes the page instead of only blocking it).</p>
<p><strong>Settings / defaults:</strong></p>
<ul>
  <li><code>localize_enabled</code> (default on): master switch for the localizer.</li>
  <li><code>localize_css</code> (on), <code>localize_js</code> (on), <code>localize_images</code> (off by default).</li>
  <li><code>localize_on_block</code> (on): serve locally cached copies when the firewall is blocking (outage resilience).</li>
</ul>
<p><strong>How it works:</strong> it hooks <code>reqlock_prefilter_html</code> and <code>wp_enqueue_scripts</code>, rewrites external asset URLs to local cache paths, and queues unknown URLs. A cron tick downloads queued assets into <code>uploads/reqlock-cache/</code>; CSS bodies are parsed to rewrite nested <code>url()</code> font/image references to local copies. While the firewall is active, cached copies satisfy the page and the original host is not contacted. Its own outbound fetches bypass the normal block verdict so localization works before the cache is populated.</p>

<h2>Lazy-load embeds &amp; images</h2>
<p><strong>What it provides:</strong> big Core Web Vitals and privacy wins — heavy third-party iframes (YouTube, Maps, etc.) load only after a visitor clicks, and external images get native <code>loading="lazy"</code>.</p>
<p><strong>Settings / defaults:</strong> <code>lazyload_iframes</code> (on) and <code>lazyload_images</code> (on).</p>
<p><strong>How it works:</strong> hooks <code>reqlock_filter_html</code> at priority 20 even when the firewall master switch is off. Iframes become a lightweight click-to-load facade with the original URL stored in a data attribute; a small inline script swaps in the real iframe on click. Images get the native lazy attribute.</p>

<h2>Auto-detect &amp; block slow hosts</h2>
<p><strong>What it provides:</strong> visibility into slow external calls, latency history across requests, source attribution (plugin/theme/core or enqueued handle), and optional automatic blocking of consistently slow hosts.</p>
<p><strong>Settings / defaults:</strong></p>
<ul>
  <li><code>slow_enabled</code> (on), <code>slow_threshold_ms</code> (3000 ms), <code>slow_min_samples</code> (5),</li>
  <li><code>slow_auto_block</code> (off by default), <code>slow_attribute</code> (on).</li>
</ul>
<p><strong>How it works:</strong> marks request start in <code>http_request_args</code> and elapsed time in <code>http_api_debug</code>; batches per-host samples and persists once on <code>shutdown</code>. Source attribution uses the enqueue registry and call-stack classification. When auto-block is enabled, <code>maybe_block()</code> hooks <code>reqlock_should_block_host</code> and blocks hosts whose average latency exceeds the threshold after enough samples. Locking/blocking pauses logging so measured data isn't distorted.</p>

<h2>Unlimited + wildcard block-list</h2>
<p><strong>What it provides:</strong> removes the free 2-host limit on Block-list entries and enables <code>*.example.com</code> wildcard patterns that match the apex and all subdomains.</p>
<p><strong>How it works:</strong> filters <code>reqlock_blocklist_limit</code> (returns 0 = unlimited) and <code>reqlock_blocklist_wildcards</code> (returns true); the free plugin's matcher then preserves wildcards and applies subdomain matching.</p>

<h2>Privacy preset &amp; curated tracker list</h2>
<p><strong>What it provides:</strong> supercharges the free one-click Privacy preset with a much larger categorized list of trackers, analytics, ad networks, social pixels, session-replay tools and third-party fonts — plus daily curated-list updates while your license is active.</p>
<p><strong>Settings / defaults:</strong></p>
<ul>
  <li><code>privacy_pro_enabled</code> (on): extend the free Privacy preset with the Pro list.</li>
  <li>Category toggles: <code>privacy_cat_analytics</code>, <code>privacy_cat_ads</code>, <code>privacy_cat_social</code>, <code>privacy_cat_replay</code>, <code>privacy_cat_fonts</code> (all on). Disabling a category removes those hosts from the preset, including matching base entries.</li>
  <li><code>privacy_auto_update</code> (on): fetch the curated feed daily.</li>
</ul>
<p><strong>How it works:</strong> the module filters <code>reqlock_privacy_hosts</code> to merge the bundled + cached feed hosts and subtract any disabled categories. A daily WP-Cron event fetches <code>https://reqlock.com/trackers.json</code> (filterable via <code>reqlock_pro_privacy_feed_url</code>), validates/sanitizes the host list and stores it in <code>reqlock_pro_privacy_feed</code>. Feed refreshes are license-gated — an inactive license keeps using the bundled/last-cached list but stops receiving updates. The free <strong>Enable privacy preset</strong> button automatically uses the expanded list; the Pro card also has a <strong>Refresh curated list now</strong> button. Hosts match the apex and all subdomains; the Allow-list still wins.</p>

<h2>Stats dashboard &amp; alerts</h2>
<p><strong>What it provides:</strong> visibility into outbound activity — blocked and allowed calls, estimated HTTP wait avoided, top blocked hosts, slowest hosts, error counts and recent alerts — plus email/webhook/Slack notifications when a host goes slow or fails.</p>
<p><strong>Settings / defaults:</strong></p>
<ul>
  <li><code>stats_enabled</code> (on), <code>stats_retention_days</code> (30).</li>
  <li><code>alerts_enabled</code> (on), <code>alerts_email</code> (defaults to WordPress admin email), <code>alerts_webhook</code> (optional JSON or Slack incoming webhook).</li>
  <li><code>alerts_slow</code> (on), <code>alerts_error</code> (on), <code>alerts_cooldown_h</code> (12 hours).</li>
</ul>
<p><strong>How it works:</strong> hooks the central <code>reqlock_should_block_host</code> filter to count blocked decisions and estimate wait avoided for blocked HTTP calls (using the configured timeout cap, default 5s). It times allowed external requests via <code>http_request_args</code>/<code>http_api_debug</code>, recording per-host counts, latency and failures. Counters are batched in memory and written once on <code>shutdown</code> to <code>reqlock_pro_stats</code>; daily history is pruned by retention. Slow-host alerts evaluate touched hosts against the Slow hosts threshold/min-samples (and the shared latency store); error alerts fire on <code>WP_Error</code>/timeouts/HTTP 5xx. Alerts are deduplicated by a per-host cooldown, logged in <code>reqlock_pro_alert_log</code>, delivered via <code>wp_mail</code> and/or webhook (with ReqLock's firewall bypassed for the webhook POST), and shown in the dashboard. <strong>Reset stats &amp; alert log</strong> clears the counters from the card.</p>

<h2>Optimizer vs Firewall layers</h2>
<p><strong>What it provides:</strong> performance/privacy optimizations that work even when the master firewall switch is off, with activity reporting that makes clear what is running.</p>
<p><strong>How it works:</strong> modules report activity through <code>reqlock_addon_active</code>, causing the admin bar to show the blue “optimizing” state when the firewall is off. Optimizers are enabled by default and hook the HTML filters; all upsells disappear when Pro is active.</p>

<h2>License (Keyward)</h2>
<p><strong>What it provides:</strong> validates your Pro license key against Rackset's Keyward licensing service and keeps working offline for a grace period if the service is briefly unreachable.</p>
<p><strong>How it works:</strong> embeds the Keyward client SDK (protocol v2), stores a signed local-key cache in <code>uploads/reqlock-pro-license</code> namespaced by protocol version, and runs a scheduled revalidation cron. Errors/timeouts fail open — the plugin keeps working; an inactive license pauses updates and premium data instead of breaking the site. A notice tells admins when the license is inactive; the License card lets you save &amp; verify or remove the key.</p>

<h2>Pro roadmap</h2>
<ul>
  <li>Per-host action rules in the detected-hosts panel (Block · Localize · Allow · Monitor).</li>
  <li>Settings import/export/profiles, priority support, WP update-delivery bridge tied to license.</li>
  <li>Post-1.0: auto-enable on outage, per-page/post rules, WP-CLI + REST, multisite controls.</li>
</ul>
<p><strong>Now shipped in Pro 1.1:</strong> the expanded curated privacy list + daily feed, and the stats dashboard + email/webhook/Slack alerts.</p>
"""


SPEED = """
<p>ReqLock is a <strong>speed optimization plugin for WordPress</strong> focused on one specific bottleneck: slow external calls and third-party assets. It is not a replacement for a cache plugin. Used together, they cover the two halves of WordPress performance — external calls and origin rendering, plus HTML caching and asset optimization.</p>

<div class="callout"><strong>Quick answer:</strong> ReqLock stops slow outbound WP HTTP API calls and render-blocking third-party fonts, scripts, trackers and iframes. It does not generate page cache, minify CSS/JS, optimize local images or fix slow hosting/TTFB. Pair it with your existing cache plugin and hosting.</div>

<h2>What ReqLock fixes — and what it does not</h2>
<div class="table-wrap"><table>
<thead><tr><th>Speed problem</th><th>ReqLock</th><th>How</th></tr></thead>
<tbody>
<tr><td>Plugins hanging on license checks, update checks, APIs or webhooks</td><td><span class="pill green">Yes</span></td><td>Server-side <code>pre_http_request</code> short-circuit fails blocked external calls instantly (0ms wait instead of a network timeout).</td></tr>
<tr><td>Allowed external calls with very long timeouts</td><td><span class="pill green">Free 1.1</span></td><td>Configurable timeout cap shortens external <code>wp_remote_*</code> calls (default 5 seconds).</td></tr>
<tr><td>Render-blocking Google Fonts, external scripts, analytics and trackers</td><td><span class="pill green">Free / Pro</span></td><td>Free strips external browser resources when blocking is enabled; Pro localizes fonts/JS/CSS so they keep working from your server.</td></tr>
<tr><td>Heavy YouTube/Maps embeds and offscreen images</td><td><span class="pill green">Pro</span></td><td>Click-to-load iframe facades and native <code>loading="lazy"</code> for images.</td></tr>
<tr><td>Identifying slow external hosts and blocking them automatically</td><td><span class="pill green">Pro</span></td><td>Records per-host latency and source attribution; optional auto-block when average latency exceeds the threshold (default 3000ms, min 5 samples).</td></tr>
<tr><td>HTML page cache, minify/combine CSS &amp; JS, critical CSS, DB cleanup, WebP/AVIF, slow hosting or TTFB</td><td><span class="pill" style="background:rgba(226,70,91,.12);color:#b02a3d">No</span></td><td>Use a dedicated cache plugin, image optimizer, CDN (such as RACKSET CDN) or better hosting.</td></tr>
</tbody></table></div>

<h2>How to test your slow WordPress site in 60 seconds</h2>
<ol>
  <li>Install and activate the free ReqLock plugin from WordPress.org.</li>
  <li>Open Settings → ReqLock and turn on detected-hosts logging.</li>
  <li>Open your slowest page or wp-admin screen (Plugins, Updates or Dashboard).</li>
  <li>Check the Detected-hosts panel: which external hosts appear, and do they come from a plugin, theme or WordPress core?</li>
  <li>Block or allow-list those hosts, then re-test with Query Monitor, your browser Network panel or PageSpeed Insights.</li>
</ol>

<h2>Free speed features</h2>
<ul>
  <li><strong>Fail-fast HTTP blocking:</strong> blocked external calls return a <code>WP_Error</code> immediately instead of waiting for a timeout.</li>
  <li><strong>Browser-side stripping:</strong> removes external scripts, stylesheets (Google Fonts), resource hints, iframes and inline analytics from rendered HTML.</li>
  <li><strong>Timeout cap:</strong> limits allowed external HTTP request timeouts so slow APIs cannot stall admin or front-end requests indefinitely.</li>
  <li><strong>Allow-list and per-category toggles:</strong> keep payments, maps or APIs working while blocking slow/noisy hosts.</li>
</ul>

<h2>Pro speed features</h2>
<ul>
  <li><strong>Localize assets:</strong> downloads external CSS/JS/images and nested <code>url()</code> font/image references into <code>uploads/reqlock-cache/</code>, then rewrites URLs to your own server. Uncached assets are queued on a cron tick.</li>
  <li><strong>Lazy-load embeds and images:</strong> replaces external iframes with a click-to-load facade and adds <code>loading="lazy"</code> to images without an explicit loading attribute.</li>
  <li><strong>Slow-host detection:</strong> records per-host average latency, max latency and source attribution; optionally auto-blocks hosts over the threshold when blocking is active.</li>
  <li><strong>Stats dashboard and alerts (Pro 1.1):</strong> estimated HTTP wait avoided, top blocked/slowest hosts, and email/webhook/Slack alerts.</li>
</ul>

<h2>Does ReqLock work with WP Rocket, LiteSpeed Cache or Cloudflare?</h2>
<p>Yes. ReqLock operates at the WordPress HTTP API and HTML output layers, so it works alongside page-cache plugins, CDNs and hosting stacks. If you use a full-page cache or CDN edge, purge its cache after changing ReqLock settings; ReqLock flushes WordPress page/object caches automatically on save.</p>

<h2>When a CDN helps too</h2>
<p>ReqLock reduces external-call delays and third-party requests. A CDN such as <strong>RACKSET CDN</strong> accelerates delivery of your own origin content from edge locations with caching, HTTP/3, TLS and DDoS protection. The <a href="https://my.rackset.com/app/reqlock">Speed Bundle</a> combines ReqLock Pro Solo with RACKSET CDN Starter Edge from $9.90/month or $99/year, with assisted DNS/CDN onboarding and no setup fee.</p>

<h2>Limitations</h2>
<ul>
  <li>Page caching, minification, CSS/JS combining, critical CSS, database optimization and image compression are outside ReqLock's scope.</li>
  <li>Server-side latency only measures WP HTTP API requests, not browser-side resources; browser assets are attributed via the enqueue registry where available.</li>
  <li>Standalone PHP scripts using raw <code>curl</code> or <code>file_get_contents</code> bypass the WordPress HTTP API and are not intercepted.</li>
  <li>Localized assets are downloaded on background cron ticks; very large assets above the 5 MB per-asset limit are not cached.</li>
</ul>
"""

DEVELOPERS = """
<p>ReqLock exposes a small stable API so companion plugins or site code can extend behavior without forking. All hooks use the <code>reqlock_</code> prefix.</p>

<h2>Filters</h2>
<h3><code>reqlock_should_block_host</code></h3>
<p>The central block decision, called by every layer.</p>
<pre><code>add_filter( 'reqlock_should_block_host', function ( $block, $host, $context, $reqlock ) {
    // $block   bool    ReqLock's verdict from active mode + allow/block/privacy lists
    // $host    string  normalized host (no leading www.)
    // $context string  http | script | style | resource-hint | iframe | image
    // $reqlock ReqLock plugin instance
    return $block;
}, 10, 4 );</code></pre>

<h3><code>reqlock_privacy_hosts</code></h3>
<p>Extend or customize the hosts blocked by the one-click Privacy preset. Entries match the host and all subdomains; the user's Allow-list still wins.</p>
<pre><code>add_filter( 'reqlock_privacy_hosts', function ( $hosts ) {
    $hosts[] = 'analytics.example.net';
    return $hosts;
} );</code></pre>

<h3><code>reqlock_modes</code></h3>
<p>Register additional blocking modes. Core ships <code>all</code>, <code>blocklist</code> and <code>privacy</code>.</p>
<pre><code>add_filter( 'reqlock_modes', function ( $modes ) {
    $modes['auto'] = __( 'Auto-block slow hosts', 'your-textdomain' );
    return $modes;
} );</code></pre>

<h3><code>reqlock_blocklist_limit</code> / <code>reqlock_blocklist_wildcards</code></h3>
<pre><code>add_filter( 'reqlock_blocklist_limit', function () { return 0; } ); // unlimited
add_filter( 'reqlock_blocklist_wildcards', '__return_true' );       // allow *.example.com</code></pre>

<h3><code>reqlock_filter_html</code> / <code>reqlock_prefilter_html</code></h3>
<p>Transform final HTML (fires even when the master switch is off, so optimizers work), or rewrite URLs before blocking transforms run. Registering either starts ReqLock's output buffer.</p>
<pre><code>add_filter( 'reqlock_prefilter_html', function ( $html, $reqlock ) {
    return $html; // rewrite external -> local BEFORE blocking
}, 10, 2 );

add_filter( 'reqlock_filter_html', function ( $html, $reqlock ) {
    return $html; // transform the fully rendered page
}, 10, 2 );</code></pre>

<h3><code>reqlock_addon_active</code></h3>
<p>Tell ReqLock an add-on optimizer is active while the firewall is off, so the admin-bar indicator shows the blue “optimizing” state.</p>
<pre><code>add_filter( 'reqlock_addon_active', '__return_true' );</code></pre>

<h2>Actions</h2>
<ul>
  <li><code>reqlock_host_seen( $host )</code> — fires the first time an external host is seen in a request (once per host/request).</li>
  <li><code>reqlock_handle_save( $reqlock )</code> — fires on a verified ReqLock settings save before core options are written; persist add-on fields here.</li>
  <li><code>reqlock_settings_after_cards( $reqlock )</code> — render add-on settings cards after core cards.</li>
  <li><code>reqlock_flushed_caches</code> — fires after ReqLock flushes page/object caches on settings change.</li>
</ul>

<h2>Public methods</h2>
<p>Access the instance with <code>ReqLock::instance()</code>.</p>
<div class="table-wrap"><table>
<thead><tr><th>Method</th><th>Returns / purpose</th></tr></thead>
<tbody>
<tr><td><code>modes()</code></td><td>Array of <code>mode-key =&gt; label</code>.</td></tr>
<tr><td><code>mode()</code></td><td>Active, validated mode key.</td></tr>
<tr><td><code>privacy_hosts()</code></td><td>Curated privacy host list (filtered via <code>reqlock_privacy_hosts</code>).</td></tr>
<tr><td><code>should_block_host( $host, $context = '' )</code></td><td>Bool — full decision including the filter.</td></tr>
<tr><td><code>should_block_url( $url, $context = '' )</code></td><td>Bool — parses host then calls <code>should_block_host()</code>.</td></tr>
<tr><td><code>cap_http_timeout( $args, $url )</code></td><td>Filter callback that caps allowed external HTTP timeouts.</td></tr>
<tr><td><code>site_host()</code></td><td>This site's host (no <code>www.</code>).</td></tr>
<tr><td><code>get_option_value( $key )</code></td><td>A stored setting value.</td></tr>
<tr><td><code>is_enabled()</code></td><td>Whether the master switch is on.</td></tr>
</tbody></table></div>
"""

TROUBLESHOOTING = """
<p>Answers to the most common configuration questions and troubleshooting steps.</p>

<div class="faq"><h3>My site broke something after enabling a preset — how do I recover?</h3>
<p>Turn the <strong>Master switch</strong> off and save; ReqLock is inert when off. Then investigate using the Detected-hosts panel: add the required host to the <strong>Allow-list</strong>, or switch from Block all mode to Block-list or Privacy preset mode. Saving flushes page caches automatically.</p></div>

<div class="faq"><h3>How do I keep one service working while blocking everything else?</h3>
<p>Use <strong>Block all external</strong> mode and add the service's host to the <strong>Allow-list</strong> (hosts and subdomains match automatically). The detected-hosts panel shows every host your site contacts so you can copy exact hostnames.</p></div>

<div class="faq"><h3>Does the Privacy preset break payment gateways, maps or APIs?</h3>
<p>No — it only blocks a curated list of tracker/analytics/ad-network and third-party font hosts. Functional external calls (payments, APIs, embeds on other domains) stay allowed. If a specific service overlaps the list, add its host to the Allow-list; you can also customize the list with the <code>reqlock_privacy_hosts</code> filter.</p></div>

<div class="faq"><h3>Why are the new strings or UI still showing old state in another language?</h3>
<p>ReqLock loads bundled <code>.mo</code> translations from <code>languages/</code>. If your site language is one of the bundled ones and strings look untranslated, confirm the plugin's <code>languages</code> folder was uploaded completely and clear any object cache.</p></div>

<div class="faq"><h3>Does it block Google Fonts?</h3>
<p>Yes. Block all mode and the one-click Privacy preset remove external Google Fonts stylesheets (and other third-party font hosts). For self-hosted Google Fonts and other assets, see the <a href="/docs/pro/">ReqLock Pro localize module</a>.</p></div>

<div class="faq"><h3>What timeout should I set for the timeout cap?</h3>
<p>Default <code>5</code> seconds matches WordPress's normal timeout and only trims longer per-request timeouts. If your site depends on slower external APIs, raise it (max 60s) or set <code>0</code> to disable the cap. Internal/site requests are never capped, and blocked requests fail before transport anyway.</p></div>

<div class="faq"><h3>Changes don't appear on cached pages.</h3>
<p>ReqLock flushes page/object caches when settings are saved. If you use an external full-page cache/CDN, purge it as well; ReqLock's output buffer is the outermost buffer so it processes cached HTML served through WordPress, but a CDN edge cache still needs its own purge.</p></div>

<div class="faq"><h3>wp-config.php conflict: what is WP_HTTP_BLOCK_EXTERNAL?</h3>
<p>It is a WordPress core constant that blocks all external HTTP requests regardless of plugin settings. ReqLock detects it, and can comment it out (Disarm) or restore it (Re-arm) with safety checks. Usually you want it disarmed so ReqLock controls blocking; if your host manages it, edit manually.</p></div>

<div class="faq"><h3>Will it stop license pings or updates?</h3>
<p>When blocking starts, external WP HTTP API calls fail fast unless allowed. That makes admin faster offline, but it also pauses update checks and license validations while blocking is active. Allow-list the specific hosts you need, or turn the firewall off when updating.</p></div>

<div class="faq"><h3>Does it work with caching plugins and full-page caches?</h3>
<p>Yes. The output filter runs as the outermost output buffer, so cached page HTML is processed too. Remember to purge your cache after changing settings if your caching plugin doesn't listen to ReqLock's flush hooks.</p></div>

<div class="faq"><h3>Can I test it offline / on staging?</h3>
<p>Yes — that is a core use case. Turn the master switch on with Block all external mode, and the site behaves as if the network is unplugged: no update checks, analytics, fonts, or license calls. Add fake data or local assets as needed for testing.</p></div>

<div class="faq"><h3>What about raw curl/file_get_contents in custom scripts?</h3>
<p>ReqLock hooks WordPress's HTTP API and rendered HTML only. Standalone PHP scripts that call <code>curl</code> or <code>file_get_contents</code> directly are outside WordPress's HTTP API and cannot be intercepted by a plugin; guard those scripts yourself.</p></div>

<div class="faq"><h3>Where do I get ReqLock Pro or see plans?</h3>
<p>See <a href="/docs/pro/">the Pro guide</a> or order a plan at <a href="https://my.rackset.com/app/reqlock">my.rackset.com/app/</a>. Pro requires the free ReqLock plugin (1.1.0+).</p></div>
"""

CONTENT = {
    "": ("ReqLock Documentation", "Everything you need to install, configure and extend ReqLock.", INDEX),
    "configuration/": ("Configuration reference", "Every ReqLock setting — what it does, how it works and what it provides.", CONFIGURATION),
    "how-it-works/": ("How ReqLock works", "The request lifecycle, central block decision, privacy matching, timeout cap and cache-safe output buffering.", HOW),
    "speed-optimization/": ("Speed optimization guide", "How ReqLock speeds up WordPress, what it does and does not fix, how to test it, and how it pairs with cache and CDN.", SPEED),
    "features/": ("Features overview", "What ReqLock Free and ReqLock Pro provide, how they work, and what is planned.", FEATURES),
    "pro/": ("ReqLock Pro guide", "Pro modules, settings, behavior and licensing.", PRO),
    "developers/": ("Developer hooks", "Filters, actions and public methods for extending ReqLock.", DEVELOPERS),
    "troubleshooting/": ("Troubleshooting & FAQ", "Common ReqLock questions, fixes and behaviors.", TROUBLESHOOTING),
}


def _slugify_heading(inner):
    text = html_lib.unescape(re.sub(r"<[^>]+>", "", inner)).strip().lower()
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")


def add_heading_ids(content):
    seen = {}
    def repl(m):
        tag, attrs, inner = m.group(1), m.group(2), m.group(3)
        if re.search(r"\bid\s*=", attrs):
            return m.group(0)
        slug = _slugify_heading(inner)
        if not slug:
            return m.group(0)
        if slug in seen:
            seen[slug] += 1
            slug = "%s-%d" % (slug, seen[slug])
        else:
            seen[slug] = 0
        return '<%s%s id="%s">%s</%s>' % (tag, attrs, slug, inner, tag)
    return re.sub(r"<(h[23])([^>]*)>(.*?)</\1>", repl, content, flags=re.S | re.I)


def build(site_dir):
    paths = []
    for slug, (h1, lead, content) in CONTENT.items():
        title, desc = next((t, d) for s, t, d in PAGES if s == slug)
        canon = BASE + "docs/" + slug
        html = (TEMPLATE
                .replace("{{CSS}}", CSS)
                .replace("{{TITLE}}", title)
                .replace("{{DESC}}", desc)
                .replace("{{CANON}}", canon)
                .replace("{{BASE}}", BASE)
                .replace("{{H1}}", h1)
                .replace("{{LEAD}}", lead)
                .replace("{{SIDEBAR}}", sidebar(slug))
                .replace("{{CONTENT}}", add_heading_ids(content)))
        out = Path(site_dir) / "docs" / slug
        out.mkdir(parents=True, exist_ok=True)
        (out / "index.html").write_text(html, encoding="utf-8")
        paths.append("docs/" + slug)
    return paths
