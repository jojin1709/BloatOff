"""Classify apps into safe / careful / keep using local brand bloat databases."""
import json
import os

from models import AppItem

ESSENTIAL_PREFIXES = (
    "com.android.",
    "android",
    "com.google.android.gms",
    "com.google.android.gsf",
    "com.google.android.permissioncontroller",
    "com.google.android.packageinstaller",
    "com.google.android.dialer",
    "com.samsung.android.dialer",
    "com.miui.securitycenter",  # handled by db rules may override to careful
)

# Hardware / radio / carrier services (Qualcomm, MediaTek, carrier config).
# NEVER auto-removable and never manually tickable: disabling these can break
# calls, SMS, mobile data, VoLTE or location. Wins over every database.
HARD_KEEP_PACKAGES = {
    "com.qualcomm.location",
    "com.qti.qcc",
    "com.qti.snapdragon.qdcm_ff",
    "com.qualcomm.qcrilmsgtunnel",
    "com.qualcomm.uimremoteclient",
    "com.qualcomm.uimremoteserver",
    "com.mediatek.engineermode",
    "com.mediatek.gnssdebugreport",
    "com.mediatek.ims",
    "com.mediatek.mdmlsample",
    "com.android.carrierconfig",
    "com.android.ons",
}

# User's PROTECTED list: core Android / Google / Samsung / Amazon services that
# must never be removed. Wins over every database (even SAFE tags), checkbox
# locked forever. (Hardware/carrier subset lives in HARD_KEEP_PACKAGES above.)
PROTECTED_PACKAGES = {
    # AOSP core
    "com.android.systemui", "com.android.settings", "com.android.phone",
    "com.android.server.telecom", "com.android.launcher", "com.android.launcher3",
    "com.android.providers.settings", "com.android.providers.media",
    "com.android.providers.downloads", "com.android.providers.downloads.ui",
    "com.android.providers.telephony", "com.android.providers.contacts",
    "com.android.providers.calendar", "com.android.providers.blockednumber",
    "com.android.providers.userdictionary", "com.android.providers.partnerbookmarks",
    "com.android.packageinstaller", "com.android.permissioncontroller",
    "com.android.shell", "com.android.inputdevices", "com.android.location.fused",
    "com.android.networkstack", "com.android.networkstack.tethering",
    "com.android.wifi.resources", "com.android.bluetooth",
    "com.android.bluetoothmidiservice", "com.android.nfc", "com.android.keychain",
    "com.android.certinstaller", "com.android.externalstorage",
    "com.android.documentsui", "com.android.sharedstoragebackup",
    "com.android.backupconfirm", "com.android.statementservice",
    "com.android.vpndialogs", "com.android.cellbroadcastservice",
    "com.android.cellbroadcastreceiver", "com.android.carrierconfig",
    "com.android.ons", "com.android.se", "com.android.stk", "com.android.stk2",
    "com.android.wallpaper", "com.android.wallpapercropper",
    "com.android.hotspot2.osulogin", "com.android.vending",
    # Google system
    "com.google.android.gms", "com.google.android.gsf", "com.google.android.gsf.login",
    "com.google.android.setupwizard", "com.google.android.permissioncontroller",
    "com.google.android.packageinstaller", "com.google.android.networkstack",
    "com.google.android.networkstack.tethering", "com.google.android.webview",
    "com.google.android.tts", "com.google.android.inputmethod.latin",
    "com.google.android.onetimeinitializer", "com.google.android.configupdater",
    "com.google.android.federatedcompute", "com.google.android.adservices.api",
    "com.google.android.ext.services", "com.google.android.ext.shared",
    "com.google.android.providers.media.module", "com.google.android.providers.settings",
    "com.google.android.cellbroadcastservice", "com.google.android.cellbroadcastreceiver",
    "com.google.android.modulemetadata", "com.google.android.sdksandbox",
    "com.google.android.safetycenter.resources",
    "com.google.android.overlay.modules.permissioncontroller",
    "com.google.android.overlay.modules.documentsui",
    "com.google.android.overlay.modules.cellbroadcastservice",
    "com.google.android.overlay.modules.modulemetadata.forframework",
    "com.google.android.apps.nexuslauncher", "com.google.android.apps.pixelmigrate",
    "com.google.android.apps.wellbeing",
    # Samsung core / telephony / Knox
    "com.samsung.android.app.telephonyui", "com.samsung.android.dialer",
    "com.samsung.android.messaging", "com.samsung.android.incallui",
    "com.samsung.android.providers.contacts", "com.samsung.android.providers.media",
    "com.samsung.android.providers.factory", "com.samsung.android.providers.settings",
    "com.samsung.android.providers.downloads", "com.samsung.android.honeyboard",
    "com.samsung.android.knox.containercore", "com.samsung.android.knox.kpecore",
    "com.samsung.android.knox.attestation", "com.samsung.android.knox.zt.framework",
    "com.samsung.android.authfw", "com.samsung.android.dbsc",
    "com.samsung.android.rampart", "com.samsung.android.samsungpass",
    "com.samsung.android.samsungpassautofill", "com.samsung.android.sskds",
    "com.samsung.android.svcagent", "com.samsung.android.mobileservice",
    "com.samsung.android.mcfserver", "com.samsung.android.mcfds",
    "com.samsung.android.mdecservice", "com.samsung.android.easysetup",
    "com.samsung.android.networkdiagnostic", "com.samsung.android.nfc",
    "com.samsung.android.scloud", "com.samsung.android.scpm",
    "com.samsung.android.sdm.config", "com.samsung.android.ipservice",
    "com.sec.phone", "com.sec.imsservice", "com.sec.epdg", "com.sec.ims",
    "com.sec.spp.push", "com.sec.unifiedwfc", "com.sec.usbsettings",
    "com.sec.location.nfwlocationprivacy", "com.sec.modem.settings",
    "com.sec.android.rilservicemodeapp", "com.sec.android.app.servicemodeapp",
    # Qualcomm / MediaTek telephony (beyond HARD_KEEP_PACKAGES)
    "com.qti.telephonyservice", "com.qti.phone", "com.qti.dpmserviceapp",
    "com.qti.confuridialer", "com.qti.qualcomm.datastatusnotification",
    "com.qti.service.colorservice", "com.mediatek.ims.internal",
    "com.mediatek.telephony", "com.mediatek.omacp", "com.mediatek.location.lppe.main",
    # Amazon Fire TV
    "com.amazon.tv.launcher", "com.amazon.firehomestarter", "com.amazon.dcp",
    "com.amazon.identity", "com.amazon.tv.settings", "com.amazon.tv.ime",
    "com.amazon.device.software.ota", "com.amazon.webview.chromium",
    "com.amazon.ftv.screensaver", "com.amazon.cast.sink", "com.amazon.dialservice",
    "com.amazon.device.sync", "com.amazon.tv.notificationcenter",
    "com.amazon.tv.legal", "com.amazon.tv.privacy", "com.amazon.tv.account",
    "com.amazon.venezia", "com.amazon.tv.livetv", "com.amazon.mediatek.livetv",
    "com.amazon.franktvinput", "com.amazon.tifobserver", "com.amazon.tv.matter",
    "com.amazon.tv.mattercohost",
}

