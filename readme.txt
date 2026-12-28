=== ReqLock – WordPress Speed Optimization & Outbound Firewall ===
Contributors: rackset
Tags: performance, speed optimization, google fonts, firewall, privacy
Requires at least: 5.0
Tested up to: 7.1
Requires PHP: 7.2
Stable tag: 1.1.2
License: GPLv2 or later
License URI: https://www.gnu.org/licenses/gpl-2.0.html

Speed up WordPress: block slow external requests, Google Fonts, third-party scripts & trackers. Outbound firewall for speed, privacy & resilience.

== Description ==

**ReqLock** — also written **RequestLock** or **Request Lock** — is a **WordPress speed optimization plugin** and outbound (egress)
firewall in one. It stops slow external HTTP requests, render-blocking Google Fonts, third-party scripts, trackers, and
plugin phone-home calls from stalling your front end and **wp-admin**.

Modern WordPress sites are noisy: update checks, license pings, analytics, tag managers, external fonts, embedded widgets,
AI APIs, and assorted "phone-home" calls all reach out to servers you do not control. When those servers are slow, blocked,
or down, your pages and your dashboard pay the price in waiting time — and every one of them is a place your visitors' data
leaks out. ReqLock lets you shut that traffic off at will, instantly and reversibly, without editing theme files or hunting
down plugins.

**Built for WordPress speed optimization, resilience, and privacy:**

* **Speed up a slow WordPress site** — blocked external calls return instantly instead of stalling front-end, wp-admin, cron,
  and AJAX requests on long network timeouts.
* **Disable external Google Fonts and third-party scripts** — removes external `<link rel="stylesheet">`, `<script src>`,
  resource hints, iframes, and inline analytics from rendered HTML before the browser requests them.
* **Cap timeouts for allowed calls** — keep essential APIs reachable while limiting how long slow hosts can hang
  (default 5s, configurable 0–60s).
* **Go further with ReqLock Pro** — localize Google Fonts, JS, and CSS to your own server, lazy-load images and embeds,
  and auto-block consistently slow hosts.
* **Keep the site online during outages** — when external connectivity is cut or restricted, pages keep serving from local
  assets and wp-admin stops hanging on dead requests.
* **Strip trackers for privacy** — remove analytics, pixels, and phone-home requests so visitor data stays on your server.

= WordPress speed optimization: what ReqLock fixes =

Slow WordPress sites are often waiting on third-party services, not on WordPress itself. A single unreachable analytics,
font, or license server can stall a page render for seconds. ReqLock attacks that external-call bottleneck at the network
layer:

* **Fail-fast WP HTTP API** — outbound `wp_remote_*` calls to blocked hosts return a `WP_Error` immediately instead of
  waiting for a network timeout. This speeds up front-end renders, wp-admin screens, cron jobs, and AJAX requests.
* **Strip render-blocking assets** — removes external stylesheets (including Google Fonts), external scripts, resource hints
  (`preconnect`, `dns-prefetch`, `preload`, `prefetch`), external iframes, and inline analytics snippets from rendered HTML.
* **Timeout cap for allowed calls** — if a third-party API must stay reachable, the configurable timeout cap stops it from
  hanging requests indefinitely.
* **ReqLock Pro speed features** — download and serve external fonts, JS, and CSS locally (self-hosted, GDPR-friendly, cached
  under `uploads/reqlock-cache/`), replace heavy YouTube/Maps embeds with click-to-load facades, add native `loading="lazy"`
  to images, and detect and auto-block hosts that repeatedly exceed your latency threshold.

ReqLock is **not** a caching plugin: it does not replace page caching, minification, image compression, or a CDN. It removes
the external-call stalls that page caching cannot fix. Use it alongside your existing cache plugin and CDN — the output filter
runs as the outermost buffer, so it also covers cached page views.

= Use cases =

* **Speeding up a sluggish WordPress site.** A single slow analytics, font, or license host can add seconds to every page
  load and wp-admin screen. ReqLock makes those calls fail fast instead of blocking the render, and Pro can serve local copies
  of assets that must keep working.
* **Outage / shutdown resilience.** When upstream connectivity is throttled or blocked, a normal WordPress site stalls on
  every external call. Flip ReqLock on and the site keeps serving from local resources — admin included.
