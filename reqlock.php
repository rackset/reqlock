<?php
/**
 * Plugin Name:       ReqLock – Block External Requests & Outbound Firewall
 * Plugin URI:        https://reqlock.com/
 * Description:        An outbound (egress) firewall for WordPress: control every external call the site makes — server-side (WP HTTP API: analytics, wordpress.org, OpenAI/Gemini, etc.) and browser-side (external scripts, styles, fonts, iframes, analytics). Three uses in one switch — resilience (keep the site up when the internet is cut or restricted), performance (slow/dead third-party calls fail instantly instead of stalling front-end and admin page loads), and privacy (strip trackers and phone-home requests).
 * Version:           1.1.1
 * Author:            Rackset
 * Author URI:        https://rackset.com/
 * License:           GPL-2.0-or-later
 * Text Domain:       reqlock
 * Domain Path:       /languages
 *
 * فارسی: «رک لاک (ریکوئست لاک)» — فایروالِ درخواست‌های خروجیِ وردپرس. کنترل همهٔ فراخوانی‌های خارجی
 * (سمت سرور و سمت مرورگر) برای سه هدف: تاب‌آوری در زمان قطع/محدودیت اینترنت، کارایی (حذف
 * درخواست‌های کند یا بی‌پاسخ)، و حریم خصوصی (حذف ردیاب‌ها و فراخوانی‌های phone-home).
 */

if (!defined('ABSPATH')) {
    exit;
}

class ReqLock {

    const OPT  = 'reqlock_settings';
    const SEEN = 'reqlock_seen_hosts';
    const VER  = '1.1.1';

    /** @var ReqLock */
    private static $instance;

    /** @var array */
    private $opts;

    /** @var array hosts blocked during this request (for the "detected hosts" panel) */
    private $session_hosts = array();

    public static function instance() {
        if (!self::$instance) {
            self::$instance = new self();
        }
        return self::$instance;
    }

    private function __construct() {
        $this->opts = $this->get_opts();

        // ---- Admin UI (always available so you can toggle the switch) ----
        add_action('admin_menu', array($this, 'admin_menu'));
        add_action('admin_init', array($this, 'maybe_save'));
        add_action('admin_enqueue_scripts', array($this, 'admin_assets'));
        add_filter('plugin_action_links_' . plugin_basename(__FILE__), array($this, 'action_links'));
        add_action('admin_bar_menu', array($this, 'admin_bar'), 100);
        add_action('init', array($this, 'load_textdomain'));

        // Output buffer — registered on every front-end request. start_buffer() decides at
        // template_redirect (after add-ons have loaded) whether to actually capture: for
        // blocking (master switch ON) and/or for add-ons that hook `reqlock_filter_html`
        // (e.g. ReqLock Pro localize / lazy-load). Very EARLY priority so it is the OUTERMOST
        // buffer — it must wrap full-page-cache plugins (which serve via readfile()+exit or
        // ob_get_clean() at template_redirect 0), so we also filter cached-page hits.
        add_action('template_redirect', array($this, 'start_buffer'), -9999);

        // ---- Active blocking only when the master switch is ON ----
        if (!$this->is_enabled()) {
            return;
        }

        // 1) Server-side: block outbound WP HTTP API requests to external hosts.
        if ($this->opt('block_http_api')) {
            add_filter('pre_http_request', array($this, 'block_http'), 0, 3);
        }

        // 1b) Performance: cap the timeout of external HTTP requests allowed through.
        if ((float) $this->opt('timeout_cap') > 0) {
            add_filter('http_request_args', array($this, 'cap_http_timeout'), 10, 2);
        }

        // 2) Dequeue WP-enqueued external scripts/styles cleanly (before they print).
        add_action('wp_enqueue_scripts', array($this, 'dequeue_external'), 9999);
        add_action('wp_footer', array($this, 'dequeue_external'), 0);

        // Persist newly-detected external hosts once per request (no per-request DB writes unless new).
        add_action('shutdown', array($this, 'persist_seen_hosts'), 99);
    }

    /* =========================================================================
     *  Options
     * ========================================================================= */

    public static function defaults() {
        return array(
            'master_enabled'         => 0, // OFF on install — flip ON when internet is cut
            'block_http_api'         => 1, // server-side WP HTTP API
            'block_scripts'          => 1, // <script src="external">
            'block_styles'           => 1, // <link rel=stylesheet href="external">
            'block_preconnect'       => 1, // <link rel=preconnect/dns-prefetch/preload/prefetch>
            'block_iframes'          => 1, // <iframe src="external">
            'block_inline_analytics' => 1, // inline GA/GTM/Clarity/Ahrefs/Pixel snippets
            'block_images'           => 0, // <img src="external"> -> transparent placeholder
            'apply_in_admin'         => 0, // also sanitize wp-admin output (off by default)
            'logging'                => 1, // record detected external hosts
            'mode'                   => 'all', // 'all' = block every external host (allow-list exceptions); 'blocklist' = allow all except listed hosts; 'privacy' = block curated trackers/analytics/fonts
            'allowlist'              => '', // newline/comma separated hosts to ALLOW (used in 'all' and 'privacy' modes)
            'blocklist'              => '', // newline/comma separated hosts to BLOCK (used in 'blocklist' mode)
            'timeout_cap'            => 5, // seconds; caps timeout of allowed external HTTP requests while firewalling (0 = off)
        );
    }

    private function get_opts() {
        $saved = get_option(self::OPT, array());
        if (!is_array($saved)) {
            $saved = array();
        }
        return array_merge(self::defaults(), $saved);
    }

    private function opt($key) {
        return isset($this->opts[$key]) ? $this->opts[$key] : null;
    }

    public function is_enabled() {
        return !empty($this->opts['master_enabled']);
    }

    /** Is the admin UI locale Persian? (used only to pick the credit brand) */
    private function is_fa() {
        $loc = function_exists('get_user_locale') ? get_user_locale() : get_locale();
        return strpos((string) $loc, 'fa') === 0;
    }

    /**
     * Load bundled translations from /languages. Called on the `init` hook (see
     * constructor) so it never runs too early. Intentionally kept despite the
     * "not needed since 4.6 on .org" notice: this plugin is built to work OFFLINE,
     * and we support WordPress 5.0+. Before 6.7, just-in-time loading reads only the
     * language-pack directory, not a plugin's bundled /languages — and on an offline
     * site those packs can never be downloaded. So the bundled .mo files
     * (ja, zh_CN, es_ES, de_DE, fr_FR, fa_IR) must be registered explicitly.
     */
    public function load_textdomain() {
        // phpcs:ignore PluginCheck.CodeAnalysis.DiscouragedFunctions.load_plugin_textdomainFound -- bundled translations are required for offline use.
        load_plugin_textdomain('reqlock', false, dirname(plugin_basename(__FILE__)) . '/languages');
    }

    private function should_filter_output() {
        if (is_admin() && !$this->opt('apply_in_admin')) {
            return false;
        }
        return $this->opt('block_scripts') || $this->opt('block_styles')
            || $this->opt('block_preconnect') || $this->opt('block_iframes')
            || $this->opt('block_inline_analytics') || $this->opt('block_images');
    }

    /* =========================================================================
     *  External-host detection
     * ========================================================================= */

    private function base_host() {
        $h = wp_parse_url(home_url(), PHP_URL_HOST);
        return strtolower(preg_replace('/^www\./i', '', (string) $h));
    }

    /** Parse a newline/comma separated host list (bare hosts or full URLs) into normalized hosts. */
    private function parse_hosts($raw) {
        $parts = preg_split('/[\s,]+/', (string) $raw, -1, PREG_SPLIT_NO_EMPTY);
        $out = array();
        foreach ($parts as $p) {
            $p = strtolower(trim($p));
            // accept full URLs or bare hosts
            if (strpos($p, '://') !== false) {
                $p = wp_parse_url($p, PHP_URL_HOST);
            }
            $p = preg_replace('/^www\./i', '', (string) $p);
            if ($p !== '') {
                $out[] = $p;
            }
        }
        return $out;
    }

    private function allowlist() {
        return $this->parse_hosts($this->opt('allowlist'));
    }

    /**
     * Hosts to block in 'blocklist' mode.
     *
     * Free tier is intentionally limited so Pro has room: at most 2 hosts and no
     * `*.example.com` wildcard subdomains (free entries match the exact host only).
     * ReqLock Pro lifts both via the filters below and adds wildcard matching.
     */
    private function blocklist() {
        $hosts = $this->parse_hosts($this->opt('blocklist'));

        // Wildcard subdomain patterns (e.g. *.example.com) are a Pro capability.
        if (!apply_filters('reqlock_blocklist_wildcards', false)) {
            $hosts = array_values(array_filter($hosts, function ($h) {
                return strpos($h, '*') === false;
            }));
        }

        // Free cap; Pro raises the limit (0 or negative = unlimited).
        $limit = (int) apply_filters('reqlock_blocklist_limit', 2);
        if ($limit > 0 && count($hosts) > $limit) {
            $hosts = array_slice($hosts, 0, $limit);
        }
        return $hosts;
    }

