<?php
/**
 * Uninstall: remove plugin options and transients only.
 * Booking/personal data is never stored in WordPress, so there is
 * nothing else to delete here.
 */
if ( ! defined( 'WP_UNINSTALL_PLUGIN' ) ) {
	exit;
}
delete_option( 'lablink_voice_options' );
delete_transient( 'll_worldwide' );
delete_transient( 'll_catalog' );