* **Privacy / no-tracking deployments.** Run a site that provably makes no third-party requests — useful for privacy-first
  projects, internal tools, and compliance-sensitive setups.
* **Local & staging development.** Clone production to a laptop or staging box and ReqLock keeps it from phoning home: no
  analytics fired from a test copy, no license pings, no WordPress.org update checks slowing down `wp-admin` while you build.
  The site behaves the same with the network unplugged — ideal for offline coding, demos, and air-gapped boxes.
* **Auditing what a site talks to.** The Detected-hosts panel logs every external host the site reaches, so you can see
  exactly who your themes and plugins contact — then decide what to allow and what to cut.

= Disable Google Fonts and external scripts in WordPress =

Turn ReqLock on under **Settings → ReqLock** to strip external Google Fonts and third-party scripts/styles from rendered
pages by default. The one-click **Privacy preset** also blocks known analytics, tracker, ad-network, and third-party font
hosts. If you want to keep your typography, **ReqLock Pro** localizes Google Fonts and other external CSS/JS to your own
server so the design still works without requests to Google. To block only specific hosts while the rest of the site stays
online, use **Block-list mode** (free: up to 2 exact hosts; Pro: unlimited hosts and wildcard subdomains).

= What it blocks =

**Server-side (PHP / WP HTTP API)**

* Outbound `wp_remote_*` requests to external hosts: WordPress.org update/version checks, analytics, AI APIs (OpenAI,
  Gemini), remote fonts, license/phone-home pings, etc. They fail instantly instead of timing out.
* **Timeout cap for allowed calls** — caps the HTTP timeout of external requests that are allowed through (default 5s,
  configurable 0–60s) so slow third-party hosts fail fast.

**Browser-side (rendered HTML)**

* External `<script src>` and external `<link rel="stylesheet">` (e.g. Google Fonts)
* Resource hints: `preconnect` / `dns-prefetch` / `preload` / `prefetch`
* External `<iframe>` (replaced with a clean local placeholder)
* Inline analytics snippets: Google Analytics / Tag Manager, Microsoft Clarity, Ahrefs, Meta Pixel, Hotjar, Yandex, TikTok,
  Pinterest, LinkedIn, Twitter/X, Snap, Segment, Plausible
* Optional: external `<img>` (transparent placeholder)

= Key behavior =

* Your own domain and all its subdomains are **always allowed**.
* **Allow-list** for any other hosts that must stay reachable.
* **Detected-hosts panel** logs every external host seen, so you can build the allow-list fast.
* **Per-category toggles** — turn each blocking layer on/off independently.
* **One-click privacy preset** — blocks curated trackers, analytics, ad networks and third-party font hosts (Google Fonts,
  Typekit, etc.) while leaving functional external calls reachable. Your allow-list always wins; extend the list via the
  `reqlock_privacy_hosts` filter.
* **Block-list mode** — keep the site online and block only the hosts you list (free: up to 2 exact hosts; Pro lifts the cap
  and enables wildcard subdomains).
* **External request timeout cap** — caps the timeout of allowed `wp_remote_*` calls so slow hosts fail fast instead of
  stalling pages.
* **wp-config conflict control** — detects a hard-coded `WP_HTTP_BLOCK_EXTERNAL` constant and lets you disarm it (comment
  it out) or re-arm it (restore it) in one click, so ReqLock is the single switch for external blocking. Edits are
  reversible, integrity-checked, and atomic.
* **Inert when OFF** — with the master switch off, the plugin does nothing, so it is safe to keep installed and flip on only
  when needed.
* **Works over full-page caches** — the output filter runs as the outermost buffer, so it covers cached page views too.

== Installation ==

1. Upload the `reqlock` folder to `/wp-content/plugins/`, or install the ZIP from **Plugins → Add New → Upload Plugin**.
2. Activate **ReqLock** from the **Plugins** screen.
3. Go to **Settings → ReqLock**.
4. Turn the **master switch ON** when you want to block slow external requests, cut trackers/fonts, or work offline. It is
   **OFF** by default, so activation alone changes nothing.

== Frequently Asked Questions ==

