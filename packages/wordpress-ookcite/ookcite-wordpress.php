<?php
/**
 * Plugin Name: OokCite Bibliographies
 * Plugin URI: https://github.com/TurtleTech-ehf/ookcite-ssg
 * Description: Embed live, searchable, faceted academic bibliographies and BibTeX exports from OokCite shared collections with server-side caching, SEO prerendering, and a Gutenberg block.
 * Version: 0.2.0
 * Requires at least: 6.2
 * Requires PHP: 7.4
 * Author: TurtleTech ehf.
 * Author URI: https://turtletech.us
 * License: GPL-2.0-or-later
 * License URI: https://www.gnu.org/licenses/gpl-2.0.html
 * Text Domain: ookcite-bibliographies
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

define( 'OOKCITE_WP_VERSION', '0.2.0' );
define( 'OOKCITE_WP_DEFAULT_API', 'https://ookcite-api.turtletech.us' );
define( 'OOKCITE_WP_DEFAULT_WEB', 'https://ookcite.turtletech.us' );
define( 'OOKCITE_WP_OPTION_KEY', 'ookcite_wp_settings' );

/**
 * Retrieve plugin settings with safe defaults.
 *
 * @return array<string, mixed>
 */
function ookcite_wp_get_settings(): array {
	$defaults = array(
		'api_base'    => OOKCITE_WP_DEFAULT_API,
		'web_base'    => OOKCITE_WP_DEFAULT_WEB,
		'cache_ttl'   => 3600,
		'collections' => array(),
	);
	$stored = function_exists( 'get_option' ) ? get_option( OOKCITE_WP_OPTION_KEY, array() ) : array();
	if ( ! is_array( $stored ) ) {
		$stored = array();
	}
	return array_merge( $defaults, $stored );
}

/**
 * Resolve either a named alias (configured in Settings -> OokCite) or a raw share token.
 */
function ookcite_wp_resolve_token( string $token_or_alias ): string {
	$key      = trim( $token_or_alias );
	$settings = ookcite_wp_get_settings();
	if ( isset( $settings['collections'][ $key ] ) && is_string( $settings['collections'][ $key ] ) ) {
		$resolved = trim( $settings['collections'][ $key ] );
		if ( '' !== $resolved ) {
			return $resolved;
		}
	}
	return $key;
}

/**
 * Validate a public share token (alphanumeric, hyphen, underscore only).
 */
function ookcite_wp_is_valid_token( string $token ): bool {
	return (bool) preg_match( '/^[A-Za-z0-9_-]{4,128}$/', $token );
}

/**
 * Fetch and cache a shared OokCite collection JSON payload via WP Transients.
 *
 * @return array<string, mixed>|null
 */
function ookcite_wp_fetch_collection( string $token ): ?array {
	if ( ! ookcite_wp_is_valid_token( $token ) ) {
		return null;
	}
	$cache_key = 'ookcite_col_' . md5( $token );
	if ( function_exists( 'get_transient' ) ) {
		$cached = get_transient( $cache_key );
		if ( is_array( $cached ) ) {
			return $cached;
		}
	}

	$settings = ookcite_wp_get_settings();
	$api_base = rtrim( (string) $settings['api_base'], '/' );
	$url      = $api_base . '/api/v1/shared/' . rawurlencode( $token );

	if ( ! function_exists( 'wp_remote_get' ) ) {
		return null;
	}
	$response = wp_remote_get(
		$url,
		array(
			'timeout' => 10,
			'headers' => array( 'Accept' => 'application/json' ),
		)
	);
	if ( function_exists( 'is_wp_error' ) && is_wp_error( $response ) ) {
		return null;
	}
	$status = function_exists( 'wp_remote_retrieve_response_code' )
		? (int) wp_remote_retrieve_response_code( $response )
		: 0;
	if ( 200 !== $status ) {
		return null;
	}
	$body = function_exists( 'wp_remote_retrieve_body' )
		? (string) wp_remote_retrieve_body( $response )
		: '';
	$data = json_decode( $body, true );
	if ( ! is_array( $data ) ) {
		return null;
	}

	$ttl = max( 60, (int) $settings['cache_ttl'] );
	if ( function_exists( 'set_transient' ) ) {
		set_transient( $cache_key, $data, $ttl );
	}
	return $data;
}

