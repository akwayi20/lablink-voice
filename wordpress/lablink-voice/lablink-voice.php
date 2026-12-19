<?php
/**
 * Plugin Name:       LabLink Voice
 * Plugin URI:        https://github.com/akwayi20/lablink-voice
 * Description:       LabLink Voice front-end for WordPress: worldwide lab chat test, 100-test catalog and privacy-first booking. Backend stays on Render; Twilio voice webhook stays on the backend (WebSocket).
 * Version:           1.0.0
 * Requires at least: 6.0
 * Requires PHP:      7.4
 * Author:            Akwayi Mpah
 * License:           GPL-2.0-or-later
 * License URI:       https://www.gnu.org/licenses/gpl-2.0.html
 * Text Domain:       lablink-voice
 * Domain Path:       /languages
 *
 * Privacy: this plugin is a front-end only. Personal booking details are
 * sent server-side to the configured LabLink backend and are never stored
 * in WordPress, never logged by this plugin, and never placed in calendar
 * events. Demo mode: synthetic details only.
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

define( 'LABLINK_VOICE_VERSION', '1.0.0' );
define( 'LABLINK_VOICE_DEFAULT_API', 'https://lablink-voice.onrender.com' );

/* ---------------------------------------------------------------- settings */

function lablink_voice_defaults() {
	return array(
		'api_base'     => LABLINK_VOICE_DEFAULT_API,
		'show_demo'    => 1,
		'lab_name'     => 'LabLink laboratory',
		'lab_address'  => '',
	);
}

function lablink_voice_options() {
	$opts = get_option( 'lablink_voice_options', array() );
	return wp_parse_args( is_array( $opts ) ? $opts : array(), lablink_voice_defaults() );
}

function lablink_voice_api_base() {
	$opts = lablink_voice_options();
	$base = esc_url_raw( $opts['api_base'] );
	return $base ? untrailingslashit( $base ) : LABLINK_VOICE_DEFAULT_API;
}

add_action( 'plugins_loaded', function () {
	load_plugin_textdomain( 'lablink-voice', false, dirname( plugin_basename( __FILE__ ) ) . '/languages' );
} );

add_action( 'admin_init', function () {
	register_setting( 'lablink_voice', 'lablink_voice_options', array(
		'type'              => 'array',
		'sanitize_callback' => 'lablink_voice_sanitize_options',
		'default'           => lablink_voice_defaults(),
	) );
} );

function lablink_voice_sanitize_options( $input ) {
	$out               = lablink_voice_defaults();
	$input             = is_array( $input ) ? $input : array();
	$out['api_base']   = isset( $input['api_base'] ) ? esc_url_raw( wp_unslash( $input['api_base'] ) ) : $out['api_base'];
	if ( ! $out['api_base'] ) {
		$out['api_base'] = LABLINK_VOICE_DEFAULT_API;
	}
	$out['show_demo']   = empty( $input['show_demo'] ) ? 0 : 1;
	$out['lab_name']    = isset( $input['lab_name'] ) ? sanitize_text_field( wp_unslash( $input['lab_name'] ) ) : $out['lab_name'];
	$out['lab_address'] = isset( $input['lab_address'] ) ? sanitize_textarea_field( wp_unslash( $input['lab_address'] ) ) : '';
	return $out;
}

add_action( 'admin_menu', function () {
	add_options_page(
		__( 'LabLink Voice', 'lablink-voice' ),
		__( 'LabLink Voice', 'lablink-voice' ),
		'manage_options',
		'lablink-voice',
		'lablink_voice_settings_page'
	);
} );