ESSENTIAL_EXACT = {
    "android",
    "com.google.android.gms",
    "com.google.android.gsf",
    "com.android.systemui",
    "com.android.settings",
    "com.android.phone",
    "com.android.providers.settings",
    "com.android.providers.media.module",
    "com.android.permissioncontroller",
    "com.google.android.packageinstaller",
    "com.android.launcher3",
    "com.google.android.apps.nexuslauncher",
    "com.miui.home",
    "com.samsung.android.launcher",
    "com.bbk.launcher2",
    "com.oppo.launcher",
    "com.vivo.launcher",
}

# If an essential-looking package appears in the db as safe/careful, db wins
# only for these explicitly allowed overrides.
DB_OVERRIDE_EXACT = {
    "com.miui.securitycenter",
}

KEEP_KEYWORDS = (
    "dialer", "telecom", "incallui", "mmsservice",
    "systemui", "packageinstaller", "permissioncontroller",
)

BRAND_FILES = {
    "xiaomi": "xiaomi.json", "redmi": "xiaomi.json", "poco": "xiaomi.json",
    "mi": "xiaomi.json",
    "samsung": "samsung.json",
    "vivo": "vivo.json", "iqoo": "vivo.json", "bbk": "vivo.json",
    "oppo": "oppo.json", "oneplus": "oppo.json", "realme": "oppo.json",
    "motorola": "motorola.json", "lenovo": "motorola.json",
    "huawei": "huawei.json", "honor": "huawei.json",
    "asus": "asus.json",
    "sony": "sony.json",
    "tcl": "tcl.json", "zte": "tcl.json", "nubia": "tcl.json",
    "amazon": "amazon.json",
    "infinix": "generic.json", "tecno": "generic.json",
}


class BloatDB:
    def __init__(self, db_dir: str):
        self.db_dir = db_dir
        self.generic = self._load("generic.json")
        self.uad = self._load("uad.json")  # Universal Android Debloater list (base layer)
        self.user = self._load("user_list.json")  # user-supplied waste list (lowest priority)
        self.brands = {}
        for brand, fname in BRAND_FILES.items():
            data = self._load(fname)
            if data:
                self.brands[brand] = data

    def _load(self, fname):
        path = os.path.join(self.db_dir, fname)
        try:
            with open(path, encoding="utf-8") as fh:
                return json.load(fh)
        except (OSError, ValueError):
            return []

    @staticmethod
    def brand_key(brand: str, model: str = "") -> str:
        text = f"{brand} {model}".lower()
        for key in BRAND_FILES:
            if key in text:
                return key
        return "generic"

    def lookup(self, package: str, brand_key: str):
        """Return (category, reason) from db or None. Exact package wins over contains."""
        entries = []
        entries += self.brands.get(brand_key, [])
        entries += self.generic
        entries += self.uad  # exact-match base layer; curated brand/generic entries win above
        entries += self.user  # user list fills gaps only; UAD Unsafe/Expert verdicts win over it
        pkg = package.lower()
        for e in entries:  # exact pass first
            if e.get("package", "").lower() == pkg:
                return e.get("category", "careful"), e.get("reason", "")
        for e in entries:  # contains pass
            needle = e.get("package_contains", "")
            if needle and needle.lower() in pkg:
                return e.get("category", "careful"), e.get("reason", "")
        return None