/**
 * Fetch and cache canonical BibTeX for a shared OokCite collection.
 */
function ookcite_wp_fetch_bibtex( string $token ): ?string {
	if ( ! ookcite_wp_is_valid_token( $token ) ) {
		return null;
	}
	$cache_key = 'ookcite_bib_' . md5( $token );
	if ( function_exists( 'get_transient' ) ) {
		$cached = get_transient( $cache_key );
		if ( is_string( $cached ) ) {
			return $cached;
		}
	}

	$settings = ookcite_wp_get_settings();
	$api_base = rtrim( (string) $settings['api_base'], '/' );
	$url      = $api_base . '/api/v1/shared/' . rawurlencode( $token ) . '/export.bib';

	if ( ! function_exists( 'wp_remote_get' ) ) {
		return null;
	}
	$response = wp_remote_get( $url, array( 'timeout' => 10 ) );
	if ( function_exists( 'is_wp_error' ) && is_wp_error( $response ) ) {
		return null;
	}
	$status = function_exists( 'wp_remote_retrieve_response_code' )
		? (int) wp_remote_retrieve_response_code( $response )
		: 0;
	if ( 200 !== $status ) {
		return null;
	}
	$bib = function_exists( 'wp_remote_retrieve_body' )
		? (string) wp_remote_retrieve_body( $response )
		: '';

	$ttl = max( 60, (int) $settings['cache_ttl'] );
	if ( function_exists( 'set_transient' ) ) {
		set_transient( $cache_key, $bib, $ttl );
	}
	return $bib;
}

/**
 * Enqueue shared @ookcite/core assets lazily on pages that render a shortcode or block.
 */
function ookcite_wp_enqueue_assets(): void {
	if ( ! function_exists( 'wp_enqueue_style' ) || ! function_exists( 'plugins_url' ) ) {
		return;
	}
	wp_enqueue_style(
		'ookcite-ssg',
		plugins_url( 'assets/ookcite-ssg.css', __FILE__ ),
		array(),
		OOKCITE_WP_VERSION
	);
	wp_enqueue_script(
		'ookcite-ssg',
		plugins_url( 'assets/ookcite-ssg.js', __FILE__ ),
		array(),
		OOKCITE_WP_VERSION,
		true
	);
}

/**
 * Read a scalar API value as trimmed text.
 *
 * @param mixed $value Raw value.
 */
function ookcite_wp_text( $value ): string {
	return is_string( $value ) || is_int( $value ) || is_float( $value ) ? trim( (string) $value ) : '';
}

/**
 * Split a name written as "Given Family" or "Family, Given".
 *
 * @return array<string, string>
 */
function ookcite_wp_split_name( string $name ): array {
	if ( false !== strpos( $name, ',' ) ) {
		list( $family, $given ) = array_map( 'trim', explode( ',', $name, 2 ) );
		return '' !== $family && '' !== $given
			? array(
				'family' => $family,
				'given'  => $given,
			)
			: array( 'literal' => $name );
	}
	$words = preg_split( '/\s+/', $name );
	if ( ! is_array( $words ) || count( $words ) < 2 ) {
		return array( 'literal' => $name );
	}
	$family = array_pop( $words );
	return array(
		'family' => $family,
		'given'  => implode( ' ', $words ),
	);
}

/**
 * Read one author as the name to display and its parts.
 *
 * @param mixed $raw Raw author.
 * @return array{0: string, 1: array<string, string>}|null
 */