    private function host_matches($host, $domain) {
        return ($host === $domain) || (substr($host, -strlen('.' . $domain)) === '.' . $domain);
    }

    /** True if $host equals or is a subdomain of any entry in $list (used for the allow-list). */
    private function host_in($host, array $list) {
        foreach ($list as $domain) {
            if ($this->host_matches($host, $domain)) {
                return true;
            }
        }
        return false;
    }

    /**
     * Block-list matcher. Free entries match the EXACT host only; a `*.example.com`
     * entry (Pro) matches the apex domain and all its subdomains.
     */
    private function host_in_blocklist($host, array $list) {
        foreach ($list as $entry) {
            if (strpos($entry, '*.') === 0) {
                if ($this->host_matches($host, substr($entry, 2))) {
                    return true; // wildcard: apex + subdomains (Pro)
                }
            } elseif ($host === $entry) {
                return true; // exact host (free)
            }
        }
        return false;
    }

    /* =========================================================================
     *  Modes & the central block decision (extensible)
     * ========================================================================= */

    /**
     * Registered blocking modes. Add-ons (e.g. ReqLock Pro) may register more
     * modes — such as a latency-driven "auto" mode — via the `reqlock_modes` filter.
     *
     * @return array map of mode-key => human label
     */
    public function modes() {
        return apply_filters('reqlock_modes', array(
            'all'       => __('Block all external requests (allow-list exceptions)', 'reqlock'),
            'blocklist' => __('Block only listed hosts (block-list)', 'reqlock'),
            'privacy'   => __('Privacy preset — block trackers, analytics & external fonts', 'reqlock'),
        ));
    }

    /**
     * Curated hosts blocked by the one-click Privacy preset. Matching includes
     * subdomains (host_matches), so e.g. `google-analytics.com` also covers
     * `www.google-analytics.com` / `ssl.google-analytics.com`. Only tracker,
     * analytics, ad and external-font hosts belong here — functional services
     * must stay reachable. Filterable via `reqlock_privacy_hosts`.
     *
     * @return string[]
     */
    public function privacy_hosts() {
        $hosts = array(
            // Analytics / tag managers / heatmaps / session replay.
            'google-analytics.com', 'analytics.google.com', 'googletagmanager.com',
            'googlesyndication.com', 'googleadservices.com', 'doubleclick.net',
            'googleoptimize.com', 'clarity.ms', 'hotjar.com', 'hotjar.io',
            'mouseflow.com', 'fullstory.com', 'smartlook.com', 'inspectlet.com',
            'luckyorange.com', 'crazyegg.com', 'heapanalytics.com', 'mixpanel.com',
            'amplitude.com', 'segment.com', 'segment.io', 'plausible.io',
            'matomo.cloud', 'statcounter.com', 'histats.com', 'quantserve.com',
            'scorecardresearch.com', 'comscore.com', 'bat.bing.com',
            'mc.yandex.ru', 'metrika.yandex.ru', 'top-fwz1.mail.ru',
            'hs-scripts.com', 'hs-analytics.net', 'hs-banner.com',
            // Social pixels / ad networks.
            'connect.facebook.net', 'facebook.net', 'static.ads-twitter.com',
            'analytics.twitter.com', 'ads-twitter.com', 'business-api.tiktok.com',
            'analytics.tiktok.com', 'ct.pinterest.com', 'sc-static.net',
            'tr.snapchat.com', 'px.ads.linkedin.com', 'snap.licdn.com',
            'ads.linkedin.com', 'alb.reddit.com', 'taboola.com', 'outbrain.com',
            'criteo.com', 'criteo.net', 'adroll.com', 'rubiconproject.com',
            'pubmatic.com', 'adsafeprotected.com', 'moatads.com', 'casalemedia.com',
            'openx.net', 'districtm.io', 'sharethrough.com', 'spotxchange.com',
            'teads.tv', 'smartadserver.com', '33across.com', 'agkn.com',
            'adsrvr.org', 'demdex.net', 'omtrdc.net', 'everesttech.net',
            'bluekai.com', 'bounceexchange.com', 'exelator.com', 'krxd.net',
            'mathtag.com', 'tapad.com', 'zeotap.com',
            // Third-party fonts (Google Fonts, Typekit, etc.).
            'fonts.googleapis.com', 'fonts.gstatic.com', 'fonts.bunny.net',
            'use.typekit.net', 'p.typekit.net', 'fast.fonts.net',
            'cloud.typography.com', 'fonts.cdnfonts.com',
        );
        return array_values(array_unique(array_map('strtolower', (array) apply_filters('reqlock_privacy_hosts', $hosts))));
    }

    private function host_in_privacy($host) {
        foreach ($this->privacy_hosts() as $domain) {
            if ($this->host_matches($host, $domain)) {
                return true;
            }
        }
        return false;
    }

    /** The active, validated mode (falls back to 'all' for unknown values). */
    public function mode() {
        $m = (string) $this->opt('mode');
        $modes = $this->modes();
        return isset($modes[$m]) ? $m : 'all';
    }

    /**
     * Central decision: should ReqLock block this host? Honors the active mode and
     * the allow/block lists, then exposes the verdict to add-ons via a filter.
     *
     * @param string $host    Host name (may include leading www.).
     * @param string $context One of: http, script, style, resource-hint, iframe, image.
     * @return bool
     */
    public function should_block_host($host, $context = '') {
        $host = strtolower(preg_replace('/^www\./i', '', (string) $host));
        if ($host === '') {
            return false;
        }
        $remote = !$this->host_matches($host, $this->base_host()); // not our own site/subdomains
        if ($remote) {
            $this->note_host($host, $context); // log every external host (+ its source) for the panel
        }

        $mode = $this->mode();
        if ($mode === 'blocklist') {
            // Allow everything except hosts the user explicitly listed.
            $block = $remote && $this->host_in_blocklist($host, $this->blocklist());
        } elseif ($mode === 'privacy') {
            // Block only curated trackers/analytics/fonts; allow functional calls (allow-list wins).
            $block = $remote && !$this->host_in($host, $this->allowlist()) && $this->host_in_privacy($host);
        } else {
            // 'all': block every external host except the allow-list.
            $block = $remote && !$this->host_in($host, $this->allowlist());
        }

        /**
         * Filter ReqLock's per-host block decision.
         *
         * @param bool   $block   Whether ReqLock would block this host.
         * @param string $host    Normalized host name.
         * @param string $context Where the decision is being made (http|script|style|resource-hint|iframe|image).
         * @param ReqLock $reqlock The plugin instance.
         */
        return (bool) apply_filters('reqlock_should_block_host', $block, $host, $context, $this);
    }

    /**
     * Should this URL be blocked? Parses the host, ignores relative/data/blob URLs,
     * then defers to should_block_host(). This is the single gate used by every
     * blocking layer (server-side + rendered HTML).
     *
     * @param string $url
     * @param string $context
     * @return bool
     */
    public function should_block_url($url, $context = '') {
        $url = trim((string) $url);
        if ($url === '' || $url[0] === '#') {
            return false;
        }
        if (stripos($url, 'data:') === 0 || stripos($url, 'blob:') === 0 || stripos($url, 'javascript:') === 0) {
            return false;
        }
        if (strpos($url, '//') === 0) {
            $url = 'https:' . $url; // protocol-relative
        }
        if (!preg_match('#^https?://#i', $url)) {
            return false; // relative path -> internal
        }
        $host = wp_parse_url($url, PHP_URL_HOST);
        if (!$host) {
            return false;
        }
        return $this->should_block_host($host, $context);
    }

    /** Public host of this site (no leading www.) — handy for add-ons. */
    public function site_host() {
        return $this->base_host();
    }

    /** Read a setting value — public accessor for add-ons. */
    public function get_option_value($key) {
        return $this->opt($key);
    }

    private function note_host($host, $context = '') {
        $host = strtolower(preg_replace('/^www\./i', '', (string) $host));
        if ($host !== '' && !isset($this->session_hosts[$host])) {
            $this->session_hosts[$host] = $this->detect_source($context);
            /**
             * Fires the first time an external host is seen during a request.
             * Add-ons (e.g. ReqLock Pro latency monitoring / stats) hook this.
             *
             * @param string $host Normalized external host name.
             */
            do_action('reqlock_host_seen', $host);
        }
    }