_LABEL_SKIP_PREFIXES = ("user-listed", "pre-installed", "essential", "installed by",
                        "core ", "hardware", "on the ", "xiaomi security", "known bloat")


def _label_from_reason(app: AppItem):
    """Derive a human app name from a short database reason when we have no
    real label: 'Samsung DeX Home (launcher)' -> 'Samsung DeX Home'.
    Generic/meta reasons are skipped (the camelCase fallback stays better)."""
    if app.label:
        return
    reason = (app.reason or "").strip()
    if not reason or reason.lower().startswith(_LABEL_SKIP_PREFIXES):
        return
    head = reason.split(" (")[0].split(" —")[0].split(" - ")[0].strip().rstrip(".")
    if 3 <= len(head) <= 42 and " " in head:
        app.label = head


def classify(app: AppItem, db: BloatDB, brand_key: str) -> AppItem:
    pkg = app.package.lower()

    # Protected list (core Android/Google/Samsung services) wins over every
    # database too — even packages a database calls SAFE stay untouchable.
    if pkg in PROTECTED_PACKAGES:
        app.category = "keep"
        app.reason = ("Protected core system service (Android/Google/Samsung). "
                      "Removing it can break calling, the home screen, app installs or the keyboard.")
        app.lock_reason = "Protected system service — can never be removed."
        return app

    # Hardware/carrier services win over every database, no exceptions.
    if pkg in HARD_KEEP_PACKAGES:
        app.category = "keep"
        app.reason = ("Hardware/carrier service (Qualcomm/MediaTek/carrier). "
                      "Removing it can break calling, messaging, mobile data or location.")
        app.lock_reason = "Hardware/carrier service — can never be removed."
        return app

    # Hard-keep list wins over every database, no exceptions.
    if app.package in ESSENTIAL_EXACT:
        app.category = "keep"
        app.reason = "Essential Android/Google system service. Do not remove."
        app.lock_reason = "Essential system app — can never be removed."
        return app

    # User-installed apps are never auto-selected as waste. They stay KEEP, but the
    # user MAY tick one manually (e.g. an old game they no longer want) — never via
    # "Select all Safe". Protection ("apps I use") locks them fully, see ui.py.
    if not app.system:
        app.category = "keep"
        app.reason = ("Installed by you — apps you use daily belong in 'My Apps' protection. "
                      "You can still tick it manually if you truly don't want it anymore.")
        return app

    hit = db.lookup(app.package, brand_key)
    if hit and (pkg not in ESSENTIAL_EXACT or pkg in DB_OVERRIDE_EXACT):
        app.category, app.reason = hit
        if app.category == "keep":
            app.lock_reason = "On the do-not-remove list — can never be removed."
        _label_from_reason(app)
        return app

    if app.package in ESSENTIAL_EXACT or pkg.startswith(ESSENTIAL_PREFIXES):
        # securitycenter etc. without db entry falls here -> keep is safest default,
        # except explicit override list handled above via db hit.
        if pkg == "com.miui.securitycenter":
            app.category, app.reason = "keep", "Xiaomi security app — some users rely on it. Keep unless sure."
            app.lock_reason = "Core phone service — can never be removed."
            return app
        app.category, app.reason = "keep", "Essential Android/Google system service. Do not remove."
        app.lock_reason = "Essential system app — can never be removed."
        return app

    if any(k in pkg for k in KEEP_KEYWORDS):
        app.category, app.reason = "keep", "Core phone service (calls/settings). Keep."
        app.lock_reason = "Core phone service — can never be removed."
        return app

    # Pre-installed (system) app with no db entry: be conservative.
    app.category = "careful"
    app.reason = "Pre-installed brand app, not in safe list yet. Check before removing."
    return app


def default_db_dir() -> str:
    here = os.path.dirname(os.path.abspath(__file__))
    if getattr(sys, "frozen", False):
        # PyInstaller onedir: bundled data lives under _internal (== _MEIPASS).
        bundled = os.path.join(getattr(sys, "_MEIPASS", here), "bloatdb")
        if os.path.isdir(bundled):
            return bundled
    return os.path.join(here, "bloatdb")


import sys  # noqa: E402  (used above in default_db_dir for frozen builds)


def brand_key_from(brand: str, model: str = "") -> str:
    return BloatDB.brand_key(brand, model)