function ookcite_wp_read_author( $raw ): ?array {
	if ( is_array( $raw ) ) {
		$family = ookcite_wp_text( $raw['family'] ?? $raw['last'] ?? '' );
		$given  = ookcite_wp_text( $raw['given'] ?? $raw['first'] ?? '' );
		if ( '' !== $family && '' !== $given ) {
			return array(
				$given . ' ' . $family,
				array(
					'family' => $family,
					'given'  => $given,
				),
			);
		}
		foreach ( array( $family, $given, ookcite_wp_text( $raw['literal'] ?? '' ) ) as $whole ) {
			if ( '' !== $whole ) {
				return array( $whole, array( 'literal' => $whole ) );
			}
		}
		$raw = $raw['name'] ?? $raw['full_name'] ?? '';
	}
	$name = ookcite_wp_text( $raw );
	return '' === $name ? null : array( $name, ookcite_wp_split_name( $name ) );
}

/**
 * Read a four-digit year from a number, a date string, {"year": …} or {"date-parts": …}.
 *
 * @param mixed $value Raw date.
 */
function ookcite_wp_read_year( $value ): ?int {
	if ( is_array( $value ) ) {
		return ookcite_wp_read_year( $value['date-parts'][0][0] ?? $value['year'] ?? null );
	}
	return preg_match( '/(?<!\d)[12]\d{3}(?!\d)/', ookcite_wp_text( $value ), $match ) ? (int) $match[0] : null;
}

/**
 * Link to a DOI. Older DOIs contain characters such as "<", "#" and "?".
 */
function ookcite_wp_doi_url( string $doi ): string {
	$path = str_replace( array( '%2F', '%3A', '%28', '%29', '%3B' ), array( '/', ':', '(', ')', ';' ), rawurlencode( $doi ) );
	return 'https://doi.org/' . preg_replace( '/%25([0-9A-Fa-f]{2})/', '%$1', $path );
}

/**
 * Convert an OokCite API entry into the normalized payload expected by ookcite-ssg.js.
 *
 * The rules are those of packages/core/python/records.py; tests/shared holds
 * the records that every plugin has to read the same way.
 *
 * @param array<string, mixed> $entry Raw entry object.
 * @return array<string, mixed>
 */
function ookcite_wp_normalize_entry( array $entry ): array {
	$meta = isset( $entry['metadata'] ) && is_array( $entry['metadata'] ) ? $entry['metadata'] : array();
	$pick = static function ( string ...$keys ) use ( $meta, $entry ) {
		foreach ( array( $meta, $entry ) as $source ) {
			foreach ( $keys as $key ) {
				if ( ! in_array( $source[ $key ] ?? null, array( null, '', array() ), true ) ) {
					return $source[ $key ];
				}
			}
		}
		return null;
	};

	$raw_authors = $pick( 'authors', 'author' ) ?? array();
	if ( is_string( $raw_authors ) ) {
		$raw_authors = preg_split( '/\s+and\s+|;/', $raw_authors );
	} elseif ( is_array( $raw_authors ) && array_keys( $raw_authors ) !== range( 0, count( $raw_authors ) - 1 ) ) {
		$raw_authors = array( $raw_authors );
	}
	$people = array_values( array_filter( array_map( 'ookcite_wp_read_author', is_array( $raw_authors ) ? $raw_authors : array() ) ) );

	// The API writes types outside its own list as {"Other": "Misc"}.
	$type = $pick( 'entry_type', 'type' );
	$type = strtolower( ookcite_wp_text( is_array( $type ) ? reset( $type ) : $type ) );

	$tags = ! empty( $entry['tags'] ) ? $entry['tags'] : $pick( 'tags', 'keywords' );
	if ( is_string( $tags ) ) {
		$tags = explode( ',', $tags );
	}
	$tags = is_array( $tags ) ? array_values( array_filter( array_map( 'ookcite_wp_text', $tags ), 'strlen' ) ) : array();

	$year = null;
	foreach ( array( 'year', 'published_year', 'publication_year', 'date', 'issued' ) as $key ) {
		$year = $year ?? ookcite_wp_read_year( $pick( $key ) );
	}
	$title = ookcite_wp_text( $pick( 'title' ) );

	return array(
		'cite_key'   => ookcite_wp_text( $pick( 'cite_key', 'citation_key', 'key' ) ),
		'title'      => '' !== $title ? $title : 'Untitled',
		'authors'    => array_column( $people, 0 ),
		'names'      => array_column( $people, 1 ),
		'year'       => $year,
		'venue'      => ookcite_wp_text( $pick( 'venue', 'journal', 'container_title', 'container-title', 'booktitle', 'institution', 'school', 'publisher' ) ),
		'doi'        => (string) preg_replace( '#^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)#i', '', ookcite_wp_text( $pick( 'doi' ) ) ),
		'url'        => ookcite_wp_text( $pick( 'url' ) ),
		'oa_pdf_url' => ookcite_wp_text( $pick( 'oa_pdf_url', 'pdf_url', 'open_access_url' ) ),
		'abstract'   => ookcite_wp_text( $pick( 'abstract', 'abstract_text' ) ),
		'entry_type' => '' !== $type ? $type : 'article',
		'volume'     => ookcite_wp_text( $pick( 'volume' ) ),
		'issue'      => ookcite_wp_text( $pick( 'issue', 'number' ) ),
		'pages'      => ookcite_wp_text( $pick( 'pages' ) ),
		'tags'       => $tags,
	);
}