    /**
     * Best-effort attribution of what triggered a request to an external host.
     * Server-side calls (context 'http') are traced through the call stack to the
     * originating component (core / a plugin / the theme). Browser-side resources are
     * labelled by how they appeared in the rendered page.
     *
     * @return string e.g. 'core', 'plugin:woocommerce', 'theme:twentytwentyfive',
     *                'mu-plugin', 'page:script', 'unknown'.
     */
    private function detect_source($context) {
        if ($context !== 'http') {
            return $context !== '' ? 'page:' . $context : 'page';
        }
        // WP HTTP API plumbing to step over so we reach the real caller.
        $skip = array(
            'class-wp-http.php', 'class-http.php', 'http.php', 'class-requests.php',
            'class-wp-http-curl.php', 'class-wp-http-streams.php',
            'class-wp-http-requests-hooks.php', 'class-wp-http-requests-response.php',
            'class-snoopy.php', 'class-wp-http-proxy.php',
            // hook plumbing — step over so we reach the real caller, not core's dispatcher
            'class-wp-hook.php', 'plugin.php',
        );
        $self = wp_normalize_path(plugin_dir_path(__FILE__));
        // phpcs:ignore WordPress.PHP.DevelopmentFunctions.error_log_debug_backtrace -- intentional: attribute an outbound request to the component that triggered it (core/plugin/theme) for the detected-hosts "Source" column; args are ignored for performance.
        foreach (debug_backtrace(DEBUG_BACKTRACE_IGNORE_ARGS) as $frame) {
            if (empty($frame['file'])) {
                continue;
            }
            $file = wp_normalize_path($frame['file']);
            if (strpos($file, $self) === 0 || strpos($file, '/Requests/') !== false) {
                continue;
            }
            if (in_array(basename($file), $skip, true)) {
                continue;
            }
            $src = $this->classify_file($file);
            if ($src !== '') {
                return $src;
            }
        }
        return 'unknown';
    }

    /** Map an absolute file path to a component label (or '' if unknown). */
    private function classify_file($file) {
        $content = wp_normalize_path(WP_CONTENT_DIR);
        $segments = array('/mu-plugins/' => 'mu-plugin', '/plugins/' => 'plugin', '/themes/' => 'theme');
        foreach ($segments as $seg => $kind) {
            $pos = strpos($file, $content . $seg);
            if ($pos !== false) {
                if ($kind === 'mu-plugin') {
                    return 'mu-plugin';
                }
                $slug = strtok(substr($file, $pos + strlen($content . $seg)), '/');
                return $kind . ':' . $slug;
            }
        }
        $abs = wp_normalize_path(ABSPATH);
        if (strpos($file, $abs . 'wp-admin/') === 0 || strpos($file, $abs . 'wp-includes/') === 0) {
            return 'core';
        }
        return '';
    }

    /** Human-readable label for a stored source code (used in the detected-hosts table). */
    private function format_source($src) {
        if (strpos($src, 'plugin:') === 0) {
            /* translators: %s: plugin folder slug. */
            return sprintf(__('Plugin: %s', 'reqlock'), substr($src, 7));
        }
        if (strpos($src, 'theme:') === 0) {
            /* translators: %s: theme folder slug. */
            return sprintf(__('Theme: %s', 'reqlock'), substr($src, 6));
        }
        if (strpos($src, 'page:') === 0) {
            /* translators: %s: resource type (script, style, iframe, image, …). */
            return sprintf(__('Front-end (%s)', 'reqlock'), substr($src, 5));
        }
        switch ($src) {
            case 'core':      return __('WordPress core', 'reqlock');
            case 'mu-plugin': return __('Must-use plugin', 'reqlock');
            case 'page':      return __('Front-end', 'reqlock');
            default:          return __('Unknown', 'reqlock');
        }
    }

    /* =========================================================================
     *  (1) Server-side blocking
     * ========================================================================= */

    public function block_http($pre, $args, $url) {
        if ($this->should_block_url($url, 'http')) {
            return new WP_Error(
                'reqlock_blocked',
                sprintf('External request blocked by ReqLock: %s', esc_url_raw($url))
            );
        }
        return $pre; // let internal/allowed requests through
    }

    /**
     * Cap the timeout of external WP HTTP API requests that ReqLock allows
     * through. Internal/site requests are untouched; if the caller already set a
     * lower timeout, the lower value is kept. Blocked requests fail in
     * block_http() before any transport happens, so this only affects allowed
     * calls.
     */
    public function cap_http_timeout($args, $url) {
        if (!is_array($args)) {
            return $args;
        }
        $cap = (float) $this->opt('timeout_cap');
        if ($cap <= 0) {
            return $args;
        }
        $host = wp_parse_url((string) $url, PHP_URL_HOST);
        $host = strtolower(preg_replace('/^www\./i', '', (string) $host));
        if ($host === '' || $this->host_matches($host, $this->base_host())) {
            return $args; // relative or own-site request
        }
        $existing = isset($args['timeout']) ? (float) $args['timeout'] : 0;
        if ($existing <= 0 || $cap < $existing) {
            $args['timeout'] = $cap;
        }
        return $args;
    }

    /* =========================================================================
     *  (2) Dequeue WP-enqueued external assets
     * ========================================================================= */

    public function dequeue_external() {
        if ($this->opt('block_scripts')) {
            $this->dequeue_from($GLOBALS['wp_scripts'] ?? null, 'wp_dequeue_script', 'wp_deregister_script', 'script');
        }
        if ($this->opt('block_styles')) {
            $this->dequeue_from($GLOBALS['wp_styles'] ?? null, 'wp_dequeue_style', 'wp_deregister_style', 'style');
        }
    }

    private function dequeue_from($dep, $dequeue_fn, $deregister_fn, $context) {
        if (!($dep instanceof WP_Dependencies)) {
            return;
        }
        foreach ((array) $dep->registered as $handle => $obj) {
            if (!empty($obj->src) && $this->should_block_url($obj->src, $context)) {
                call_user_func($dequeue_fn, $handle);
                call_user_func($deregister_fn, $handle);
            }
        }
    }

    /* =========================================================================
     *  (3) Output sanitization
     * ========================================================================= */

    public function start_buffer() {
        if (wp_doing_ajax() || (defined('REST_REQUEST') && REST_REQUEST) || is_feed()) {
            return;
        }
        if (function_exists('wp_is_json_request') && wp_is_json_request()) {
            return;
        }
        // Capture output if we're actively blocking, OR if an add-on registered an
        // HTML transform (so Pro localize/lazy-load works even with the master switch off).
        $blocking = $this->is_enabled() && $this->should_filter_output();
        if (!$blocking && !has_filter('reqlock_filter_html') && !has_filter('reqlock_prefilter_html')) {
            return;
        }
        ob_start(array($this, 'filter_html'));
    }

    public function filter_html($html) {
        if (strlen($html) < 200) {
            return $html;
        }
        // only touch full HTML documents
        if (stripos($html, '<html') === false && stripos($html, '<!doctype') === false) {
            return $html;
        }

        /**
         * Pre-block pass: add-ons rewrite the HTML BEFORE blocking runs — e.g. ReqLock
         * Pro localizing external URLs to local cached copies so that, in blocking mode,
         * resources are served from local instead of being stripped (outage resilience).
         *
         * @param string  $html    The buffered page HTML.
         * @param ReqLock $reqlock The plugin instance.
         */
        $html = apply_filters('reqlock_prefilter_html', $html, $this);

        // Blocking transforms run only when the master switch is ON.
        if ($this->is_enabled() && $this->should_filter_output()) {
            $html = $this->filter_html_blocking($html);
        }

        /**
         * Let add-ons transform the fully rendered HTML. Runs even when the master
         * switch is OFF (perf features like ReqLock Pro localize / lazy-load).
         *
         * @param string  $html    The buffered page HTML.
         * @param ReqLock $reqlock The plugin instance.
         */
        return apply_filters('reqlock_filter_html', $html, $this);
    }