function lablink_voice_settings_page() {
	if ( ! current_user_can( 'manage_options' ) ) {
		return;
	}
	$opts = lablink_voice_options();
	?>
	<div class="wrap">
		<h1><?php echo esc_html__( 'LabLink Voice', 'lablink-voice' ); ?></h1>
		<p><?php echo esc_html__( 'WordPress is the front-end only. The LabLink backend (chat, catalog, booking, Twilio voice) stays on the API server below.', 'lablink-voice' ); ?></p>
		<p><code>[lablink]</code> &middot; <code>[lablink_booking]</code> &middot; <code>[lablink_catalog]</code></p>
		<form method="post" action="options.php">
			<?php settings_fields( 'lablink_voice' ); ?>
			<table class="form-table" role="presentation">
				<tr>
					<th scope="row"><label for="ll-api"><?php echo esc_html__( 'LabLink API base URL', 'lablink-voice' ); ?></label></th>
					<td><input id="ll-api" type="url" class="regular-text" name="lablink_voice_options[api_base]" value="<?php echo esc_url( $opts['api_base'] ); ?>" required></td>
				</tr>
				<tr>
					<th scope="row"><?php echo esc_html__( 'Demo banner', 'lablink-voice' ); ?></th>
					<td><label><input type="checkbox" name="lablink_voice_options[show_demo]" value="1" <?php checked( 1, (int) $opts['show_demo'] ); ?>>
					<?php echo esc_html__( 'Show “demo — synthetic details only” warning', 'lablink-voice' ); ?></label></td>
				</tr>
				<tr>
					<th scope="row"><label for="ll-lab"><?php echo esc_html__( 'Laboratory name', 'lablink-voice' ); ?></label></th>
					<td><input id="ll-lab" type="text" class="regular-text" name="lablink_voice_options[lab_name]" value="<?php echo esc_attr( $opts['lab_name'] ); ?>"></td>
				</tr>
				<tr>
					<th scope="row"><label for="ll-addr"><?php echo esc_html__( 'Laboratory address (default)', 'lablink-voice' ); ?></label></th>
					<td><textarea id="ll-addr" class="regular-text" rows="2" name="lablink_voice_options[lab_address]"><?php echo esc_textarea( $opts['lab_address'] ); ?></textarea></td>
				</tr>
			</table>
			<?php submit_button(); ?>
		</form>
	</div>
	<?php
}

/* ------------------------------------------------------------ REST proxy */
/*
 * Browser -> WP REST (nonce + rate limit) -> LabLink backend (server-side).
 * PII is forwarded only to the configured backend, never stored or logged here.
 */

function lablink_voice_rate_limit( $bucket, $max_per_hour ) {
	$ip  = isset( $_SERVER['REMOTE_ADDR'] ) ? sanitize_text_field( wp_unslash( $_SERVER['REMOTE_ADDR'] ) ) : 'unknown';
	$key = 'll_rl_' . $bucket . '_' . md5( $ip );
	$n   = (int) get_transient( $key );
	if ( $n >= $max_per_hour ) {
		return new WP_Error( 'lablink_rate_limited', __( 'Too many requests. Please wait and try again.', 'lablink-voice' ), array( 'status' => 429 ) );
	}
	set_transient( $key, $n + 1, HOUR_IN_SECONDS );
	return true;
}

function lablink_voice_check_nonce( WP_REST_Request $request ) {
	$nonce = $request->get_header( 'X-WP-Nonce' );
	if ( ! $nonce || ! wp_verify_nonce( $nonce, 'wp_rest' ) ) {
		return new WP_Error( 'lablink_bad_nonce', __( 'Session expired. Reload the page.', 'lablink-voice' ), array( 'status' => 403 ) );
	}
	return true;
}

function lablink_voice_backend( $method, $path, $body = null ) {
	$args = array(
		'method'  => $method,
		'timeout' => 60, // free-tier backend may cold-start
		'headers' => array( 'Content-Type' => 'application/json' ),
	);
	if ( null !== $body ) {
		$args['body'] = wp_json_encode( $body );
	}
	$res = wp_remote_request( lablink_voice_api_base() . $path, $args );
	if ( is_wp_error( $res ) ) {
		return new WP_Error( 'lablink_backend', __( 'LabLink server unreachable. Please retry in a minute.', 'lablink-voice' ), array( 'status' => 502 ) );
	}
	$code = (int) wp_remote_retrieve_response_code( $res );
	$data = json_decode( wp_remote_retrieve_body( $res ), true );
	if ( ! is_array( $data ) ) {
		$data = array( 'error' => __( 'Unexpected response from LabLink server.', 'lablink-voice' ) );
	}
	// Make relative ICS links absolute against the backend.
	if ( ! empty( $data['ics_url'] ) && 0 === strpos( $data['ics_url'], '/' ) ) {
		$data['ics_url'] = lablink_voice_api_base() . $data['ics_url'];
	}
	return new WP_REST_Response( $data, $code ? $code : 200 );
}