/**
 * Normalize every entry of a shared collection payload.
 *
 * @param array<string, mixed> $payload Decoded API answer.
 * @return array<int, array<string, mixed>>
 */
function ookcite_wp_normalize_entries( array $payload ): array {
	$raw = $payload['entries'] ?? $payload['items'] ?? array();
	return array_map( 'ookcite_wp_normalize_entry', array_values( array_filter( is_array( $raw ) ? $raw : array(), 'is_array' ) ) );
}

/**
 * Build Schema.org ScholarlyArticle JSON-LD for SEO.
 *
 * @param array<int, array<string, mixed>> $entries Normalized entries.
 */
function ookcite_wp_render_jsonld( array $entries ): string {
	$graph = array();
	foreach ( array_slice( $entries, 0, 50 ) as $item ) {
		$node = array(
			'@type' => 'ScholarlyArticle',
			'name'  => $item['title'],
		);
		if ( ! empty( $item['year'] ) ) {
			$node['datePublished'] = (string) $item['year'];
		}
		if ( ! empty( $item['authors'] ) ) {
			$node['author'] = array_map(
				static function ( string $name ): array {
					return array(
						'@type' => 'Person',
						'name'  => $name,
					);
				},
				$item['authors']
			);
		}
		if ( ! empty( $item['doi'] ) ) {
			$node['sameAs'] = ookcite_wp_doi_url( $item['doi'] );
		} elseif ( ! empty( $item['url'] ) ) {
			$node['url'] = $item['url'];
		}
		$graph[] = $node;
	}
	if ( empty( $graph ) ) {
		return '';
	}
	$payload = array(
		'@context' => 'https://schema.org',
		'@graph'   => $graph,
	);
	$flags = JSON_HEX_TAG | JSON_HEX_AMP | JSON_HEX_APOS | JSON_HEX_QUOT | JSON_UNESCAPED_SLASHES;
	$json  = function_exists( 'wp_json_encode' )
		? wp_json_encode( $payload, $flags )
		: json_encode( $payload, $flags );
	return '<script type="application/ld+json">' . $json . '</script>';
}

/**
 * Render an OokCite collection widget (shared by shortcode and Gutenberg block).
 *
 * @param array<string, mixed> $atts Attributes.
 */