    /** The blocking HTML transforms (scripts/styles/hints/iframes/images/inline analytics). */
    private function filter_html_blocking($html) {
        if ($this->opt('block_scripts')) {
            // external <script src="...">...</script>
            $html = preg_replace_callback(
                '#<script\b[^>]*?\bsrc\s*=\s*([\'"])(.*?)\1[^>]*>\s*</script>#is',
                function ($m) {
                    return $this->should_block_url($m[2], 'script') ? $this->note('script', $m[2]) : $m[0];
                },
                $html
            );
        }

        if ($this->opt('block_inline_analytics')) {
            // inline <script> (no src) carrying known analytics/pixel signatures
            // Known analytics/ad-tracker signatures (function calls + their CDN domains) for inline snippets.
            $sig = '#googletagmanager|google-analytics|gtag\s*\(|dataLayer|clarity\.ms|clarity\s*\(|\(\s*c\s*,\s*l\s*,\s*a\s*,\s*r\s*,\s*i\s*,\s*t\s*,\s*y\s*\)|ahrefs|doubleclick\.net|fbq\s*\(|connect\.facebook\.net|_paq|hotjar|yandex\.(metrika|ru)|mc\.yandex|ym\s*\(|twq\s*\(|static\.ads-twitter\.com|TiktokAnalyticsObject|analytics\.tiktok\.com|pintrk|s\.pinimg\.com|_linkedin_partner_id|snap\.licdn\.com|lintrk|snaptr|sc-static\.net|plausible\.io|cdn\.segment\.com#i';
            $html = preg_replace_callback(
                '#<script\b(?![^>]*\bsrc\s*=)[^>]*>(.*?)</script>#is',
                function ($m) use ($sig) {
                    return preg_match($sig, $m[1]) ? $this->note('inline-analytics', 'inline') : $m[0];
                },
                $html
            );
        }

        if ($this->opt('block_styles') || $this->opt('block_preconnect')) {
            $html = preg_replace_callback(
                '#<link\b[^>]*?\bhref\s*=\s*([\'"])(.*?)\1[^>]*>#is',
                function ($m) {
                    $rel = '';
                    if (preg_match('#\brel\s*=\s*([\'"])(.*?)\1#i', $m[0], $r)) {
                        $rel = strtolower($r[2]);
                    }
                    $is_style = (strpos($rel, 'stylesheet') !== false);
                    $is_hint  = (bool) preg_match('#preconnect|dns-prefetch|prefetch|preload|prerender#', $rel);
                    if ($is_style && $this->opt('block_styles') && $this->should_block_url($m[2], 'style')) {
                        return $this->note('style', $m[2]);
                    }
                    if ($is_hint && $this->opt('block_preconnect') && $this->should_block_url($m[2], 'resource-hint')) {
                        return $this->note('resource-hint', $m[2]);
                    }
                    return $m[0]; // keep external canonical/alternate/icon links
                },
                $html
            );
        }

        if ($this->opt('block_iframes')) {
            $html = preg_replace_callback(
                '#<iframe\b[^>]*?\bsrc\s*=\s*([\'"])(.*?)\1[^>]*>(.*?)</iframe>#is',
                function ($m) {
                    if (!$this->should_block_url($m[2], 'iframe')) {
                        return $m[0];
                    }
                    $host = esc_html(wp_parse_url($m[2], PHP_URL_HOST));
                    return '<div class="rql-blocked-iframe" style="display:flex;align-items:center;justify-content:center;'
                        . 'min-height:120px;background:#f3f4f6;border:1px dashed #cbd5e1;color:#64748b;'
                        . 'font-family:tahoma,sans-serif;font-size:13px;text-align:center;padding:16px;border-radius:8px;">'
                        . 'محتوای خارجی مسدود شد &middot; External content blocked<br><small>' . $host . '</small></div>'
                        . $this->note('iframe', $m[2]);
                },
                $html
            );
        }

        if ($this->opt('block_images')) {
            $blank = 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7';
            $html = preg_replace_callback(
                '#<img\b[^>]*?\bsrc\s*=\s*([\'"])(.*?)\1#is',
                function ($m) use ($blank) {
                    if (!$this->should_block_url($m[2], 'image')) {
                        return $m[0];
                    }
                    return str_replace($m[2], $blank, $m[0]);
                },
                $html
            );
        }

        return $html;
    }

    /** Replace a blocked element with a traceable comment. */
    private function note($type, $url) {
        $host = is_string($url) ? wp_parse_url($url, PHP_URL_HOST) : '';
        $host = $host ? preg_replace('/[^a-z0-9.\-]/i', '', $host) : $type;
        return '<!-- ReqLock blocked ' . $type . ': ' . $host . ' -->';
    }

    /* =========================================================================
     *  Detected-hosts log (written only when a new host appears)
     * ========================================================================= */

    public function persist_seen_hosts() {
        if (!$this->opt('logging') || empty($this->session_hosts)) {
            return;
        }
        $seen = get_option(self::SEEN, array());
        if (!is_array($seen)) {
            $seen = array();
        }
        $changed = false;
        foreach ($this->session_hosts as $host => $source) {
            if (!isset($seen[$host])) {
                $seen[$host] = array('first' => time(), 'src' => $source);
                $changed = true;
            }
        }
        if ($changed) {
            if (count($seen) > 300) {
                $seen = array_slice($seen, -300, 300, true);
            }
            update_option(self::SEEN, $seen, false);
        }
    }

    /**
     * Flush full-page caches so settings changes take effect right away.
     * Cached HTML is served before this plugin runs, so without flushing,
     * the output filter would never see those page views.
     */
    private function flush_page_caches() {
        // webramz-cache-manager: per-post *.cache files in wp-content/cache/
        $dir = WP_CONTENT_DIR . '/cache/';
        if (is_dir($dir)) {
            $files = glob($dir . '*.cache');
            if (is_array($files)) {
                foreach ($files as $f) {
                    wp_delete_file($f);
                }
            }
        }
        // WP Fastest Cache
        if (function_exists('wpfc_clear_all_cache')) {
            wpfc_clear_all_cache(true);
        }
        // Object cache + an extensibility hook for any other cache layer
        if (function_exists('wp_cache_flush')) {
            wp_cache_flush();
        }
        do_action('reqlock_flushed_caches');
    }

    /* =========================================================================
     *  Conflict control — make ReqLock the single authority over external blocking
     *  by detecting (and disarming) hardcoded blocks that bypass the master switch.
     * ========================================================================= */

    /** Locate the active wp-config.php (ABSPATH, or one level up, as WordPress does). */
    private function wp_config_file() {
        $a = ABSPATH . 'wp-config.php';
        if (file_exists($a)) {
            return $a;
        }
        $up = dirname(ABSPATH) . '/wp-config.php';
        if (file_exists($up) && !file_exists(dirname(ABSPATH) . '/wp-settings.php')) {
            return $up;
        }
        return '';
    }

    /**
     * WP_Filesystem instance, but ONLY the 'direct' method — never FTP/SSH (which need
     * credentials and would fatally error here). Returns null on non-direct hosts so the
     * conflict feature degrades gracefully instead of crashing.
     */
    private function fs() {
        global $wp_filesystem;
        if (!function_exists('WP_Filesystem')) {
            require_once ABSPATH . 'wp-admin/includes/file.php';
        }
        if (get_filesystem_method(array(), ABSPATH) !== 'direct') {
            return null;
        }
        if (!($wp_filesystem instanceof WP_Filesystem_Direct)) {
            WP_Filesystem();
        }
        return ($wp_filesystem instanceof WP_Filesystem_Direct) ? $wp_filesystem : null;
    }

    /**
     * Scan for hardcoded external-blocking directives that compete with ReqLock's
     * switch: WP_HTTP_BLOCK_EXTERNAL in wp-config (disarmable), and pre_http_request
     * blockers / the same constant in mu-plugins or the active theme (report-only).
     */
    public function scan_conflicts() {
        $found = array();
        $fs = $this->fs();
        if (!$fs) {
            return $found;
        }
        $cfg = $this->wp_config_file();
        if ($cfg && $fs->is_readable($cfg)) {
            $src = (string) $fs->get_contents($cfg);
            if (preg_match('/^[ \t]*define\s*\(\s*([\'"])WP_HTTP_BLOCK_EXTERNAL\1\s*,\s*true\s*\)/im', $src)) {
                $found[] = array(
                    'type'     => 'wp_http_block_external',
                    'label'    => 'WP_HTTP_BLOCK_EXTERNAL = true',
                    'file'     => 'wp-config.php',
                    'writable' => $fs->is_writable($cfg),
                );
            } elseif (preg_match('/^[ \t]*\/\/ ReqLock-disarmed: define\s*\(\s*([\'"])WP_HTTP_BLOCK_EXTERNAL\1/im', $src)) {
                $found[] = array(
                    'type'     => 'wp_http_block_disarmed',
                    'label'    => 'WP_HTTP_BLOCK_EXTERNAL (disarmed by ReqLock)',
                    'file'     => 'wp-config.php',
                    'writable' => $fs->is_writable($cfg),
                );
            }
        }
        $mu = defined('WPMU_PLUGIN_DIR') ? WPMU_PLUGIN_DIR : WP_CONTENT_DIR . '/mu-plugins';
        foreach (array_merge((array) glob($mu . '/*.php'), array(get_template_directory() . '/functions.php')) as $f) {
            if (!$f || !$fs->is_readable($f)) {
                continue;
            }
            if (preg_match('/WP_HTTP_BLOCK_EXTERNAL|pre_http_request/i', (string) $fs->get_contents($f))) {
                $found[] = array(
                    'type'     => 'file_block',
                    'label'    => 'pre_http_request / WP_HTTP_BLOCK_EXTERNAL',
                    'file'     => ltrim(str_replace(ABSPATH, '', $f), '/'),
                    'writable' => false, // report only — too risky to auto-edit arbitrary code
                );
            }
        }
        return $found;
    }