add_action( 'rest_api_init', function () {
	$ns = 'lablink/v1';

	register_rest_route( $ns, '/worldwide', array(
		'methods'             => 'GET',
		'permission_callback' => '__return_true',
		'callback'            => function () {
			$cached = get_transient( 'll_worldwide' );
			if ( is_array( $cached ) ) {
				return new WP_REST_Response( $cached, 200 );
			}
			$res = lablink_voice_backend( 'GET', '/api/worldwide' );
			if ( $res instanceof WP_REST_Response && 200 === $res->get_status() ) {
				set_transient( 'll_worldwide', $res->get_data(), HOUR_IN_SECONDS );
			}
			return $res;
		},
	) );

	register_rest_route( $ns, '/catalog', array(
		'methods'             => 'GET',
		'permission_callback' => '__return_true',
		'callback'            => function () {
			$cached = get_transient( 'll_catalog' );
			if ( is_array( $cached ) ) {
				return new WP_REST_Response( $cached, 200 );
			}
			$res = lablink_voice_backend( 'GET', '/api/catalog' );
			if ( $res instanceof WP_REST_Response && 200 === $res->get_status() ) {
				set_transient( 'll_catalog', $res->get_data(), HOUR_IN_SECONDS );
			}
			return $res;
		},
	) );

	register_rest_route( $ns, '/booking-config', array(
		'methods'             => 'GET',
		'permission_callback' => '__return_true',
		'callback'            => function () {
			return lablink_voice_backend( 'GET', '/api/booking-config' );
		},
	) );

	register_rest_route( $ns, '/simulate', array(
		'methods'             => 'POST',
		'permission_callback' => '__return_true',
		'callback'            => function ( WP_REST_Request $request ) {
			$ok = lablink_voice_check_nonce( $request );
			if ( is_wp_error( $ok ) ) {
				return $ok;
			}
			$ok = lablink_voice_rate_limit( 'sim', 120 );
			if ( is_wp_error( $ok ) ) {
				return $ok;
			}
			$p = $request->get_json_params();
			$p = is_array( $p ) ? $p : array();
			return lablink_voice_backend( 'POST', '/simulate', array(
				'session_id' => isset( $p['session_id'] ) ? sanitize_text_field( $p['session_id'] ) : 'wp',
				'text'       => isset( $p['text'] ) ? sanitize_textarea_field( $p['text'] ) : '',
				'country'    => isset( $p['country'] ) ? sanitize_text_field( $p['country'] ) : '',
				'lang'       => isset( $p['lang'] ) ? sanitize_text_field( $p['lang'] ) : '',
			) );
		},
	) );

	register_rest_route( $ns, '/bookings', array(
		'methods'             => 'POST',
		'permission_callback' => '__return_true',
		'callback'            => function ( WP_REST_Request $request ) {
			$ok = lablink_voice_check_nonce( $request );
			if ( is_wp_error( $ok ) ) {
				return $ok;
			}
			$ok = lablink_voice_rate_limit( 'book', 20 );
			if ( is_wp_error( $ok ) ) {
				return $ok;
			}
			$p = $request->get_json_params();
			$p = is_array( $p ) ? $p : array();
			// Whitelist + sanitize. Forwarded to backend only; never stored/logged here.
			return lablink_voice_backend( 'POST', '/api/bookings', array(
				'full_name'     => isset( $p['full_name'] ) ? sanitize_text_field( $p['full_name'] ) : '',
				'phone'         => isset( $p['phone'] ) ? sanitize_text_field( $p['phone'] ) : '',
				'email'         => isset( $p['email'] ) ? sanitize_email( $p['email'] ) : '',
				'test_id'       => isset( $p['test_id'] ) ? sanitize_key( $p['test_id'] ) : '',
				'datetime'      => isset( $p['datetime'] ) ? sanitize_text_field( $p['datetime'] ) : '',
				'location_type' => isset( $p['location_type'] ) && 'home' === $p['location_type'] ? 'home' : 'lab',
				'address'       => isset( $p['address'] ) ? sanitize_textarea_field( $p['address'] ) : '',
				'lab_address'   => isset( $p['lab_address'] ) ? sanitize_textarea_field( $p['lab_address'] ) : '',
				'country'       => isset( $p['country'] ) ? sanitize_text_field( $p['country'] ) : '',
				'consent'       => ! empty( $p['consent'] ),
			) );
		},
	) );

	register_rest_route( $ns, '/bookings/delete', array(
		'methods'             => 'POST',
		'permission_callback' => '__return_true',
		'callback'            => function ( WP_REST_Request $request ) {
			$ok = lablink_voice_check_nonce( $request );
			if ( is_wp_error( $ok ) ) {
				return $ok;
			}
			$ok = lablink_voice_rate_limit( 'del', 20 );
			if ( is_wp_error( $ok ) ) {
				return $ok;
			}
			$p = $request->get_json_params();
			$p = is_array( $p ) ? $p : array();
			return lablink_voice_backend( 'POST', '/api/bookings/delete', array(
				'ref'  => isset( $p['ref'] ) ? sanitize_text_field( $p['ref'] ) : '',
				'code' => isset( $p['code'] ) ? sanitize_text_field( $p['code'] ) : '',
			) );
		},
	) );
} );