function ookcite_wp_render_collection( array $atts ): string {
	$defaults = array(
		'token'   => '',
		'title'   => '',
		'group'   => 'year',
		'facets'  => 'true',
		'theme'   => 'auto',
		'year'    => '',
		'tag'     => '',
		'oa_only' => 'false',
		'limit'   => '0',
		'jsonld'  => 'true',
	);
	$atts     = array_merge( $defaults, $atts );
	$token    = ookcite_wp_resolve_token( (string) $atts['token'] );

	if ( ! ookcite_wp_is_valid_token( $token ) ) {
		return '<p class="ookcite-wp-error">OokCite: missing or invalid collection share token.</p>';
	}

	ookcite_wp_enqueue_assets();

	$settings = ookcite_wp_get_settings();
	$web_base = rtrim( (string) $settings['web_base'], '/' );
	$api_base = rtrim( (string) $settings['api_base'], '/' );
	$share    = $web_base . '/shared/' . rawurlencode( $token );
	$bib_url  = $api_base . '/api/v1/shared/' . rawurlencode( $token ) . '/export.bib';

	$data    = ookcite_wp_fetch_collection( $token );
	$entries = array();
	$title   = trim( (string) $atts['title'] );

	if ( is_array( $data ) ) {
		if ( '' === $title && ! empty( $data['name'] ) ) {
			$title = (string) $data['name'];
		}
		$entries = ookcite_wp_normalize_entries( $data );
	}

	// Optional server-side pre-filters.
	$filter_year = trim( (string) $atts['year'] );
	if ( '' !== $filter_year && is_numeric( $filter_year ) ) {
		$y       = (int) $filter_year;
		$entries = array_values(
			array_filter(
				$entries,
				static fn( array $e ): bool => ( $e['year'] ?? null ) === $y
			)
		);
	}
	$filter_tag = strtolower( trim( (string) $atts['tag'] ) );
	if ( '' !== $filter_tag ) {
		$entries = array_values(
			array_filter(
				$entries,
				static function ( array $e ) use ( $filter_tag ): bool {
					foreach ( $e['tags'] as $t ) {
						if ( strtolower( (string) $t ) === $filter_tag ) {
							return true;
						}
					}
					return false;
				}
			)
		);
	}
	if ( 'true' === strtolower( (string) $atts['oa_only'] ) || true === $atts['oa_only'] ) {
		$entries = array_values(
			array_filter(
				$entries,
				static fn( array $e ): bool => '' !== (string) ( $e['oa_pdf_url'] ?? '' )
			)
		);
	}
	$limit = (int) $atts['limit'];
	if ( $limit > 0 && count( $entries ) > $limit ) {
		$entries = array_slice( $entries, 0, $limit );
	}

	$esc_attr = static fn( string $s ): string => function_exists( 'esc_attr' )
		? esc_attr( $s )
		: htmlspecialchars( $s, ENT_QUOTES, 'UTF-8' );
	$esc_html = static fn( string $s ): string => function_exists( 'esc_html' )
		? esc_html( $s )
		: htmlspecialchars( $s, ENT_QUOTES, 'UTF-8' );
	$esc_url  = static fn( string $s ): string => function_exists( 'esc_url' )
		? esc_url( $s )
		: htmlspecialchars( $s, ENT_QUOTES, 'UTF-8' );

	$payload = array(
		'token'      => $token,
		'title'      => $title,
		'groupBy'    => (string) $atts['group'],
		'facets'     => 'false' !== strtolower( (string) $atts['facets'] ),
		'theme'      => (string) $atts['theme'],
		'shareUrl'   => $share,
		'bibtexUrl'  => $bib_url,
		'entries'    => $entries,
	);
	$flags = JSON_HEX_TAG | JSON_HEX_AMP | JSON_HEX_APOS | JSON_HEX_QUOT | JSON_UNESCAPED_SLASHES;
	$json  = function_exists( 'wp_json_encode' )
		? wp_json_encode( $payload, $flags )
		: json_encode( $payload, $flags );

	// Prerendered crawlable fallback HTML (upgraded in-place by ookcite-ssg.js).
	$items_html = '';
	foreach ( $entries as $item ) {
		$href = '';
		if ( '' !== $item['doi'] ) {
			$href = ookcite_wp_doi_url( $item['doi'] );
		} elseif ( preg_match( '#^https?://#i', $item['url'] ) ) {
			$href = $item['url'];
		}
		$title_html = '' !== $href
			? '<a href="' . $esc_url( $href ) . '" rel="noopener noreferrer">' . $esc_html( $item['title'] ) . '</a>'
			: $esc_html( $item['title'] );
		$meta_parts = array_filter(
			array(
				implode( ', ', $item['authors'] ),
				$item['venue'],
				null !== $item['year'] ? (string) $item['year'] : '',
			)
		);
		$items_html .= '<li class="ookcite-ssg-fallback-item"><strong>' . $title_html . '</strong>'
			. ( ! empty( $meta_parts ) ? ' — ' . $esc_html( implode( ' · ', $meta_parts ) ) : '' )
			. '</li>';
	}

	$heading = '' !== $title ? '<h3 class="ookcite-ssg-title">' . $esc_html( $title ) . '</h3>' : '';
	$jsonld  = ( 'false' !== strtolower( (string) $atts['jsonld'] ) )
		? ookcite_wp_render_jsonld( $entries )
		: '';

	return '<div class="ookcite-ssg" data-ookcite-token="' . $esc_attr( $token ) . '"'
		. ' data-ookcite-theme="' . $esc_attr( (string) $atts['theme'] ) . '">'
		. $heading
		. '<script type="application/json" class="ookcite-ssg-data">' . $json . '</script>'
		. '<div class="ookcite-ssg-mount">'
		. ( '' !== $items_html ? '<ul class="ookcite-ssg-fallback">' . $items_html . '</ul>' : '' )
		. '<p class="ookcite-ssg-links"><a href="' . $esc_url( $share ) . '" rel="noopener noreferrer">Open in OokCite</a> · '
		. '<a href="' . $esc_url( $bib_url ) . '" rel="noopener noreferrer">Download .bib</a></p>'
		. '</div></div>'
		. $jsonld;
}