= Is ReqLock a WordPress speed optimization plugin? =
Yes. ReqLock targets the external-call bottleneck that page caching cannot fix: outbound WP HTTP API requests, Google Fonts,
third-party scripts, trackers, iframes, and embeds. Blocked calls fail instantly instead of waiting on network timeouts, and
the timeout cap stops allowed external calls from hanging. It is designed to work alongside a cache plugin, image optimizer,
and CDN rather than replace them.

= How do I block external HTTP requests in WordPress? =
Install ReqLock, go to **Settings → ReqLock**, and turn the master switch ON. Every outbound `wp_remote_*` request to an
external host is then blocked instantly (with an allow-list for exceptions you want to keep). To block only certain hosts
while the site otherwise stays online, switch to **Block-list mode** — or click **Enable privacy preset** to block trackers,
analytics and external fonts while leaving functional calls reachable.

= How do I disable Google Fonts in WordPress with ReqLock? =
Go to **Settings → ReqLock**, turn the master switch ON, and keep **External stylesheets** enabled (on by default). ReqLock
removes external Google Fonts and other third-party stylesheets from rendered HTML, so the browser makes no request to those
hosts. The privacy preset does the same in one click. If you want to keep your typography instead of removing it, ReqLock Pro
localizes Google Fonts and other external CSS/JS to your own server.

= How do I block external scripts and third-party requests in WordPress? =
Turn ReqLock on to block external server-side requests and strip external `<script src>`, `<link rel="stylesheet">`,
resource hints, and iframes from the front end. To block only specific hosts while keeping everything else online, use
Block-list mode. The Detected-hosts panel shows every external host your theme and plugins contact.