/* -------------------------------------------------------------- shortcodes */

function lablink_voice_enqueue() {
	wp_enqueue_style( 'lablink-voice', plugins_url( 'assets/lablink.css', __FILE__ ), array(), LABLINK_VOICE_VERSION );
	wp_enqueue_script( 'lablink-voice', plugins_url( 'assets/lablink.js', __FILE__ ), array(), LABLINK_VOICE_VERSION, true );
	$opts = lablink_voice_options();
	wp_localize_script( 'lablink-voice', 'LabLinkWP', array(
		'rest'       => esc_url_raw( rest_url( 'lablink/v1' ) ),
		'nonce'      => wp_create_nonce( 'wp_rest' ),
		'labName'    => $opts['lab_name'],
		'labAddress' => $opts['lab_address'],
		'showDemo'   => (int) $opts['show_demo'],
	) );
}

function lablink_voice_render( $mode ) {
	lablink_voice_enqueue();
	$opts = lablink_voice_options();
	$uid  = 'll-' . wp_unique_id();
	ob_start();
	?>
	<div class="lablink-widget" id="<?php echo esc_attr( $uid ); ?>" data-mode="<?php echo esc_attr( $mode ); ?>">
		<div class="ll-head">
			<strong>LabLink Voice</strong>
			<span><?php echo esc_html__( 'AI laboratory assistant — results status, test preparation, booking. Never diagnosis, never result values.', 'lablink-voice' ); ?></span>
		</div>
		<?php if ( ! empty( $opts['show_demo'] ) ) : ?>
			<p class="ll-demo" role="note"><?php echo esc_html__( 'Demo: synthetic details only — do not enter real patient details. / Démo : données fictives uniquement.', 'lablink-voice' ); ?></p>
		<?php endif; ?>

		<div class="ll-pickers">
			<label><?php echo esc_html__( 'Country / Pays', 'lablink-voice' ); ?>
				<select class="ll-country" aria-label="<?php echo esc_attr__( 'Country', 'lablink-voice' ); ?>"></select></label>
			<label><?php echo esc_html__( 'Language / Langue', 'lablink-voice' ); ?>
				<select class="ll-language" aria-label="<?php echo esc_attr__( 'Language', 'lablink-voice' ); ?>"></select></label>
		</div>

		<?php if ( 'full' === $mode ) : ?>
		<div class="ll-tabs" role="tablist">
			<button type="button" class="ll-tab is-active" data-tab="chat" role="tab"><?php echo esc_html__( 'Chat test', 'lablink-voice' ); ?></button>
			<button type="button" class="ll-tab" data-tab="catalog" role="tab"><?php echo esc_html__( 'Lab tests', 'lablink-voice' ); ?></button>
			<button type="button" class="ll-tab" data-tab="booking" role="tab"><?php echo esc_html__( 'Booking', 'lablink-voice' ); ?></button>
		</div>
		<?php endif; ?>

		<?php if ( 'full' === $mode ) : ?>
		<section class="ll-panel" data-panel="chat">
			<div class="ll-transcript" aria-live="polite"></div>
			<p class="ll-status"><?php echo esc_html__( 'Tap Start call, then talk or type. / Appuyez sur Start call, puis parlez ou écrivez.', 'lablink-voice' ); ?></p>
			<div class="ll-chips">
				<button type="button" data-send="results|LAB123">Results LAB123</button>
				<button type="button" data-send="results|LAB456">LAB456</button>
				<button type="button" data-send="results|LAB789">LAB789</button>
				<button type="button" data-send="How do I prepare for HbA1c?">HbA1c prep</button>
				<button type="button" data-send="Is it positive?">Is it positive?</button>
			</div>
			<div class="ll-row">
				<button type="button" class="ll-start"><?php echo esc_html__( 'Start call', 'lablink-voice' ); ?></button>
				<button type="button" class="ll-mic" aria-label="<?php echo esc_attr__( 'Speak', 'lablink-voice' ); ?>">&#127908;</button>
				<input type="text" class="ll-text" placeholder="<?php echo esc_attr__( 'Type here…', 'lablink-voice' ); ?>" aria-label="<?php echo esc_attr__( 'Message', 'lablink-voice' ); ?>">
				<button type="button" class="ll-send"><?php echo esc_html__( 'Send', 'lablink-voice' ); ?></button>
			</div>
		</section>
		<?php endif; ?>

		<?php if ( 'full' === $mode || 'catalog' === $mode ) : ?>
		<section class="ll-panel" data-panel="catalog" <?php echo 'full' === $mode ? 'hidden' : ''; ?>>
			<label><?php echo esc_html__( 'Search 100 lab tests / Rechercher un examen', 'lablink-voice' ); ?>
				<input type="search" class="ll-cat-search" placeholder="HbA1c, VIH, PSA, malaria…"></label>
			<div class="ll-catalog" aria-live="polite"></div>
		</section>
		<?php endif; ?>

		<?php if ( 'full' === $mode || 'booking' === $mode ) : ?>
		<section class="ll-panel" data-panel="booking" <?php echo 'full' === $mode ? 'hidden' : ''; ?>>
			<form class="ll-booking" novalidate>
				<label><?php echo esc_html__( 'Full name / Nom complet', 'lablink-voice' ); ?> *
					<input type="text" name="full_name" autocomplete="name" required></label>
				<label><?php echo esc_html__( 'Phone (international) / Téléphone', 'lablink-voice' ); ?> *
					<input type="tel" name="phone" autocomplete="tel" placeholder="+2376XXXXXXXX" required></label>
				<label><?php echo esc_html__( 'Email (optional)', 'lablink-voice' ); ?>
					<input type="email" name="email" autocomplete="email"></label>
				<label><?php echo esc_html__( 'Lab test / Examen', 'lablink-voice' ); ?> *
					<select name="test_id" class="ll-test-select" required></select></label>
				<label><?php echo esc_html__( 'Date and time / Date et heure', 'lablink-voice' ); ?> *
					<input type="datetime-local" name="datetime" required></label>
				<label><?php echo esc_html__( 'Place / Lieu', 'lablink-voice' ); ?>
					<select name="location_type">
						<option value="lab"><?php echo esc_html__( 'At the laboratory', 'lablink-voice' ); ?></option>
						<option value="home"><?php echo esc_html__( 'Home collection', 'lablink-voice' ); ?></option>
					</select></label>
				<label><span class="ll-addr-label"><?php echo esc_html__( 'Laboratory address / Adresse du laboratoire', 'lablink-voice' ); ?></span>
					<textarea name="address" rows="2"><?php echo esc_textarea( $opts['lab_address'] ); ?></textarea></label>
				<label class="ll-consent">
					<input type="checkbox" name="consent" required>
					<span><?php echo esc_html__( 'I consent to my name, phone and address being used only to arrange this booking. No diagnosis or result values are collected. Calendar events contain no personal details.', 'lablink-voice' ); ?></span>
				</label>
				<button type="submit" class="ll-book-submit"><?php echo esc_html__( 'Book / Réserver', 'lablink-voice' ); ?></button>
				<div class="ll-book-result" aria-live="polite"></div>
			</form>
			<hr>
			<form class="ll-delete" novalidate>
				<strong><?php echo esc_html__( 'Delete my booking / Supprimer ma réservation', 'lablink-voice' ); ?></strong>
				<label><?php echo esc_html__( 'Reference', 'lablink-voice' ); ?>
					<input type="text" name="ref" placeholder="LL-XXXXXX"></label>
				<label><?php echo esc_html__( 'Verification code', 'lablink-voice' ); ?>
					<input type="text" name="code" inputmode="numeric"></label>
				<button type="submit"><?php echo esc_html__( 'Delete my details', 'lablink-voice' ); ?></button>
				<p class="ll-del-result" aria-live="polite"></p>
			</form>
			<p class="ll-privacy"><?php echo esc_html__( 'Privacy: minimum details, explicit consent, encrypted on the LabLink backend, auto-expire in demo mode, deletion above. WordPress stores none of it.', 'lablink-voice' ); ?></p>
		</section>
		<?php endif; ?>
	</div>
	<?php
	return ob_get_clean();
}

add_shortcode( 'lablink', function () {
	return lablink_voice_render( 'full' );
} );
add_shortcode( 'lablink_booking', function () {
	return lablink_voice_render( 'booking' );
} );
add_shortcode( 'lablink_catalog', function () {
	return lablink_voice_render( 'catalog' );
} );
