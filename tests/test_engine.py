import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adb_engine import AdbEngine
from classifier import BloatDB, classify, default_db_dir
from models import AppItem

PM_LIST = """package:/system/app/Settings/Settings.apk=com.android.settings
package:/product/app/YouTube/YouTube.apk=com.google.android.youtube
package:/data/app/com.spotify.music-abc/base.apk=com.spotify.music
package:/system_ext/app/MiuiSystemAd/MiuiSystemAd.apk=com.miui.systemAdSolution
"""

DU = """120\t/system/app/Settings/Settings.apk
150000\t/product/app/YouTube/YouTube.apk
12\t/system_ext/app/MiuiSystemAd/MiuiSystemAd.apk
"""

DUMPSYS = """
  Package [com.android.settings] (abc123):
    codePath=/system/app/Settings
    installerPackageName=com.miui.packageinstaller
    firstInstallTime=2024-01-01 00:00:00
    lastUpdateTime=2024-06-01 00:00:00
    flags=[ SYSTEM ]
  Package [com.miui.systemAdSolution] (def456):
    codePath=/system_ext/app/MiuiSystemAd
    installerPackageName=null
    firstInstallTime=2024-01-01 00:00:00
    lastUpdateTime=2024-01-01 00:00:00
    flags=[ SYSTEM ]
"""


class ParseTests(unittest.TestCase):
    def test_pm_list(self):
        got = AdbEngine.parse_pm_list(PM_LIST)
        self.assertEqual(len(got), 4)
        self.assertEqual(got[0], ("com.android.settings", "/system/app/Settings/Settings.apk"))

    def test_du(self):
        sizes = AdbEngine.parse_du(DU)
        self.assertEqual(sizes["/system/app/Settings/Settings.apk"], 120)

    def test_dumpsys(self):
        d = AdbEngine.parse_dumpsys_packages(DUMPSYS)
        self.assertTrue(d["com.android.settings"]["system"])
        self.assertEqual(d["com.miui.systemAdSolution"]["code_path"], "/system_ext/app/MiuiSystemAd")


class ClassifyTests(unittest.TestCase):
    def setUp(self):
        self.db = BloatDB(default_db_dir())

    def test_essential_keep(self):
        app = AppItem(package="com.android.settings", system=True)
        classify(app, self.db, "xiaomi")
        self.assertEqual(app.category, "keep")

    def test_db_safe_wins(self):
        app = AppItem(package="com.miui.systemAdSolution", system=True)
        classify(app, self.db, "xiaomi")
        self.assertEqual(app.category, "safe")

    def test_user_app_keep(self):
        app = AppItem(package="com.spotify.music", system=False)
        classify(app, self.db, "xiaomi")
        self.assertEqual(app.category, "keep")

    def test_unknown_system_careful(self):
        app = AppItem(package="com.someoem.unknownthing", system=True)
        classify(app, self.db, "xiaomi")
        self.assertEqual(app.category, "careful")


class ClassifySampleTests(unittest.TestCase):
    """A representative mixed package list classifies into all three tags."""

    SAMPLE = [
        ("com.xiaomi.gamecenter", True), ("com.miui.systemAdSolution", True),
        ("com.android.settings", True), ("com.google.android.gms", True),
        ("com.whatsapp", False), ("com.android.chrome", True),
        ("com.xiaomi.smarthome", True), ("com.android.egg", True),
    ]

    def test_mixed_list_classifies(self):
        db = BloatDB(default_db_dir())
        apps = []
        for pkg, system in self.SAMPLE:
            a = AppItem(package=pkg, system=system, size_kb=100 * 1024)
            classify(a, db, "xiaomi")
            apps.append(a)
        self.assertTrue(any(a.category == "safe" for a in apps))
        self.assertTrue(any(a.category == "keep" for a in apps))
        self.assertTrue(any(a.category == "careful" for a in apps))
        waste_kb = sum(a.size_kb for a in apps if a.category in ("safe", "careful"))
        self.assertGreater(waste_kb, 0)


