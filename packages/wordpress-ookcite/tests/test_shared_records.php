<?php
declare(strict_types=1);

// The records in tests/shared are the ones every plugin has to read the same way.
define( 'ABSPATH', __DIR__ . '/' );
require_once __DIR__ . '/../ookcite-wordpress.php';

$shared = __DIR__ . '/../../../tests/shared';
foreach ( array( 'antics', 'mixed', 'shapes', 'hostile', 'reading' ) as $name ) {
	$payload  = json_decode( (string) file_get_contents( "{$shared}/collections/{$name}.json" ), true );
	$expected = json_decode( (string) file_get_contents( "{$shared}/expected/{$name}.json" ), true );
	$entries  = array_map( 'ookcite_wp_normalize_entry', $payload['entries'] );
	if ( count( $entries ) !== count( $expected ) ) {
		fwrite( STDERR, "FAIL: {$name}: wrong number of entries\n" );
		exit( 1 );
	}
	foreach ( $expected as $i => $wanted ) {
		$read = array_intersect_key( $entries[ $i ], $wanted );
		ksort( $read );
		ksort( $wanted );
		if ( $read !== $wanted ) {
			fwrite( STDERR, "FAIL: {$name}: entry {$i} differs\n" . json_encode( array_udiff_assoc( $wanted, $read, static fn( $a, $b ) => $a === $b ? 0 : 1 ) ) . "\n" );
			exit( 1 );
		}
	}
}

echo "wordpress-ookcite shared records passed!\n";

// Only web addresses become links, and DOIs are quoted.
$hostile = json_decode( (string) file_get_contents( "{$shared}/collections/hostile.json" ), true );
function get_transient( string $key ) {
	return 0 === strpos( $key, 'ookcite_col_' ) ? $GLOBALS['hostile'] : false;
}
$html = ookcite_wp_render_collection( array( 'token' => 'shared-hostile' ) );
foreach ( array( 'href="javascript:' => false, 'href="https://doi.org/10.1000/a%3Fb%23c%26d%3D%22e%22%20f"' => true ) as $needle => $wanted ) {
	if ( $wanted !== ( false !== strpos( $html, $needle ) ) ) {
		fwrite( STDERR, "FAIL: links of hostile records: {$needle}\n" );
		exit( 1 );
	}
}
echo "wordpress-ookcite links passed!\n";

$hostile = json_decode( (string) file_get_contents( "{$shared}/collections/reading.json" ), true );
$html    = ookcite_wp_render_collection( array( 'token' => 'shared-reading' ) );
if ( 3 !== substr_count( $html, 'class="ook-badge ook-read"' )
	|| false === strpos( $html, 'Read (accepted manuscript)' )
	|| preg_match( '/private-fixture|not-in-the-record|source=untrusted/', $html ) ) {
	fwrite( STDERR, "FAIL: expected only three public reading copies\n" );
	exit( 1 );
}