/**
 * Render canonical BibTeX block for `[ookcite_bib token="..."]`.
 *
 * @param array<string, mixed> $atts Attributes.
 */
function ookcite_wp_render_bib( array $atts ): string {
	$defaults  = array(
		'token'     => '',
		'collapsed' => 'true',
		'summary'   => 'BibTeX',
	);
	$atts      = array_merge( $defaults, $atts );
	$token     = ookcite_wp_resolve_token( (string) $atts['token'] );
	if ( ! ookcite_wp_is_valid_token( $token ) ) {
		return '<p class="ookcite-wp-error">OokCite: missing or invalid collection share token.</p>';
	}

	ookcite_wp_enqueue_assets();
	$bib      = ookcite_wp_fetch_bibtex( $token );
	$esc_html = static fn( string $s ): string => function_exists( 'esc_html' )
		? esc_html( $s )
		: htmlspecialchars( $s, ENT_QUOTES, 'UTF-8' );

	if ( null === $bib || '' === trim( $bib ) ) {
		$settings = ookcite_wp_get_settings();
		$bib_url  = rtrim( (string) $settings['api_base'], '/' ) . '/api/v1/shared/' . rawurlencode( $token ) . '/export.bib';
		$esc_url  = static fn( string $s ): string => function_exists( 'esc_url' ) ? esc_url( $s ) : htmlspecialchars( $s, ENT_QUOTES, 'UTF-8' );
		return '<p><a href="' . $esc_url( $bib_url ) . '" rel="noopener noreferrer">Download BibTeX (.bib)</a></p>';
	}

	$pre = '<pre class="ookcite-bib-block"><code>' . $esc_html( $bib ) . '</code></pre>';
	if ( 'false' !== strtolower( (string) $atts['collapsed'] ) ) {
		return '<details class="ookcite-bib-details"><summary>' . $esc_html( (string) $atts['summary'] ) . '</summary>' . $pre . '</details>';
	}
	return $pre;
}

/**
 * Register shortcodes, Gutenberg block, and admin settings when running inside WordPress.
 */
function ookcite_wp_init(): void {
	if ( function_exists( 'add_shortcode' ) ) {
		add_shortcode( 'ookcite_collection', 'ookcite_wp_render_collection' );
		add_shortcode( 'ookcite_bib', 'ookcite_wp_render_bib' );
	}
	if ( function_exists( 'register_block_type' ) && file_exists( __DIR__ . '/blocks/collection/block.json' ) ) {
		register_block_type(
			__DIR__ . '/blocks/collection',
			array(
				'render_callback' => 'ookcite_wp_render_collection',
			)
		);
	}
}