class WirelessTests(unittest.TestCase):
    def test_valid_ipv4(self):
        self.assertTrue(AdbEngine.valid_ipv4("192.168.1.100"))
        self.assertFalse(AdbEngine.valid_ipv4("192.168.1"))
        self.assertFalse(AdbEngine.valid_ipv4("not-an-ip"))
        self.assertFalse(AdbEngine.valid_ipv4(""))

    def test_choose_prefers_wifi_then_real_over_emulator(self):
        self.assertEqual(AdbEngine.choose_device(["emulator-5554", "192.168.1.5:5555"]), "192.168.1.5:5555")
        self.assertEqual(AdbEngine.choose_device(["emulator-5554", "R5CR123"]), "R5CR123")
        self.assertEqual(AdbEngine.choose_device(["emulator-5554"]), "emulator-5554")

    def test_split_hostport(self):
        self.assertEqual(AdbEngine.split_hostport("192.168.1.100:44553"), ("192.168.1.100", 44553))
        self.assertEqual(AdbEngine.split_hostport("192.168.1.100"), ("192.168.1.100", None))
        self.assertIsNone(AdbEngine.split_hostport("1962.168.18.54:37123"))
        self.assertIsNone(AdbEngine.split_hostport("192.168.1.100:99999"))
        self.assertIsNone(AdbEngine.split_hostport("hello"))

    def test_pair_connect_output_parsing(self):
        self.assertTrue(AdbEngine.pair_ok("Successfully paired to 192.168.1.5:37123"))
        self.assertFalse(AdbEngine.pair_ok("failed to pair: cannot connect"))
        self.assertTrue(AdbEngine.connect_ok("connected to 192.168.1.5:5555"))
        self.assertTrue(AdbEngine.connect_ok("already connected to 192.168.1.5:5555"))
        self.assertFalse(AdbEngine.connect_ok("cannot connect to 192.168.1.5:5555"))


class QrPairTests(unittest.TestCase):
    def test_parse_wifi_qr(self):
        f = AdbEngine.parse_wifi_qr("WIFI:T:WPA;S:adb-ABC123;P:secret99;;")
        self.assertEqual(f.get("S"), "adb-ABC123")
        self.assertEqual(f.get("P"), "secret99")
        self.assertEqual(AdbEngine.parse_wifi_qr("not-a-wifi-qr"), {})

    def test_parse_adb_mdns(self):
        sample = (
            "adb-ABC123 _adb-tls-pairing._tcp 192.168.1.100:37123\n"
            "adb-XYZ _adb-tls-connect._tcp 192.168.1.100:44553\n"
            "some-other-service _http._tcp 192.168.1.100:80\n"
        )
        got = AdbEngine.parse_adb_mdns(sample)
        self.assertEqual(len(got), 2)
        self.assertEqual(got[0]["kind"], "pairing")
        self.assertEqual(got[0]["port"], 37123)
        self.assertEqual(got[1]["kind"], "connect")

    def test_decode_qr_image(self):
        try:
            import qrcode
        except ImportError:
            self.skipTest("qrcode lib not installed")
        import tempfile
        from qr_pair import decode_qr_image
        payload = "WIFI:T:WPA;S:adb-TEST1;P:pass1234;;"
        img = qrcode.make(payload)
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "qr.png")
            img.save(path)
            self.assertEqual(decode_qr_image(path), payload)