    /**
     * Disarm the hardcoded WP_HTTP_BLOCK_EXTERNAL in wp-config.php by COMMENTING it
     * out (reversible) so ReqLock's master switch becomes the sole control. Safe:
     * only inserts a comment prefix, verifies the change is exactly that, and writes
     * atomically (temp file + rename) so wp-config.php is never left half-written.
     */
    private function disarm_wpconfig() {
        $fs  = $this->fs();
        $cfg = $this->wp_config_file();
        if (!$cfg) {
            return add_settings_error('reqlock', 'reqlock_disarm', __('Could not locate wp-config.php.', 'reqlock'), 'error');
        }
        if (!$fs || !$fs->is_writable($cfg)) {
            return add_settings_error('reqlock', 'reqlock_disarm', __('wp-config.php is not writable — comment out the WP_HTTP_BLOCK_EXTERNAL line manually.', 'reqlock'), 'error');
        }
        $src = (string) $fs->get_contents($cfg);
        if ($src === '') {
            return add_settings_error('reqlock', 'reqlock_disarm', __('Could not read wp-config.php.', 'reqlock'), 'error');
        }
        $prefix = '// ReqLock-disarmed: ';
        $count  = 0;
        $new = preg_replace(
            '/^([ \t]*)(define\s*\(\s*([\'"])WP_HTTP_BLOCK_EXTERNAL\3\s*,\s*true\s*\)\s*;?)/im',
            '$1' . $prefix . '$2',
            $src, -1, $count
        );
        if (!$count || !is_string($new) || $new === $src) {
            return add_settings_error('reqlock', 'reqlock_disarm', __('No active WP_HTTP_BLOCK_EXTERNAL found to disarm.', 'reqlock'), 'updated');
        }
        // Integrity guard: the ONLY change allowed is the inserted comment prefix(es).
        if (strlen($new) !== strlen($src) + (strlen($prefix) * $count) || stripos($new, 'wp-settings.php') === false) {
            return add_settings_error('reqlock', 'reqlock_disarm', __('Safety check failed — wp-config.php was left unchanged.', 'reqlock'), 'error');
        }
        $tmp = $cfg . '.reqlock-tmp';
        if (!$fs->put_contents($tmp, $new, FS_CHMOD_FILE) || !$fs->move($tmp, $cfg, true)) {
            $fs->delete($tmp);
            return add_settings_error('reqlock', 'reqlock_disarm', __('Failed to write wp-config.php.', 'reqlock'), 'error');
        }
        add_settings_error('reqlock', 'reqlock_disarm', __('WP_HTTP_BLOCK_EXTERNAL has been commented out in wp-config.php. ReqLock now controls external blocking — turn the master switch ON to block.', 'reqlock'), 'updated');
    }

    /**
     * Re-arm (reverse of disarm): remove the "// ReqLock-disarmed: " prefix from the
     * WP_HTTP_BLOCK_EXTERNAL line, restoring WordPress's native always-on block. Same
     * safety as disarm (exact-change integrity guard + atomic write).
     */
    private function rearm_wpconfig() {
        $fs  = $this->fs();
        $cfg = $this->wp_config_file();
        if (!$cfg) {
            return add_settings_error('reqlock', 'reqlock_disarm', __('Could not locate wp-config.php.', 'reqlock'), 'error');
        }
        if (!$fs || !$fs->is_writable($cfg)) {
            return add_settings_error('reqlock', 'reqlock_disarm', __('wp-config.php is not writable — edit it manually.', 'reqlock'), 'error');
        }
        $src = (string) $fs->get_contents($cfg);
        if ($src === '') {
            return add_settings_error('reqlock', 'reqlock_disarm', __('Could not read wp-config.php.', 'reqlock'), 'error');
        }
        $prefix = '// ReqLock-disarmed: ';
        $count  = 0;
        $new = preg_replace(
            '/^([ \t]*)' . preg_quote($prefix, '/') . '(?=define\s*\(\s*[\'"]WP_HTTP_BLOCK_EXTERNAL)/im',
            '$1',
            $src, -1, $count
        );
        if (!$count || !is_string($new) || $new === $src) {
            return add_settings_error('reqlock', 'reqlock_disarm', __('No ReqLock-disarmed WP_HTTP_BLOCK_EXTERNAL found to restore.', 'reqlock'), 'updated');
        }
        // Integrity guard: the ONLY change allowed is removing the prefix(es).
        if (strlen($new) !== strlen($src) - (strlen($prefix) * $count) || stripos($new, 'wp-settings.php') === false) {
            return add_settings_error('reqlock', 'reqlock_disarm', __('Safety check failed — wp-config.php was left unchanged.', 'reqlock'), 'error');
        }
        $tmp = $cfg . '.reqlock-tmp';
        if (!$fs->put_contents($tmp, $new, FS_CHMOD_FILE) || !$fs->move($tmp, $cfg, true)) {
            $fs->delete($tmp);
            return add_settings_error('reqlock', 'reqlock_disarm', __('Failed to write wp-config.php.', 'reqlock'), 'error');
        }
        add_settings_error('reqlock', 'reqlock_disarm', __('WP_HTTP_BLOCK_EXTERNAL restored in wp-config.php — WordPress now blocks all external requests again, independent of ReqLock.', 'reqlock'), 'updated');
    }

    /* =========================================================================
     *  Admin: menu, save, settings page, assets, admin bar
     * ========================================================================= */

    public function admin_menu() {
        add_menu_page(
            'ReqLock',
            'ReqLock',
            'manage_options',
            'reqlock',
            array($this, 'render_settings'),
            'dashicons-lock',
            80
        );
    }

    public function action_links($links) {
        $url = admin_url('admin.php?page=reqlock');
        array_unshift($links, '<a href="' . esc_url($url) . '">' . esc_html__('Settings', 'reqlock') . '</a>');
        return $links;
    }

    /**
     * Always-on admin-bar indicator: a closed green padlock when ReqLock is ON,
     * an open amber padlock when OFF. Inline SVG (self-sized + self-colored) so it
     * needs no extra CSS and contrasts well against the dark admin bar.
     */
    public function admin_bar($bar) {
        if (!current_user_can('manage_options')) {
            return;
        }
        if ($this->is_enabled()) {
            $state = 'blocking';
            $tip   = __('ReqLock firewall is ON — external requests are being blocked', 'reqlock');
        } elseif (apply_filters('reqlock_addon_active', false)) {
            // Firewall off, but an add-on optimizer (e.g. Pro localize / lazy-load) is running.
            $state = 'optimizing';
            $tip   = __('ReqLock firewall is OFF — optimizers are active (localize / lazy-load)', 'reqlock');
        } else {
            $state = 'idle';
            $tip   = __('ReqLock is idle — firewall off, no optimizers active', 'reqlock');
        }
        $title = '<span class="rql-ab" style="display:inline-flex;align-items:center;gap:7px;line-height:1;">'
            . $this->lock_icon($state) . '<span>ReqLock</span></span>';
        $bar->add_node(array(
            'id'    => 'reqlock',
            'title' => $title,
            'href'  => admin_url('admin.php?page=reqlock'),
            'meta'  => array('title' => $tip),
        ));
    }

    /**
     * Inline padlock SVG for the admin bar, reflecting overall activity:
     *  - blocking   → green closed padlock (firewall on)
     *  - optimizing → blue open padlock (firewall off, optimizers running)
     *  - idle       → grey open padlock (nothing active)
     */
    private function lock_icon($state) {
        $closed = 'M17 8h-1V6a4 4 0 1 0-8 0v2H7a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-9a2 2 0 0 0-2-2zm-7-2a2 2 0 1 1 4 0v2h-4V6z';
        $open   = 'M17 8H10V6a2 2 0 1 1 4 0 1 1 0 0 0 2 0 4 4 0 1 0-8 0v2H7a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-9a2 2 0 0 0-2-2z';
        if ($state === 'blocking') {
            $color = '#46d369';
            $path  = $closed;
        } elseif ($state === 'optimizing') {
            $color = '#3b9ef0';
            $path  = $open;
        } else {
            $color = '#a7aaad';
            $path  = $open;
        }
        return '<svg width="22" height="22" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" aria-hidden="true" focusable="false" style="display:block;">'
            . '<path fill="' . $color . '" d="' . $path . '"/></svg>';
    }

