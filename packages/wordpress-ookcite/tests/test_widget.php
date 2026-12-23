<?php
declare(strict_types=1);

// The page has to hold what ookcite-ssg.js looks for, and has to survive an
// API that cannot be reached.
define( 'ABSPATH', __DIR__ . '/' );

$transients = array();
$http_calls = 0;
$http_code  = 200;
$payload    = (string) file_get_contents( __DIR__ . '/../../../tests/shared/collections/antics.json' );

function get_option( string $key, $default = false ) {
	return $default;
}
function get_transient( string $key ) {
	return $GLOBALS['transients'][ $key ] ?? false;
}
function set_transient( string $key, $value, int $ttl ): bool {
	$GLOBALS['transients'][ $key ] = $value;
	return true;
}
function wp_remote_get( string $url, array $args = array() ): array {
	$GLOBALS['http_calls']++;
	return array();
}
function wp_remote_retrieve_response_code( array $response ): int {
	return $GLOBALS['http_code'];
}
function wp_remote_retrieve_body( array $response ): string {
	return $GLOBALS['payload'];
}

$versions = array();
function plugins_url( string $path, string $file ): string {
	return 'https://example.org/' . $path;
}
function wp_enqueue_style( string $handle, string $src, array $deps, string $version ): void {
	$GLOBALS['versions'][ basename( $src ) ] = $version;
}
function wp_enqueue_script( string $handle, string $src, array $deps, string $version ): void {
	$GLOBALS['versions'][ basename( $src ) ] = $version;
}

require_once __DIR__ . '/../ookcite-wordpress.php';

function check( bool $condition, string $message ): void {
	if ( ! $condition ) {
		fwrite( STDERR, "FAIL: {$message}\n" );
		exit( 1 );
	}
}

function page_data( string $html ): ?array {
	return preg_match( '#data-ook-data="1">(.*?)</script>#s', $html, $match ) ? json_decode( $match[1], true ) : null;
}

$html = ookcite_wp_render_collection( array( 'token' => 'https://ookcite.turtletech.us/shared/y5LhzzlOEYdo' ) );
foreach ( array( 'class="ookcite-shell"', 'data-ook-token="y5LhzzlOEYdo"', 'class="ook-controls"', 'class="ook-body"', 'class="ook-title"' ) as $hook ) {
	check( false !== strpos( $html, $hook ), "the browser script needs {$hook}" );
}
check( 11 === count( page_data( $html ) ?? array() ), 'all records travel to the browser' );

foreach ( $versions as $file => $version ) {
	check( false !== strpos( $version, (string) filemtime( __DIR__ . '/../assets/' . $file ) ), "browsers load a changed {$file} again" );
}
check( 2 === count( $versions ), 'the page loads the stylesheet and the script' );

$html = ookcite_wp_render_collection( array( 'token' => 'y5LhzzlOEYdo', 'year' => '1901' ) );
check( array() === page_data( $html ), 'a filter without hits yields an empty list' );
check( false !== strpos( $html, 'No references.' ), 'a filter without hits says so' );

$transients = array();
$http_calls = 0;
$http_code  = 503;
$html       = ookcite_wp_render_collection( array( 'token' => 'y5LhzzlOEYdo' ) );
check( false !== strpos( $html, 'data-ook-token="y5LhzzlOEYdo"' ), 'the browser may load the collection itself' );
$html = ookcite_wp_render_collection( array( 'token' => 'y5LhzzlOEYdo', 'tag' => 'x' ) );
check( false === strpos( $html, 'data-ook-token="y5LhzzlOEYdo"' ), 'the browser cannot apply the filters' );
check( 1 === $http_calls, 'an API that is down is asked once a minute' );

$asset = require __DIR__ . '/../blocks/collection/editor.asset.php';
$used  = (string) file_get_contents( __DIR__ . '/../blocks/collection/editor.js' );
foreach ( array( 'blocks', 'blockEditor', 'components', 'element', 'serverSideRender' ) as $module ) {
	$handle = 'wp-' . strtolower( (string) preg_replace( '/[A-Z]/', '-$0', $module ) );
	check( false !== strpos( $used, "wp.{$module}" ) && in_array( $handle, $asset['dependencies'], true ), "the block editor loads {$handle}" );
}

echo "wordpress-ookcite widget passed!\n";