class QrGenerateTests(unittest.TestCase):
    def test_generate_payload_roundtrip(self):
        payload, service, password = AdbEngine.generate_qr_payload()
        self.assertTrue(payload.startswith("WIFI:T:ADB;S:studio-"))
        fields = AdbEngine.parse_wifi_qr(payload)
        self.assertEqual(fields["S"], service)
        self.assertEqual(fields["P"], password)
        self.assertEqual(len(password), 16)

    def test_payload_png_decodes_back(self):
        from qr_pair import decode_pil_image, payload_to_png
        from PIL import Image
        import io
        payload, _s, _p = AdbEngine.generate_qr_payload()
        png = payload_to_png(payload)
        img = Image.open(io.BytesIO(png))
        self.assertEqual(decode_pil_image(img), payload)

    def test_pair_with_generated_qr_flow(self):
        eng = AdbEngine.__new__(AdbEngine)
        payload, service, password = AdbEngine.generate_qr_payload()
        calls = {"mdns": 0, "pair": None, "connect": None}

        def fake_mdns():
            calls["mdns"] += 1
            if calls["mdns"] == 1:
                return ([{"name": service, "kind": "pairing", "ip": "192.168.1.9", "port": 37123}], "")
            return ([{"name": service, "kind": "connect", "ip": "192.168.1.9", "port": 44553}], "")

        eng.mdns_services = fake_mdns
        eng.pair = lambda ip, port, pw: (calls.__setitem__("pair", (ip, port, pw)), (True, "ok"))[1]
        eng.connect = lambda ip, port: (calls.__setitem__("connect", (ip, port)), (True, "ok"))[1]
        connected, msg = eng.pair_with_generated_qr(payload)
        self.assertTrue(connected)
        self.assertEqual(calls["pair"], ("192.168.1.9", 37123, password))
        self.assertEqual(calls["connect"], ("192.168.1.9", 44553))


    def test_generated_qr_connects_via_sole_connect_service(self):
        eng = AdbEngine.__new__(AdbEngine)
        payload, service, password = AdbEngine.generate_qr_payload()
        calls = {"mdns": 0}

        def fake_mdns():
            calls["mdns"] += 1
            if calls["mdns"] == 1:
                return ([{"name": service, "kind": "pairing", "ip": "192.168.1.9", "port": 37123}], "")
            # different instance name and hostname-style ip: sole connect service must still win
            return ([{"name": "adb-R5CR123", "kind": "connect", "ip": "android-abc.local", "port": 44553}], "")

        eng.mdns_services = fake_mdns
        eng.pair = lambda ip, port, pw: (True, "ok")
        seen = {}
        eng.connect = lambda ip, port: (seen.__setitem__("addr", (ip, port)), (True, "ok"))[1]
        connected, _msg = eng.pair_with_generated_qr(payload)
        self.assertTrue(connected)
        self.assertEqual(seen["addr"], ("android-abc.local", 44553))


    def test_discover_and_connect_finds_mdns_service(self):
        # A saved (possibly stale) address may be tried first; only the real
        # mDNS address connects here, and discover must still find it.
        eng = AdbEngine.__new__(AdbEngine)
        eng.mdns_services = lambda: ([{"name": "adb-X", "kind": "connect",
                                       "ip": "192.168.1.9", "port": 44553}], "")
        eng._unicast_discover = lambda ip: []
        eng.scan_and_connect = lambda ip, on_log=None, should_cancel=lambda: False: (False, "")
        eng.connect = lambda ip, port: ((True, "ok") if (ip, port) == ("192.168.1.9", 44553)
                                        else (False, "no route"))
        ok, addr = eng.discover_and_connect()
        self.assertTrue(ok)
        self.assertEqual(addr, "192.168.1.9:44553")


    def test_parse_mdns_response(self):
        import struct

        def qname(name):
            out = b""
            for part in name.rstrip(".").split("."):
                out += bytes([len(part)]) + part.encode()
            return out + b"\x00"

        svc = "_adb-tls-connect._tcp.local"
        inst = "adb-R5CR123._adb-tls-connect._tcp.local"
        host = "android-abcd.local"
        answers = b""
        answers += qname(svc) + struct.pack(">HHIH", 12, 0x8400, 120, len(qname(inst))) + qname(inst)
        srv_rdata = struct.pack(">HHH", 0, 0, 44553) + qname(host)
        answers += qname(inst) + struct.pack(">HHIH", 33, 0x8400, 120, len(srv_rdata)) + srv_rdata
        ip = bytes([192, 168, 1, 100])
        answers += qname(host) + struct.pack(">HHIH", 1, 0x8400, 120, 4) + ip
        packet = struct.pack(">HHHHHH", 0, 0x8400, 0, 3, 0, 0) + answers
        got = AdbEngine.parse_mdns_response(packet)
        self.assertEqual(got, [{"name": "adb-R5CR123", "kind": "connect",
                                "ip": "192.168.1.100", "port": 44553}])

    def test_find_open_ports_fake_connector(self):
        open_set = {44553, 8022}

        def fake(ip, port, timeout):
            return port in open_set

        got = AdbEngine.find_open_ports("192.168.1.9", connector=fake, first=8000, last=46000)
        self.assertEqual(got, [8022, 44553])

    def test_generated_qr_connects_via_port_scan_when_mdns_silent(self):
        eng = AdbEngine.__new__(AdbEngine)
        payload, service, password = AdbEngine.generate_qr_payload()
        calls = {"mdns": 0}

        def fake_mdns():
            calls["mdns"] += 1
            if calls["mdns"] == 1:
                return ([{"name": service, "kind": "pairing", "ip": "192.168.1.9", "port": 37123}], "")
            return ([], "")  # mDNS never advertises the connect service

        eng.mdns_services = fake_mdns
        eng._unicast_discover = lambda ip: []
        eng.pair = lambda ip, port, pw: (True, "ok")
        eng.connect = lambda ip, port: (True, "ok")
        eng.scan_and_connect = lambda ip, on_log=None, should_cancel=lambda: False: (True, f"{ip}:44553")
        connected, msg = eng.pair_with_generated_qr(payload, scan_after_s=0)
        self.assertTrue(connected)
        self.assertIn("44553", msg)