    public function maybe_save() {
        if (empty($_POST['reqlock_save'])) {
            return;
        }
        if (!current_user_can('manage_options')) {
            return;
        }
        check_admin_referer('reqlock_save_settings');

        // One-click Privacy preset: enable the firewall, switch to privacy mode and
        // turn on every blocking layer; the curated host list only blocks trackers/
        // analytics/fonts, so functional external calls remain allowed.
        $privacy_clicked = !empty($_POST['reqlock_apply_privacy']);
        if ($privacy_clicked) {
            if (!isset($_POST['reqlock']) || !is_array($_POST['reqlock'])) {
                $_POST['reqlock'] = array();
            }
            $_POST['reqlock']['master_enabled'] = 1;
            $_POST['reqlock']['mode'] = 'privacy';
            foreach (array(
                'block_http_api', 'block_scripts', 'block_styles', 'block_preconnect',
                'block_iframes', 'block_inline_analytics', 'block_images',
            ) as $preset_key) {
                $_POST['reqlock'][$preset_key] = 1;
            }
        }

        /**
         * Fires on a verified ReqLock settings save, before core options are written.
         * Add-ons can persist their own fields here (the nonce is already checked).
         *
         * @param ReqLock $reqlock The plugin instance.
         */
        do_action('reqlock_handle_save', $this);

        if (!empty($_POST['reqlock_clear_log'])) {
            delete_option(self::SEEN);
            add_settings_error('reqlock', 'reqlock_log', __('Detected-hosts list cleared.', 'reqlock'), 'updated');
            return;
        }

        if (!empty($_POST['reqlock_disarm'])) {
            $this->disarm_wpconfig();
            return;
        }

        if (!empty($_POST['reqlock_rearm'])) {
            $this->rearm_wpconfig();
            return;
        }

        $bools = array(
            'master_enabled', 'block_http_api', 'block_scripts', 'block_styles',
            'block_preconnect', 'block_iframes', 'block_inline_analytics',
            'block_images', 'apply_in_admin', 'logging',
        );
        $new = array();
        foreach ($bools as $k) {
            $new[$k] = !empty($_POST['reqlock'][$k]) ? 1 : 0;
        }
        $new['allowlist'] = isset($_POST['reqlock']['allowlist'])
            ? sanitize_textarea_field(wp_unslash($_POST['reqlock']['allowlist']))
            : '';
        $raw_blocklist = isset($_POST['reqlock']['blocklist'])
            ? sanitize_textarea_field(wp_unslash($_POST['reqlock']['blocklist']))
            : '';
        // Enforce the block-list policy (free: 2 exact hosts, no wildcards). Excess
        // entries are dropped from what we store — add-ons (Pro) lift this via filters.
        $policy = $this->enforce_blocklist_policy($raw_blocklist);
        $new['blocklist'] = $policy['kept'];

        // Timeout cap for allowed external HTTP requests (seconds; 0 = disabled).
        $cap_raw = isset($_POST['reqlock']['timeout_cap'])
            ? sanitize_text_field(wp_unslash($_POST['reqlock']['timeout_cap']))
            : '';
        $cap = $cap_raw === '' ? 0.0 : (float) $cap_raw;
        if (!is_finite($cap) || $cap < 0) {
            $cap = 0;
        } elseif ($cap > 60) {
            $cap = 60;
        }
        $new['timeout_cap'] = round($cap, 2);

        // Mode — validate against the registered modes (defaults to 'all').
        $modes = $this->modes();
        $posted_mode = isset($_POST['reqlock']['mode']) ? sanitize_key(wp_unslash($_POST['reqlock']['mode'])) : 'all';
        $new['mode'] = isset($modes[$posted_mode]) ? $posted_mode : 'all';

        update_option(self::OPT, array_merge(self::defaults(), $new));
        $this->opts = $this->get_opts();

        // Flush full-page caches so the change takes effect immediately — otherwise
        // cached HTML (served before this plugin runs) would bypass the output filter.
        $this->flush_page_caches();

        if ($privacy_clicked) {
            $msg = '🛡️ ' . __('Privacy preset enabled — trackers, analytics and external fonts are blocked; functional external calls stay allowed.', 'reqlock');
        } else {
            $msg = '✅ ' . ($new['master_enabled']
                ? __('Saved — ReqLock is ON (external requests blocked).', 'reqlock')
                : __('Saved — ReqLock is OFF.', 'reqlock'));
        }
        add_settings_error('reqlock', 'reqlock_saved', $msg, 'updated');

        // Danger notice (shown directly under the saved message) when block-list
        // entries were dropped to fit the free limit.
        if (!empty($policy['removed'])) {
            $limit = (int) apply_filters('reqlock_blocklist_limit', 2);
            $notice = sprintf(
                /* translators: 1: number of removed entries, 2: allowed host count. */
                _n(
                    '⚠ Block-list: %1$d entry was removed. The free version allows up to %2$d exact host(s) and no wildcard (*.example.com) subdomains. Upgrade to ReqLock Pro for unlimited hosts and wildcard subdomains.',
                    '⚠ Block-list: %1$d entries were removed. The free version allows up to %2$d exact host(s) and no wildcard (*.example.com) subdomains. Upgrade to ReqLock Pro for unlimited hosts and wildcard subdomains.',
                    (int) $policy['removed'],
                    'reqlock'
                ),
                (int) $policy['removed'],
                $limit
            );
            add_settings_error('reqlock', 'reqlock_blocklist_trim', $notice, 'error');
        }
    }

    /**
     * Apply the block-list policy to raw textarea input. The free plugin keeps at most
     * `reqlock_blocklist_limit` (2) exact hosts and drops wildcard (`*.example.com`)
     * entries unless `reqlock_blocklist_wildcards` is enabled — add-ons (ReqLock Pro)
     * relax both filters, in which case nothing is removed.
     *
     * @return array{kept:string, removed:int, had_wildcards:bool}
     */
    private function enforce_blocklist_policy($raw) {
        $entries = preg_split('/[\s,]+/', (string) $raw, -1, PREG_SPLIT_NO_EMPTY);
        $allow_wildcards = (bool) apply_filters('reqlock_blocklist_wildcards', false);
        $limit = (int) apply_filters('reqlock_blocklist_limit', 2);

        $kept = array();
        $removed = 0;
        $had_wildcards = false;
        foreach ($entries as $entry) {
            $entry = trim($entry);
            if ($entry === '') {
                continue;
            }
            if (!$allow_wildcards && strpos($entry, '*') !== false) {
                $had_wildcards = true;
                $removed++;
                continue;
            }
            if ($limit > 0 && count($kept) >= $limit) {
                $removed++;
                continue;
            }
            $kept[] = $entry;
        }
        return array(
            'kept'          => implode("\n", $kept),
            'removed'       => $removed,
            'had_wildcards' => $had_wildcards,
        );
    }

    public function admin_assets($hook) {
        if ($hook !== 'toplevel_page_reqlock') {
            return;
        }
        wp_enqueue_style(
            'rql-admin',
            plugins_url('assets/admin.css', __FILE__),
            array(),
            self::VER
        );
    }

    private function help_link($anchor, $label = '') {
        $url = 'https://reqlock.com/docs/configuration/#' . ltrim((string) $anchor, '#');
        $doc_label = $label !== '' ? $label : $anchor;
        $title = sprintf(__('Documentation: %s', 'reqlock'), $doc_label);
        return '<a class="rql-help-btn" href="' . esc_url($url) . '" target="_blank" rel="noopener" title="' . esc_attr($title) . '" aria-label="' . esc_attr($title) . '">?</a>';
    }

    private function toggle($key, $label, $desc, $anchor = '') {
        $on = !empty($this->opts[$key]);
        ?>
        <label class="rql-row">
            <span class="rql-switch">
                <input type="checkbox" name="reqlock[<?php echo esc_attr($key); ?>]" value="1" <?php checked($on); ?>>
                <span class="rql-slider"></span>
            </span>
            <span class="rql-text">
                <strong><?php echo esc_html($label); ?><?php if ($anchor !== '') { echo ' ' . $this->help_link($anchor, $label); } ?></strong>
                <em><?php echo esc_html($desc); ?></em>
            </span>
        </label>
        <?php
    }

