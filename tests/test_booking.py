import json, os, sys, time, unittest
from datetime import datetime, timedelta, timezone
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import booking
from booking import BookingStore, encrypt_pii, decrypt_pii, mask_name, mask_phone

def payload(**over):
    when = (datetime.now(timezone.utc) + timedelta(days=2)).strftime("%Y-%m-%dT%H:%M")
    base = {"full_name": "Test Client", "phone": "+237600000000", "email": "",
            "test_id": "cbc", "datetime": when, "location_type": "lab",
            "lab_address": "LabLink laboratory, Douala", "country": "CM",
            "consent": True}
    base.update(over)
    return base

class Booking(unittest.TestCase):
    def test_create_ok_reference_and_code(self):
        r = BookingStore().create(payload())
        assert r["ref"].startswith("LL-") and len(r["verification_code"]) == 6
        assert "Test Client" not in json.dumps(r)
        assert "+237600000000" not in json.dumps(r)

    def test_consent_required(self):
        with self.assertRaises(ValueError):
            BookingStore().create(payload(consent=False))

    def test_validation_phone_test_datetime(self):
        for bad in ({"phone": "600000000"}, {"test_id": "nope"},
                    {"datetime": "2020-01-01T09:00"}, {"full_name": "X"},
                    {"email": "not-an-email"}):
            with self.assertRaises(ValueError):
                BookingStore().create(payload(**bad))

    def test_home_requires_address_lab_does_not_store_it(self):
        with self.assertRaises(ValueError):
            BookingStore().create(payload(location_type="home", address=""))
        store = BookingStore()
        r = store.create(payload(location_type="home",
                                 address="Secret Street 12, Douala"))
        rec = store.get(r["ref"])
        assert "Secret Street" not in json.dumps(rec)  # encrypted at rest
        assert "Secret Street" not in booking.make_ics(rec)
        assert "Secret" not in booking.google_calendar_url(rec)

    def test_pii_encrypted_at_rest_and_roundtrip(self):
        store = BookingStore()
        r = store.create(payload())
        rec = store.get(r["ref"])
        assert "Test Client" not in rec["pii_encrypted"]
        assert "600000000" not in rec["pii_encrypted"]
        assert json.loads(decrypt_pii(rec["pii_encrypted"]))["full_name"] == "Test Client"
        assert decrypt_pii(encrypt_pii("hello")) == "hello"
        with self.assertRaises(Exception):
            decrypt_pii(encrypt_pii("hello")[:-4] + "AAAA")

    def test_masking(self):
        assert mask_name("Test Client") == "T*** C***"
        assert mask_phone("+237600000000") == "+237*****00"

    def test_admin_list_masked(self):
        store = BookingStore(); store.create(payload())
        row = store.admin_list()[0]
        assert row["client"] == "T*** C***" and "600000000" not in json.dumps(row)

    def test_delete_flow_wrong_then_right_code(self):
        store = BookingStore(); r = store.create(payload())
        assert store.delete(r["ref"], "000000") is False or r["verification_code"] == "000000"
        assert store.delete(r["ref"], r["verification_code"]) is True
        assert store.get(r["ref"]) is None
        assert store.delete(r["ref"], r["verification_code"]) is False

    def test_ics_and_google_link_no_pii(self):
        store = BookingStore(); r = store.create(payload())
        rec = store.get(r["ref"])
        ics, url = booking.make_ics(rec), booking.google_calendar_url(rec)
        for blob in (ics, url):
            assert "Test" not in blob and "600000000" not in blob
            assert r["ref"] in blob
        assert "BEGIN:VEVENT" in ics and "calendar.google.com" in url
        assert rec["category"] in ics  # category only, not specific test name
        assert "Full blood count" not in ics

    def test_confirmation_minimal(self):
        r = BookingStore().create(payload())
        assert r["ref"] in r["confirmation_message"]
        assert "Test Client" not in r["confirmation_message"]
        assert r["ref"] in r["reminder_message"]

    def test_demo_expiry_24h(self):
        store = BookingStore(); r = store.create(payload())
        assert booking.demo_mode() is True  # no LABLINK_PII_KEY in tests
        rec = store.get(r["ref"]); rec["created"] = time.time() - 25 * 3600
        assert store.purge_expired() == 1 and store.get(r["ref"]) is None

    def test_audit_no_pii(self):
        store = BookingStore(); r = store.create(payload())
        store.delete(r["ref"], r["verification_code"])
        assert "Test" not in json.dumps(store.audit)
        assert [a["event"] for a in store.audit] == ["booking_created", "booking_deleted"]

    def test_config_demo_banner(self):
        cfg = booking.booking_config()
        assert cfg["demo_mode"] is True and "real patient" in cfg["notice"]

    def test_voice_booking_directs_to_form(self):
        from lablink_core import Session
        s = Session(); s.handle("hi"); s.handle("book a collection")
        s.handle("blood test"); reply, _ = s.handle("tomorrow morning")
        assert "secure booking form" in reply and "never speak" in reply

if __name__ == "__main__":
    unittest.main()