class ProtectionTests(unittest.TestCase):
    def test_popular_apps_detected(self):
        self.assertTrue(AppItem.is_popular("com.whatsapp"))
        self.assertTrue(AppItem.is_popular("com.facebook.katana"))
        self.assertTrue(AppItem.is_popular("org.telegram.messenger"))
        self.assertFalse(AppItem.is_popular("com.samsung.android.gameoptimizer"))

    def test_popular_pretty_labels(self):
        self.assertEqual(AppItem(package="com.whatsapp").pretty_label(), "WhatsApp")
        self.assertEqual(AppItem(package="com.facebook.katana").pretty_label(), "Facebook")
        self.assertEqual(AppItem(package="com.instagram.android").pretty_label(), "Instagram")

    def test_essential_locked_user_keep_not_locked(self):
        db = BloatDB(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bloatdb"))
        ess = AppItem(package="com.android.settings", system=True)
        classify(ess, db, "generic")
        self.assertEqual(ess.category, "keep")
        self.assertTrue(ess.locked)
        user = AppItem(package="com.whatsapp", system=False)
        classify(user, db, "samsung")
        self.assertEqual(user.category, "keep")
        self.assertFalse(user.locked)  # manually tickable, never auto-selected
        user.protected = True
        self.assertTrue(user.locked)  # protection locks it fully

    def test_db_keep_entry_locked(self):
        db = BloatDB(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bloatdb"))
        unsafe = next((e for e in db.uad if e.get("category") == "keep"), None)
        self.assertIsNotNone(unsafe)
        app = AppItem(package=unsafe["package"], system=True)
        classify(app, db, "generic")
        self.assertEqual(app.category, "keep")
        self.assertTrue(app.locked)

    def test_hardware_carrier_packages_hard_locked(self):
        db = BloatDB(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bloatdb"))
        for pkg in ("com.qualcomm.location", "com.qti.qcc", "com.qualcomm.qcrilmsgtunnel",
                    "com.mediatek.ims", "com.mediatek.engineermode",
                    "com.android.carrierconfig", "com.android.ons"):
            app = AppItem(package=pkg, system=True)
            classify(app, db, "generic")
            self.assertEqual(app.category, "keep", pkg)
            self.assertTrue(app.locked, pkg)

    def test_brand_autodetect_keys(self):
        # Auto-detection: device brand/model text -> its package-list file.
        self.assertEqual(BloatDB.brand_key("samsung", "SM-T220"), "samsung")
        self.assertEqual(BloatDB.brand_key("Xiaomi", "Redmi Note 13"), "xiaomi")
        self.assertEqual(BloatDB.brand_key("OPPO", "CPH2483"), "oppo")
        self.assertEqual(BloatDB.brand_key("motorola", "moto g84"), "motorola")
        self.assertEqual(BloatDB.brand_key("HUAWEI", "ELS-NX9"), "huawei")
        self.assertEqual(BloatDB.brand_key("asus", "ASUS_Z01QD"), "asus")
        self.assertEqual(BloatDB.brand_key("Sony", "XQ-DE72"), "sony")
        self.assertEqual(BloatDB.brand_key("TCL", "T776B"), "tcl")
        self.assertEqual(BloatDB.brand_key("Amazon", "AFTKA"), "amazon")
        db = BloatDB(default_db_dir())
        self.assertGreater(len(db.brands.get("samsung", [])), 0)
        self.assertGreater(len(db.brands.get("motorola", [])), 0)
        self.assertGreater(len(db.brands.get("amazon", [])), 0)

    def test_protected_list_overrides_safe_db_tags(self):
        # Packages on the protected list stay KEEP+locked even when a database
        # calls them safe/careful (webview, vending store, partnerbookmarks...).
        db = BloatDB(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bloatdb"))
        for pkg in ("com.google.android.webview", "com.android.vending",
                    "com.android.providers.partnerbookmarks", "com.samsung.android.honeyboard",
                    "com.samsung.android.samsungpass", "com.samsung.android.easysetup",
                    "com.sec.android.rilservicemodeapp", "com.amazon.tv.launcher",
                    "com.amazon.venezia", "com.amazon.tv.livetv", "com.amazon.tv.matter",
                    "com.qti.telephonyservice", "com.android.hotspot2.osulogin"):
            app = AppItem(package=pkg, system=True)
            classify(app, db, "samsung")
            self.assertEqual(app.category, "keep", pkg)
            self.assertTrue(app.locked, pkg)

    def test_protected_storage_roundtrip_and_seed_once(self):
        import tempfile
        from storage import Store
        with tempfile.TemporaryDirectory() as td:
            st = Store(os.path.join(td, "t.db"))
            self.assertTrue(st.seed_popular_once(["com.whatsapp", "com.facebook.katana"]))
            self.assertEqual(st.protected_set(), {"com.whatsapp", "com.facebook.katana"})
            # second seed must NOT re-add (user deletions stick)
            st.set_protected({"com.whatsapp"})
            self.assertFalse(st.seed_popular_once(["com.facebook.katana"]))
            self.assertEqual(st.protected_set(), {"com.whatsapp"})
            st.set_protected(set())
            self.assertEqual(st.protected_set(), set())
            st.close()

    def test_find_open_ports_early_exit(self):
        def fake(ip, port, timeout):
            return port in {31000, 42000, 50000}

        calls = []

        def on_found(port):
            calls.append(port)
            return True  # stop scanning immediately

        got = AdbEngine.find_open_ports("192.168.1.9", connector=fake,
                                        first=30000, last=61000, on_found=on_found)
        self.assertEqual(len(got), 1)
        self.assertEqual(calls, got)


class StorageFormatTests(unittest.TestCase):
    def test_fmt_storage_human_sizes(self):
        from ui import fmt_storage
        self.assertEqual(fmt_storage(23146480), "22.1 GB")   # your Samsung's total
        self.assertEqual(fmt_storage(17229288), "16.4 GB")   # your Samsung's used
        self.assertEqual(fmt_storage(128 * 1024 * 1024), "128 GB")
        self.assertEqual(fmt_storage(512 * 1024), "512 MB")
        self.assertEqual(fmt_storage(0), "—")
        self.assertEqual(fmt_storage(None), "—")

    def test_info_kb_parsing(self):
        from ui import _info_kb
        info = {"storage_total_kb": 23146480, "storage_used": "17229288"}
        self.assertEqual(_info_kb(info, "storage_total_kb", "storage_total"), 23146480)
        self.assertEqual(_info_kb(info, "storage_used_kb", "storage_used"), 17229288)
        legacy = {"storage_total": "128G"}
        self.assertEqual(_info_kb(legacy, "storage_total_kb", "storage_total"), 128 * 1024 * 1024)


class ActionFallbackTests(unittest.TestCase):
    SECURITY_ERR = ("Exception occurred while executing 'disable-user':\n"
                    "java.lang.SecurityException: Shell cannot change component state for null to 3\n"
                    "\tat com.android.server.pm.PackageManagerService.setEnabledSettings(...)")

    def test_clean_pm_error_picks_useful_line(self):
        self.assertEqual(
            AdbEngine.clean_pm_error(self.SECURITY_ERR),
            "java.lang.SecurityException: Shell cannot change component state for null to 3")
        self.assertEqual(
            AdbEngine.clean_pm_error("Failed to change state of package: com.samsung.android.fmm"),
            "Failed to change state of package: com.samsung.android.fmm")
        self.assertEqual(AdbEngine.clean_pm_error(""), "device refused")

    def _engine(self, disable_ok, uninstall_ok):
        eng = AdbEngine.__new__(AdbEngine)
        eng.on_log = lambda m: None
        eng.last_action_output = ""
        eng.last_action_effective = ""

        def fake_disable(pkg):
            eng.last_action_output = "New package state: disabled" if disable_ok else self.SECURITY_ERR
            return disable_ok

        def fake_uninstall(pkg):
            eng.last_action_output = "Success" if uninstall_ok else "Failed to uninstall a package: x"
            return uninstall_ok

        eng.disable = fake_disable
        eng.uninstall_for_user = fake_uninstall
        return eng

    def test_disable_refused_falls_back_to_uninstall(self):
        eng = self._engine(disable_ok=False, uninstall_ok=True)
        item = AppItem(package="com.samsung.android.galaxycontinuity", system=True)
        self.assertTrue(eng.apply(item, "disable"))
        self.assertEqual(item.status, "removed")  # via fallback uninstall
        self.assertEqual(eng.last_action_effective, "uninstall")

    def test_both_refused_stays_failed_with_reason(self):
        eng = self._engine(disable_ok=False, uninstall_ok=False)
        item = AppItem(package="com.samsung.android.fmm", system=True)
        self.assertFalse(eng.apply(item, "disable"))
        self.assertEqual(item.status, "active")
        self.assertIn("Failed to uninstall", AdbEngine.clean_pm_error(eng.last_action_output))

    def test_disable_success_no_fallback(self):
        eng = self._engine(disable_ok=True, uninstall_ok=False)
        item = AppItem(package="com.example.bloat", system=True)
        self.assertTrue(eng.apply(item, "disable"))
        self.assertEqual(item.status, "disabled")
        self.assertEqual(eng.last_action_effective, "disable")


class IntentSelectTests(unittest.TestCase):
    def _apps(self):
        from classifier import classify as _c
        db = BloatDB(default_db_dir())
        rows = [
            ("com.samsung.android.gameoptimizer", True, 150 * 1024),   # game, large
            ("com.ketchapp.knifehit", False, 127 * 1024),              # user game (KEEP cat)
            ("com.xiaomi.gamecenter", True, 45 * 1024),                # game, small
            ("com.whatsapp", False, 180 * 1024),                       # social, user
            ("com.miui.analytics", True, 5 * 1024),                    # ads/analytics
            ("com.samsung.android.fmm", True, 19 * 1024),              # safe system
            ("com.android.settings", True, 84 * 1024),                 # essential KEEP
        ]
        apps = []
        for pkg, system, kb in rows:
            a = AppItem(package=pkg, system=system, size_kb=kb)
            _c(a, db, "generic")
            apps.append(a)
        return apps

    def test_games_over_size(self):
        from intent_select import select_by_intent
        apps = self._apps()
        sel, summary = select_by_intent(apps, "games over 100 MB")
        pkgs = {a.package for a in sel}
        self.assertIn("com.samsung.android.gameoptimizer", pkgs)
        self.assertNotIn("com.xiaomi.gamecenter", pkgs)  # too small
        # user-install KEEP-category game is never auto-picked (skipped count may vary)
        self.assertNotIn("com.ketchapp.knifehit", pkgs)

    def test_exclusion_and_protected_never_picked(self):
        from intent_select import select_by_intent
        apps = self._apps()
        apps[3].protected = True  # whatsapp protected
        sel, summary = select_by_intent(apps, "social games and ads junk except analytics")
        pkgs = {a.package for a in sel}
        self.assertNotIn("com.whatsapp", pkgs)
        self.assertNotIn("com.miui.analytics", pkgs)
        self.assertNotIn("com.android.settings", pkgs)

    def test_all_safe_bloat(self):
        from intent_select import select_by_intent
        sel, _s = select_by_intent(self._apps(), "remove all safe bloat")
        self.assertTrue(sel)
        # "all junk/bloat" = every tickable waste app (SAFE and CAREFUL), never locked
        self.assertTrue(all(a.category in ("safe", "careful") and not a.locked for a in sel))


class VersionAndExportTests(unittest.TestCase):
    def test_parse_version_and_newer(self):
        from ui import is_newer_version, parse_version
        self.assertEqual(parse_version("v1.10.2"), (1, 10, 2))
        self.assertEqual(parse_version("1.2"), (1, 2))
        self.assertTrue(is_newer_version("v1.3.0", "1.2.0"))
        self.assertTrue(is_newer_version("v1.2.1", "1.2.0"))
        self.assertFalse(is_newer_version("v1.2.0", "1.2.0"))
        self.assertFalse(is_newer_version("v1.1.9", "1.2.0"))

    def test_results_csv(self):
        from ui import results_to_csv
        a = AppItem(package="com.example.game", label="Game", size_kb=1024 * 100,
                    system=True, category="safe", reason="A game")
        text = results_to_csv([a])
        self.assertIn("package,label,size_mb", text)
        self.assertIn("com.example.game", text)
        self.assertIn("SAFE", text)

    def test_settings_and_scans_storage(self):
        import tempfile
        from storage import Store
        with tempfile.TemporaryDirectory() as td:
            st = Store(os.path.join(td, "t.db"))
            self.assertEqual(st.get_setting("confirm_remove", "1"), "1")
            st.set_setting("confirm_remove", "0")
            self.assertEqual(st.get_setting("confirm_remove", "1"), "0")
            self.assertEqual(st.scans(), [])
            sid = st.save_scan({"brand": "Samsung", "model": "SM-T220", "android": "14"},
                               [AppItem(package="com.example.x", category="safe", size_kb=2048)])
            rows = st.scans()
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["id"], sid)
            st.close()


class AiSelectTests(unittest.TestCase):
    def _apps(self):
        apps = []
        safe = AppItem(package="com.example.game", label="Game", size_kb=100 * 1024,
                       system=True, category="safe")
        locked = AppItem(package="com.android.settings", label="Settings", size_kb=1000,
                         system=True, category="keep", lock_reason="essential")
        protected = AppItem(package="com.whatsapp", label="WhatsApp", size_kb=1000,
                            system=False, category="keep", protected=True)
        userapp = AppItem(package="com.example.userapp", label="User App", size_kb=1000,
                          system=False, category="keep")
        return [safe, locked, protected, userapp]

    def test_candidates_exclude_locked_and_protected(self):
        from ai_select import build_candidates
        pkgs = {c["package"] for c in build_candidates(self._apps())}
        self.assertEqual(pkgs, {"com.example.game"})

    def test_parse_picks_validates(self):
        from ai_select import parse_picks
        valid = ["com.example.game", "com.example.other"]
        self.assertEqual(parse_picks('["com.example.game", "com.evil.fake"]', valid),
                         ["com.example.game"])
        self.assertEqual(parse_picks("try com.example.other maybe", valid),
                         ["com.example.other"])
        self.assertEqual(parse_picks("no idea", valid), [])

    def test_parse_ai_response_objects_with_why(self):
        from ai_select import parse_ai_response
        valid = ["com.example.game", "com.example.other"]
        text = ('[{"package": "com.example.game", "why": "A game you never open"}, '
                '{"package": "com.evil.fake", "why": "nope"}]')
        self.assertEqual(parse_ai_response(text, valid),
                         [("com.example.game", "A game you never open")])

    def test_ai_select_openai_shape_validates_picks(self):
        from ai_select import ai_select
        apps = self._apps()

        def fake_post(url, headers, payload):
            self.assertTrue(url.endswith("/chat/completions"))
            self.assertEqual(headers["Authorization"], "Bearer testkey")
            return {"choices": [{"message": {"content":
                    '["com.example.game", "com.android.settings", "com.hallucinated.app"]'}}]}

        cfg = {"provider": "openai", "key": "testkey", "model": "gpt-4o-mini", "base": ""}
        picks, info = ai_select(apps, "remove games", cfg, post_json=fake_post)
        self.assertEqual([a.package for a in picks], ["com.example.game"])
        self.assertEqual(info["candidates_sent"], 1)

    def test_ai_select_missing_key_raises(self):
        from ai_select import AiError, ai_select
        with self.assertRaises(AiError):
            ai_select(self._apps(), "games", {"provider": "openai", "key": "", "model": "x", "base": ""})


if __name__ == "__main__":
    unittest.main()