    public function render_settings() {
        if (!current_user_can('manage_options')) {
            return;
        }
        settings_errors('reqlock');
        $seen = get_option(self::SEEN, array());
        if (!is_array($seen)) {
            $seen = array();
        }
        krsort($seen);
        $on = $this->is_enabled();
        $fa = $this->is_fa();
        ?>
        <div class="wrap rql-wrap">
            <h1>🔒 ReqLock <span class="rql-badge <?php echo $on ? 'on' : 'off'; ?>"><?php echo esc_html($on ? __('ACTIVE', 'reqlock') : __('OFF', 'reqlock')); ?></span></h1>
            <p class="rql-intro"><?php echo esc_html__('An outbound (egress) firewall. Turn the master switch ON to block all external server-side and browser-side calls. Three uses in one switch — resilience when the internet is cut/restricted, performance (slow or dead third-party calls fail instantly instead of stalling page loads), and privacy (strip trackers and phone-home requests).', 'reqlock'); ?></p>

            <form method="post" action="">
                <?php wp_nonce_field('reqlock_save_settings'); ?>
                <input type="hidden" name="reqlock_save" value="1">

                <div class="rql-card rql-master">
                    <?php $this->toggle('master_enabled',
                        __('Master switch — Block external requests', 'reqlock'),
                        __('When ON, blocking is applied per the options below.', 'reqlock'),
                        'master-switch-block-external-requests'); ?>
                </div>

                <div class="rql-card rql-mode">
                    <h2><?php echo esc_html__('Mode', 'reqlock'); ?> <?php echo $this->help_link('mode', __('Mode', 'reqlock')); ?></h2>
                    <?php $cur_mode = $this->mode(); ?>
                    <?php foreach ($this->modes() as $mkey => $mlabel) : ?>
                        <label class="rql-row">
                            <input type="radio" name="reqlock[mode]" value="<?php echo esc_attr($mkey); ?>" <?php checked($cur_mode, $mkey); ?>>
                            <span class="rql-text"><strong><?php echo esc_html($mlabel); ?></strong></span>
                        </label>
                    <?php endforeach; ?>
                    <p class="rql-help"><?php echo esc_html__('“Block all external” blocks every outside host except your allow-list. “Block-list” keeps the site online and blocks only the hosts you list below. “Privacy preset” blocks curated trackers, analytics and external fonts while leaving functional external calls intact. Your own domain and subdomains are never blocked.', 'reqlock'); ?></p>
                    <p class="rql-help">
                        <?php
                        echo esc_html(sprintf(
                            /* translators: %d: number of curated tracker/analytics/font hosts in the privacy preset. */
                            __('One click enables the privacy preset: blocks %d curated tracker, analytics, ad and third-party font hosts; your allow-list is honoured and other external calls stay allowed.', 'reqlock'),
                            count($this->privacy_hosts())
                        ));
                        ?> <?php echo $this->help_link('one-click-privacy-preset', __('One-click Privacy preset', 'reqlock')); ?>
                    </p>
                    <p style="margin:8px 0 0;">
                        <button type="submit" name="reqlock_apply_privacy" value="1" class="button button-secondary">🛡️ <?php echo esc_html__('Enable privacy preset', 'reqlock'); ?></button>
                    </p>
                </div>

                <div class="rql-grid">
                    <div class="rql-card">
                        <h2><?php echo esc_html(__('Server-side', 'reqlock')); ?> <?php echo $this->help_link('server-side', __('Server-side', 'reqlock')); ?></h2>
                        <?php $this->toggle('block_http_api',
                            __('Block outbound WP HTTP API', 'reqlock'),
                            __('Updates, wordpress.org, OpenAI/Gemini, any wp_remote_*. Fails instantly instead of timing out.', 'reqlock'),
                            'block-outbound-wp-http-api'); ?>
                        <p style="margin:10px 0 0;">
                            <label for="rql-timeout-cap"><strong><?php echo esc_html__('External request timeout cap (seconds)', 'reqlock'); ?></strong> <?php echo $this->help_link('external-request-timeout-cap-seconds', __('External request timeout cap (seconds)', 'reqlock')); ?></label><br>
                            <input type="number" id="rql-timeout-cap" name="reqlock[timeout_cap]" min="0" max="60" step="0.5" value="<?php echo esc_attr((string) (float) $this->opt('timeout_cap')); ?>" class="small-text">
                            <span class="rql-help"><?php echo esc_html__('0 = disabled', 'reqlock'); ?></span>
                        </p>
                        <p class="rql-help"><?php echo esc_html__('Caps the timeout of allowed external wp_remote_* calls while ReqLock is ON (default 5s) so slow hosts fail fast instead of stalling pages. Set 0 to disable.', 'reqlock'); ?></p>
                    </div>

                    <div class="rql-card">
                        <h2><?php echo esc_html(__('Browser-side', 'reqlock')); ?> <?php echo $this->help_link('browser-side-options', __('Browser-side', 'reqlock')); ?></h2>
                        <?php $this->toggle('block_scripts', __('External <script src>', 'reqlock'), __('Removes external JavaScript files.', 'reqlock'), 'block-scripts'); ?>
                        <?php $this->toggle('block_styles', __('External stylesheets', 'reqlock'), __('Removes external stylesheets (e.g. Google Fonts).', 'reqlock'), 'block-styles'); ?>
                        <?php $this->toggle('block_preconnect', __('External resource hints', 'reqlock'), __('Removes preconnect / dns-prefetch / preload / prefetch to external hosts.', 'reqlock'), 'block-preconnect'); ?>
                        <?php $this->toggle('block_iframes', __('External iframes', 'reqlock'), __('Replaces external iframes with a local placeholder.', 'reqlock'), 'block-iframes'); ?>
                        <?php $this->toggle('block_inline_analytics', __('Inline analytics', 'reqlock'), __('Removes inline GA/GTM/Clarity/Ahrefs/Pixel snippets.', 'reqlock'), 'block-inline-analytics'); ?>
                        <?php $this->toggle('block_images', __('External images', 'reqlock'), __('Replaces external images with a transparent placeholder. (off by default)', 'reqlock'), 'block-images'); ?>
                    </div>

                    <div class="rql-card">
                        <h2><?php echo esc_html(__('Scope & logging', 'reqlock')); ?> <?php echo $this->help_link('scope-logging', __('Scope & logging', 'reqlock')); ?></h2>
                        <?php $this->toggle('apply_in_admin', __('Also sanitize wp-admin', 'reqlock'), __('Off by default — to avoid disrupting wp-admin.', 'reqlock'), 'apply-in-admin'); ?>
                        <?php $this->toggle('logging', __('Log detected hosts', 'reqlock'), __('Keeps a list of detected external hosts.', 'reqlock'), 'logging'); ?>
                    </div>
                </div>

                <div class="rql-card">
                    <h2><?php echo esc_html(__('Allow-list', 'reqlock')); ?> <?php echo $this->help_link('allow-list', __('Allow-list', 'reqlock')); ?></h2>
                    <p class="rql-help"><?php echo esc_html__('Hosts to always allow (one per line or comma-separated). Your own domain and its subdomains are always allowed.', 'reqlock'); ?></p>
                    <textarea name="reqlock[allowlist]" rows="4" class="large-text code" dir="ltr" placeholder="example.com&#10;cdn.partner.ae&#10;cdn.partner.de"><?php echo esc_textarea($this->opt('allowlist')); ?></textarea>
                </div>

                <div class="rql-card">
                    <h2><?php echo esc_html(__('Block-list', 'reqlock')); ?> <?php echo $this->help_link('block-list', __('Block-list', 'reqlock')); ?></h2>
                    <p class="rql-help"><?php echo esc_html__('Hosts to block when Mode is “Block-list” (one per line or comma-separated). Ignored in “Block all external” mode. Your own domain and its subdomains are never blocked. The free version blocks up to 2 exact hosts.', 'reqlock'); ?></p>
                    <textarea name="reqlock[blocklist]" rows="4" class="large-text code" dir="ltr" placeholder="slow-cdn.example.ae&#10;tracker.example.de"><?php echo esc_textarea($this->opt('blocklist')); ?></textarea>
                    <p class="rql-help"><?php echo wp_kses_post(__('<strong>ReqLock Pro</strong>: unlimited hosts, <code>*.example.com</code> wildcard subdomains, auto-block slow hosts, and localize external fonts/JS/CSS.', 'reqlock')); ?> <a href="https://reqlock.com/#pricing" target="_blank" rel="noopener"><?php echo esc_html__('Learn more', 'reqlock'); ?></a></p>
                </div>

                <p class="rql-actions">
                    <button type="submit" class="button button-primary button-hero">💾 <?php echo esc_html(__('Save settings', 'reqlock')); ?></button>
                </p>
            </form>

            <div class="rql-card">
                <h2><?php echo esc_html(__('Detected external hosts', 'reqlock')); ?> <?php echo $this->help_link('detected-external-hosts-panel', __('Detected external hosts', 'reqlock')); ?> <span class="rql-count"><?php echo count($seen); ?></span></h2>
                <?php if (empty($seen)) : ?>
                    <p class="rql-help"><?php echo esc_html__('Nothing logged yet. While active, blocked external hosts appear here as visitors load pages — use them to build your allow-list.', 'reqlock'); ?></p>
                <?php else : ?>
                    <table class="widefat striped rql-hosts">
                        <thead><tr><th dir="ltr">Host</th><th><?php echo esc_html(__('Source', 'reqlock')); ?></th><th><?php echo esc_html(__('First seen', 'reqlock')); ?></th></tr></thead>
                        <tbody>
                        <?php foreach ($seen as $host => $info) : ?>
                            <?php
                            // New entries are array('first'=>ts,'src'=>code); legacy entries are an int timestamp.
                            $ts  = is_array($info) ? (int) ($info['first'] ?? 0) : (int) $info;
                            $src = is_array($info) ? (string) ($info['src'] ?? '') : '';
                            ?>
                            <tr><td dir="ltr"><code><?php echo esc_html($host); ?></code></td>
                                <td><?php echo esc_html($src !== '' ? $this->format_source($src) : '—'); ?></td>
                                <td><?php echo esc_html(date_i18n('Y-m-d H:i', $ts)); ?></td></tr>
                        <?php endforeach; ?>
                        </tbody>
                    </table>
                    <form method="post" action="" style="margin-top:10px;">
                        <?php wp_nonce_field('reqlock_save_settings'); ?>
                        <input type="hidden" name="reqlock_save" value="1">
                        <input type="hidden" name="reqlock_clear_log" value="1">
                        <button type="submit" class="button">🗑️ <?php echo esc_html(__('Clear list', 'reqlock')); ?></button>
                    </form>
                <?php endif; ?>
            </div>

            <?php $conflicts = $this->scan_conflicts(); ?>
            <?php if (!empty($conflicts)) : ?>
            <div class="rql-card rql-conflicts">
                <h2>🔌 <?php echo esc_html__('External HTTP block (wp-config.php)', 'reqlock'); ?> <?php echo $this->help_link('wp-config-php-conflict-control', __('External HTTP block (wp-config.php)', 'reqlock')); ?></h2>
                <p class="rql-help"><?php echo esc_html__('ReqLock should be the single switch for external blocking. A hardcoded WP_HTTP_BLOCK_EXTERNAL blocks requests even when ReqLock is OFF (breaking plugin/theme installs, updates, and the directory) — disarm it so ReqLock controls blocking. You can re-arm (restore) it at any time.', 'reqlock'); ?></p>
                <form method="post" action="">
                    <?php wp_nonce_field('reqlock_save_settings'); ?>
                    <input type="hidden" name="reqlock_save" value="1">
                    <table class="widefat striped rql-hosts">
                        <thead><tr><th><?php echo esc_html__('Hardcoded block', 'reqlock'); ?></th><th dir="ltr"><?php echo esc_html__('Location', 'reqlock'); ?></th><th><?php echo esc_html__('Action', 'reqlock'); ?></th></tr></thead>
                        <tbody>
                        <?php foreach ($conflicts as $c) : ?>
                            <tr>
                                <td><code dir="ltr"><?php echo esc_html($c['label']); ?></code></td>
                                <td dir="ltr"><code><?php echo esc_html($c['file']); ?></code></td>
                                <td>
                                    <?php if ($c['type'] === 'wp_http_block_external' && $c['writable']) : ?>
                                        <button type="submit" name="reqlock_disarm" value="1" class="button button-secondary"><?php echo esc_html__('Disarm (comment out)', 'reqlock'); ?></button>
                                    <?php elseif ($c['type'] === 'wp_http_block_disarmed' && $c['writable']) : ?>
                                        <button type="submit" name="reqlock_rearm" value="1" class="button button-secondary"><?php echo esc_html__('Re-arm (restore block)', 'reqlock'); ?></button>
                                    <?php elseif ($c['type'] === 'file_block') : ?>
                                        <em><?php echo esc_html__('review manually', 'reqlock'); ?></em>
                                    <?php else : ?>
                                        <em><?php echo esc_html__('not writable — edit manually', 'reqlock'); ?></em>
                                    <?php endif; ?>
                                </td>
                            </tr>
                        <?php endforeach; ?>
                        </tbody>
                    </table>
                </form>
            </div>
            <?php endif; ?>

            <?php
            /**
             * Fires after ReqLock's own settings cards, before the credit line.
             * Add-ons (e.g. ReqLock Pro) render their own settings cards/panels here.
             *
             * @param ReqLock $reqlock The plugin instance.
             */
            do_action('reqlock_settings_after_cards', $this);
            ?>

            <?php if (!class_exists('ReqLock_Pro')) : ?>
            <div class="rql-card rql-upsell">
                <h2>⚡ <?php echo esc_html__('Upgrade to ReqLock Pro', 'reqlock'); ?></h2>
                <p class="rql-help"><?php echo wp_kses_post(__('Get the full egress toolkit — faster pages, stronger privacy, and outage-ready assets. See plans and details on <a href="https://reqlock.com/" target="_blank" rel="noopener">reqlock.com</a>.', 'reqlock')); ?></p>
                <div class="rql-plans" style="display:flex;gap:16px;flex-wrap:wrap;align-items:stretch;margin-top:8px;">
                    <div class="rql-plan" style="flex:1;min-width:240px;border:1px solid #dcdcde;border-radius:8px;padding:14px 16px;background:#fff;">
                        <h3 style="margin:0 0 8px;"><?php echo esc_html__('Free', 'reqlock'); ?></h3>
                        <p><?php echo esc_html__('Everything you need for outbound control: master switch, per-category toggles, privacy preset, timeout cap, allow-list, detected-hosts panel with source attribution, block-list mode (up to 2 hosts), developer hooks, and wp-config conflict control.', 'reqlock'); ?></p>
                    </div>
                    <div class="rql-plan rql-plan-pro" style="flex:1;min-width:240px;border:2px solid #2271b1;border-radius:8px;padding:14px 16px;background:#fff;">
                        <h3 style="margin:0 0 8px;"><?php echo esc_html__('Pro — everything in Free, plus:', 'reqlock'); ?></h3>
                        <ul style="margin:0 0 10px 18px;list-style:disc;">
                            <li><?php echo esc_html__('Localize external fonts, JS, CSS & images — served locally, GDPR-friendly, and still works offline.', 'reqlock'); ?></li>
                            <li><?php echo esc_html__('Lazy-load iframes & images with click-to-load facades.', 'reqlock'); ?></li>
                            <li><?php echo esc_html__('Auto-detect and auto-block slow hosts with per-source latency attribution.', 'reqlock'); ?></li>
                            <li><?php echo esc_html__('Unlimited block-list + *.example.com wildcard subdomains.', 'reqlock'); ?></li>
                            <li><?php echo esc_html__('Optimizer layer + serve cached assets during an outage.', 'reqlock'); ?></li>
                        </ul>
                        <p style="margin:0 0 10px;"><strong><?php echo esc_html__('Plans from $49/year', 'reqlock'); ?></strong></p>
                        <p style="margin-bottom:0;display:flex;gap:8px;flex-wrap:wrap;">
                            <a class="button button-primary" href="https://reqlock.com/#pricing" target="_blank" rel="noopener"><?php echo esc_html__('Get ReqLock Pro', 'reqlock'); ?></a>
                            <a class="button" href="https://reqlock.com/" target="_blank" rel="noopener"><?php echo esc_html__('Visit reqlock.com', 'reqlock'); ?></a>
                        </p>
                    </div>
                </div>
            </div>
            <?php endif; ?>

            <p class="rql-credit">
                <?php if ($fa) : // Persian audience -> WebRamz brand ?>
                Developed and maintained by the <strong>WebRamz DevOps Team</strong>.<br>
                توسعه و نگهداری‌شده توسط <strong>تیم دواپس وب‌رمز</strong>.<br>
                Website: <a href="https://webramz.com" target="_blank" rel="noopener">https://webramz.com</a>
                <?php else : // everyone else -> Rackset brand (translatable) ?>
                <?php echo wp_kses_post(__('Developed and maintained by the <strong>Rackset DevOps Team</strong>.', 'reqlock')); ?><br>
                <?php echo esc_html__('Website:', 'reqlock'); ?> <a href="https://rackset.com" target="_blank" rel="noopener">https://rackset.com</a>
                <?php endif; ?>
            </p>
        </div>
        <?php
    }
}

register_activation_hook(__FILE__, function () {
    if (get_option(ReqLock::OPT) === false) {
        add_option(ReqLock::OPT, ReqLock::defaults());
    }
});

add_action('plugins_loaded', array('ReqLock', 'instance'));