= Does ReqLock lazy-load images? =
The free plugin focuses on blocking external requests and removing third-party assets. **ReqLock Pro** adds native
`loading="lazy"` to images, click-to-load facades for YouTube/Maps embeds, per-host latency detection, and automatic blocking
of slow hosts. See [reqlock.com](https://reqlock.com/) for Pro features and pricing.

= Does ReqLock improve Core Web Vitals? =
It can. Removing render-blocking external fonts, scripts, and third-party requests — and failing slow outbound calls
instantly — reduces wait time that can affect LCP and TBT. Measure your own site before and after with PageSpeed Insights or
your browser Network panel; results depend on which external resources you load.

= How do I stop WordPress from "phoning home" or sending visitor data externally? =
Turn ReqLock on. It strips analytics, trackers, external fonts, iframes, and phone-home pings on both the server side and the
browser side, so nothing about your visitors leaves your server.

= Does it block or disable external Google Fonts? =
Yes. ReqLock removes external stylesheets such as Google Fonts (and other third-party CSS/JS) from your rendered pages, so no
request is made to those hosts. The privacy preset blocks Google Fonts and other third-party font hosts in one click.
Downloading and self-hosting those fonts locally is available in ReqLock Pro — https://reqlock.com/.

= What does the privacy preset do? =
One click switches ReqLock to Privacy preset mode and enables the blocking layers. It blocks a curated list of known
trackers, analytics, ad networks and third-party font hosts (for example Google Analytics, Tag Manager, Meta Pixel, Hotjar,
Clarity, DoubleClick, Google Fonts, Typekit) while leaving functional external calls intact. Hosts on your Allow-list are
always allowed, and developers can extend the preset with the `reqlock_privacy_hosts` filter.

= What is the external request timeout cap? =
When ReqLock is ON, the timeout cap limits how long an allowed outbound `wp_remote_*` call may wait (default 5 seconds;
configurable from 0 to 60 seconds, 0 disables). If a plugin already set a shorter timeout, that shorter value is kept. It
applies only to external hosts — your own domain and internal requests are untouched.

= Does it help with GDPR / privacy compliance? =
It can. By blocking third-party requests (analytics, fonts, pixels, embeds), ReqLock prevents visitor data from being sent to
external services without consent — and the Detected-hosts panel shows you exactly which hosts your themes and plugins
contact, so you decide what to allow.

= Will activating it break my site? =
No. With the master switch OFF the plugin is completely inert. Even when ON, your own domain and its subdomains are always
allowed.

= When should I turn the master switch ON? =
Any time you want to cut the site off from external services: during an internet outage/restriction, to stop slow
third-party calls from dragging down load times, to strip trackers for privacy, or to take a staging/local copy fully offline
while you develop.

= Can I use it to develop offline? =
Yes — that's a core use case. Turn the master switch ON and the install stops reaching out to WordPress.org, analytics,
license servers, fonts, and other remote hosts. Your local or staging site then loads and behaves the same with the network
unplugged, and never fires tracking or phone-home calls from a non-production copy.

= Does it work with caching plugins? =
Yes. The output filter runs as the outermost output buffer, so it also filters cached page views (tested with full-page
cache plugins). ReqLock works alongside page-cache plugins, CDNs, and hosting stacks; purge your page cache or CDN edge cache
after changing ReqLock settings if needed.

= Does it affect wp-admin? =
Server-side request blocking applies everywhere (which makes the admin faster when the network is down). Browser-side HTML
sanitizing runs on the front-end by default; you can optionally enable it for wp-admin too.

= How do I keep one external service working while blocking the rest? =
Add its host to the Allow-list. The Detected-hosts panel lists everything ReqLock sees, so you can copy hosts from there.

= What about custom PHP scripts that bypass WordPress? =
Standalone scripts that use raw `curl`/`file_get_contents` outside WordPress are not interceptable by a plugin and must guard
their own external calls.

== Screenshots ==

1. The ReqLock settings page — master switch, per-category toggles, allow-list, and the detected-hosts panel.

== Changelog ==

= 1.1.2 =
* Improved: refreshed plugin listing title, short description, tags, and long description to highlight WordPress speed optimization, blocking slow external requests, Google Fonts, and third-party scripts.
* Improved: added speed-optimization FAQs, Core Web Vitals guidance, and clearer Free vs ReqLock Pro feature descriptions. No functional changes.

Documentation and ReqLock Pro: [reqlock.com](https://reqlock.com/)

Developed and maintained by Rackset: [rackset.com](https://rackset.com/)

= 1.1.1 =
* Improved: Allow-list and Block-list hints now use `.ae` and `.de` example domains.
* Improved: every setting section/toggle has a `?` documentation link to the matching item in the ReqLock configuration reference.

Documentation and ReqLock Pro: [reqlock.com](https://reqlock.com/)

Developed and maintained by Rackset: [rackset.com](https://rackset.com/)

= 1.1.0 =
* New: **Block-list mode** — block specific external hosts while the rest of the site stays online (free: up to 2 hosts).
* New: **One-click privacy preset** — blocks curated trackers, analytics and third-party font hosts while leaving functional external calls intact (allow-list exceptions supported; extendable via `reqlock_privacy_hosts`).
* New: **Per-request timeout cap** for allowed external calls — configurable 0–60s (default 5s; 0 disables) so slow hosts fail fast.
* New: developer **hook API** so companion plugins can extend ReqLock's blocking without forking (see `docs/HOOKS.md`).
* Improved: prominent ReqLock Pro promotion at the bottom of the settings page with links to https://reqlock.com/.
* Unified the block decision across every layer (server-side + rendered HTML) behind a single, filterable gate.

= 1.0.0 =
* Initial public release.
* Server-side blocking of outbound WP HTTP API requests to external hosts (with allow-list).
* Browser-side sanitization: external scripts, styles, resource hints, iframes, inline analytics, and (optional) images.
* wp-config conflict control: detect, disarm, and re-arm a hard-coded `WP_HTTP_BLOCK_EXTERNAL` constant.
* Output filter runs as the outermost buffer, so it covers full-page-cache hits.
* Per-category toggles, allow-list, detected-hosts log, and an admin-bar active-mode indicator.
* Translations: English, 日本語 (Japanese), 简体中文 (Simplified Chinese), Español, Deutsch, Français, فارسی (Persian).

== Upgrade Notice ==

= 1.1.2 =
Updated plugin description and documentation for WordPress speed optimization and performance features. No settings change required.

= 1.1.1 =
Refreshes setting hints and adds direct documentation help links. No settings change required.

= 1.1.0 =
Adds Block-list mode, one-click Privacy preset (blocks trackers, analytics & external fonts while keeping functional calls), an external request timeout cap, and a developer hook API. No settings change required.

= 1.0.0 =
First public release of ReqLock.

== Credits ==

Documentation and ReqLock Pro: [reqlock.com](https://reqlock.com/)

Developed and maintained by the Rackset DevOps Team: [rackset.com](https://rackset.com/)