/**
 * Register Settings -> OokCite admin page for named collection aliases & cache TTL.
 */
function ookcite_wp_admin_menu(): void {
	if ( function_exists( 'add_options_page' ) ) {
		add_options_page(
			'OokCite Bibliographies',
			'OokCite',
			'manage_options',
			'ookcite-bibliographies',
			'ookcite_wp_render_settings_page'
		);
	}
}

function ookcite_wp_render_settings_page(): void {
	if ( ! function_exists( 'current_user_can' ) || ! current_user_can( 'manage_options' ) ) {
		return;
	}
	$settings = ookcite_wp_get_settings();
	if ( isset( $_POST['ookcite_wp_nonce'] ) && function_exists( 'wp_verify_nonce' ) && wp_verify_nonce( sanitize_text_field( wp_unslash( $_POST['ookcite_wp_nonce'] ) ), 'ookcite_wp_save' ) ) {
		$api_base  = isset( $_POST['api_base'] ) ? esc_url_raw( wp_unslash( $_POST['api_base'] ) ) : OOKCITE_WP_DEFAULT_API;
		$cache_ttl = isset( $_POST['cache_ttl'] ) ? max( 60, (int) $_POST['cache_ttl'] ) : 3600;
		$raw_map   = isset( $_POST['collections_raw'] ) ? (string) wp_unslash( $_POST['collections_raw'] ) : '';
		$parsed    = array();
		foreach ( preg_split( '/\r\n|\r|\n/', $raw_map ) as $line ) {
			$line = trim( $line );
			if ( '' === $line || false === strpos( $line, '=' ) ) {
				continue;
			}
			list( $alias, $tok ) = array_map( 'trim', explode( '=', $line, 2 ) );
			if ( '' !== $alias && ookcite_wp_is_valid_token( $tok ) ) {
				$parsed[ $alias ] = $tok;
			}
		}
		$settings['api_base']    = '' !== $api_base ? $api_base : OOKCITE_WP_DEFAULT_API;
		$settings['cache_ttl']   = $cache_ttl;
		$settings['collections'] = $parsed;
		update_option( OOKCITE_WP_OPTION_KEY, $settings );
		echo '<div class="notice notice-success"><p>OokCite settings saved.</p></div>';
	}

	$lines = array();
	foreach ( $settings['collections'] as $alias => $tok ) {
		$lines[] = $alias . '=' . $tok;
	}
	?>
	<div class="wrap">
		<h1>OokCite Bibliographies</h1>
		<form method="post">
			<?php wp_nonce_field( 'ookcite_wp_save', 'ookcite_wp_nonce' ); ?>
			<table class="form-table" role="presentation">
				<tr>
					<th scope="row"><label for="ookcite_api_base">API Base URL</label></th>
					<td><input name="api_base" id="ookcite_api_base" type="url" class="regular-text" value="<?php echo esc_attr( $settings['api_base'] ); ?>" /></td>
				</tr>
				<tr>
					<th scope="row"><label for="ookcite_cache_ttl">Cache TTL (seconds)</label></th>
					<td><input name="cache_ttl" id="ookcite_cache_ttl" type="number" min="60" value="<?php echo esc_attr( (string) $settings['cache_ttl'] ); ?>" /></td>
				</tr>
				<tr>
					<th scope="row"><label for="ookcite_collections_raw">Named Collection Aliases</label></th>
					<td>
						<textarea name="collections_raw" id="ookcite_collections_raw" rows="6" cols="50" class="code" placeholder="publications=MIBWB7dXfZki"><?php echo esc_textarea( implode( "\n", $lines ) ); ?></textarea>
						<p class="description">One <code>alias=SHARE_TOKEN</code> per line. Use <code>[ookcite_collection token="publications"]</code> in any post or page.</p>
					</td>
				</tr>
			</table>
			<?php submit_button(); ?>
		</form>
	</div>
	<?php
}

if ( function_exists( 'add_action' ) ) {
	add_action( 'init', 'ookcite_wp_init' );
	add_action( 'admin_menu', 'ookcite_wp_admin_menu' );
}
