<?php
declare(strict_types=1);

// Minimal WordPress test stubs for standalone CLI verification.
define( 'ABSPATH', __DIR__ . '/' );

$GLOBALS['wp_options']    = array(
	'ookcite_wp_settings' => array(
		'api_base'    => 'https://ookcite-api.turtletech.us',
		'web_base'    => 'https://ookcite.turtletech.us',
		'cache_ttl'   => 3600,
		'collections' => array( 'lab' => 'MIBWB7dXfZki' ),
	),
);
$GLOBALS['wp_transients'] = array();
$GLOBALS['wp_enqueued']   = array();
$GLOBALS['wp_http_calls'] = 0;

function get_option( string $key, $default = false ) {
	return $GLOBALS['wp_options'][ $key ] ?? $default;
}
function get_transient( string $key ) {
	return $GLOBALS['wp_transients'][ $key ] ?? false;
}
function set_transient( string $key, $value, int $ttl ): bool {
	$GLOBALS['wp_transients'][ $key ] = $value;
	return true;
}
function wp_enqueue_style( string $handle, string $src ): void {
	$GLOBALS['wp_enqueued'][] = $handle . ':css';
}
function wp_enqueue_script( string $handle, string $src ): void {
	$GLOBALS['wp_enqueued'][] = $handle . ':js';
}
function plugins_url( string $path, string $file ): string {
	return 'https://example.org/wp-content/plugins/ookcite/' . $path;
}
function is_wp_error( $thing ): bool {
	return false;
}
function wp_remote_get( string $url, array $args = array() ): array {
	$GLOBALS['wp_http_calls']++;
	if ( str_ends_with( $url, '/export.bib' ) ) {
		return array(
			'code' => 200,
			'body' => "@article{goswami2025,\n  title = {Femtosecond Pulses},\n  year = {2025}\n}\n",
		);
	}
	return array(
		'code' => 200,
		'body' => json_encode(
			array(
				'name'    => 'FemtoLab Publications',
				'entries' => array(
					array(
						'id'       => 'e1',
						'tags'     => array( 'optics', 'femtosecond' ),
						'metadata' => array(
							'title'        => 'Femtosecond Pulses <script>alert(1)</script>',
							'year'         => 2025,
							'journal'      => 'Optics Letters',
							'doi'          => '10.1364/OL.50.000001',
							'oa_pdf_url'   => 'https://example.org/paper.pdf',
							'authors'      => array( array( 'given' => 'Debabrata', 'family' => 'Goswami' ) ),
							'citation_key' => 'goswami2025',
						),
					),
					array(
						'id'       => 'e2',
						'tags'     => array( 'review' ),
						'metadata' => array(
							'title'   => 'Older Review',
							'year'    => 2021,
							'journal' => 'Chem. Rev.',
							'authors' => array( 'A. Researcher' ),
						),
					),
				),
			)
		),
	);
}
function wp_remote_retrieve_response_code( array $resp ): int {
	return $resp['code'];
}
function wp_remote_retrieve_body( array $resp ): string {
	return $resp['body'];
}

require_once __DIR__ . '/../ookcite-wordpress.php';

function assert_true( bool $cond, string $msg ): void {
	if ( ! $cond ) {
		fwrite( STDERR, "FAIL: {$msg}\n" );
		exit( 1 );
	}
}

// 1. Alias resolution + HTML prerender + XSS escaping + JSON-LD + lazy enqueue.
$html = ookcite_wp_render_collection( array( 'token' => 'lab' ) );
assert_true( str_contains( $html, 'data-ookcite-token="MIBWB7dXfZki"' ), 'alias resolves to share token' );
assert_true( str_contains( $html, 'FemtoLab Publications' ), 'collection title rendered' );
assert_true( ! str_contains( $html, '<script>alert(1)</script>' ), 'XSS escaped in HTML output' );
assert_true( str_contains( $html, 'application/ld+json' ), 'JSON-LD emitted' );
assert_true( in_array( 'ookcite-ssg:css', $GLOBALS['wp_enqueued'], true ), 'CSS enqueued lazily' );
assert_true( in_array( 'ookcite-ssg:js', $GLOBALS['wp_enqueued'], true ), 'JS enqueued lazily' );
assert_true( 1 === $GLOBALS['wp_http_calls'], 'fetched once' );

// 2. Transient cache hit avoids a second HTTP request + year/OA filter works.
$filtered = ookcite_wp_render_collection( array( 'token' => 'lab', 'year' => '2025', 'oa_only' => 'true' ) );
assert_true( 1 === $GLOBALS['wp_http_calls'], 'second call served from WP transient cache' );
assert_true( ! str_contains( $filtered, 'Older Review' ), 'year + OA filter excluded 2021 entry' );

// 3. Invalid token rejected cleanly.
$bad = ookcite_wp_render_collection( array( 'token' => '../bad' ) );
assert_true( str_contains( $bad, 'ookcite-wp-error' ), 'invalid token rejected' );

// 4. BibTeX shortcode renders collapsible block.
$bib = ookcite_wp_render_bib( array( 'token' => 'lab' ) );
assert_true( str_contains( $bib, '<details class="ookcite-bib-details">' ), 'collapsible details rendered' );
assert_true( str_contains( $bib, '@article{goswami2025' ), 'BibTeX content rendered' );

echo "wordpress-ookcite PHP tests passed (4/4)!\n";
