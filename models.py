from dataclasses import dataclass


@dataclass
class AppItem:
    package: str
    label: str = ""
    path: str = ""
    size_kb: int = 0
    system: bool = False
    installer: str = ""
    first_install: str = ""
    last_update: str = ""
    category: str = "keep"  # safe | careful | keep
    reason: str = ""
    status: str = "active"  # active | disabled | removed
    checked: bool = False
    protected: bool = False  # user said "I use this" — never selectable for removal
    lock_reason: str = ""  # non-empty = checkbox locked forever (essential / do-not-remove list)

    @property
    def locked(self) -> bool:
        return self.protected or bool(self.lock_reason)

    @property
    def size_mb(self) -> float:
        return self.size_kb / 1024.0

    LABEL_OVERRIDES = {
        "com.google.android.gms": "Google Play Services",
        "com.google.android.gm": "Gmail",
        "com.google.android.youtube": "YouTube",
        "com.google.android.vending": "Google Play Store",
        "com.google.android.apps.photos": "Google Photos",
        "com.google.android.apps.maps": "Google Maps",
        "com.google.android.apps.messaging": "Messages",
        "com.google.android.dialer": "Phone",
        "com.android.settings": "Settings",
        "com.android.chrome": "Chrome",
        "com.google.android.googlequicksearchbox": "Google Search App",
        "com.whatsapp": "WhatsApp",
        "com.whatsapp.w4b": "WhatsApp Business",
        "com.facebook.katana": "Facebook",
        "com.facebook.orca": "Messenger",
        "com.instagram.android": "Instagram",
        "org.telegram.messenger": "Telegram",
        "com.snapchat.android": "Snapchat",
        "com.zhiliaoapp.musically": "TikTok",
        "com.spotify.music": "Spotify",
        "com.twitter.android": "X (Twitter)",
        "com.linkedin.android": "LinkedIn",
        "com.netflix.mediaclient": "Netflix",
        "com.amazon.mShop.android.shopping": "Amazon Shopping",
        "com.google.android.apps.nbu.files": "Files by Google",
    }

    # Apps almost everyone uses daily. Auto-protected on first scan (user can
    # unprotect any app in "Choose apps I use…"). Protection = never removable.
    POPULAR_PACKAGES = {
        "com.whatsapp", "com.whatsapp.w4b",
        "com.facebook.katana", "com.facebook.orca",
        "com.instagram.android", "org.telegram.messenger",
        "com.snapchat.android", "com.zhiliaoapp.musically",
        "com.spotify.music", "com.twitter.android", "com.linkedin.android",
        "com.netflix.mediaclient", "com.amazon.mShop.android.shopping",
        "com.google.android.youtube", "com.google.android.gm",
        "com.google.android.apps.maps", "com.google.android.apps.photos",
        "com.google.android.apps.messaging", "com.android.chrome",
        "com.google.android.vending",
    }

    @classmethod
    def is_popular(cls, package: str) -> bool:
        return (package or "").lower() in {p.lower() for p in cls.POPULAR_PACKAGES}

    LABEL_OVERRIDES.update({
        "com.samsung.android.fmm": "Find My Mobile",
        "com.sec.enterprise.knox.cloudmdm.smdms": "Knox SMDMS",
        "com.samsung.android.galaxycontinuity": "Galaxy Continuity",
        "com.google.android.gms.supervision": "GMS Supervision",
        "com.mediatek.gbaservice": "MediaTek GBA Service",
        "com.samsung.android.honeyboard": "Samsung Keyboard",
        "com.sec.android.app.billing": "Samsung Billing",
        "com.samsung.android.dialer": "Phone (Samsung)",
        "com.samsung.android.SMT": "Samsung SMT",
        "com.google.android.adservices.api": "Ad Services API",
        "com.val.hardware": "VAL Hardware",
        "com.sec.android.app.launcher": "One UI Home",
        "com.google.android.healthconnect.controller": "Health Connect",
        "com.dts.freefiremax": "Free Fire MAX",
        "com.samsung.android.mdecservice": "Samsung MDEC Service",
        "com.samsung.android.app.clockpack": "Clock",
        "com.sec.android.autodoodle.service": "AutoDoodle Service",
        "com.samsung.android.knox.kpecore": "Knox KPE Core",
        "com.google.android.federatedcompute": "Federated Compute",
        "com.samsung.android.sdm.config": "SDM Config",
        "com.samsung.android.mdm": "Samsung MDM",
        "com.sec.android.smartfpsadjuster": "Smart FPS Adjuster",
        "com.vivo.abe": "Vivo ABE",
        "com.vivo.daemonService": "Vivo Daemon Service",
        "com.vivo.pushservice": "Vivo Push Service",
        "com.bbk.cloud": "Vivo Cloud",
        "com.bbk.theme": "Vivo Theme Store",
        "com.vivo.cota": "Vivo COTA Service",
        "com.vivo.SmartKey": "Vivo Smart Key",
        "com.vivo.fuelsummary": "Fuel Summary",
        "com.vivo.ewarranty": "Vivo e-Warranty",
        "com.vivo.fingerprintengineer": "Fingerprint Engineer Mode",
        "com.vivo.engineercamera": "Engineer Camera",
        "com.iqoo.user.engineermode": "iQOO Engineer Mode",
        "com.iqoo.aftersale.engineermode": "iQOO After-Sale Engineer Mode",
        "com.mediatek.ygps": "MediaTek YGPS",
        "com.mediatek.mdmconfig": "MediaTek MDM Config",
        "com.samsung.android.knox.attestation": "Knox Attestation",
        "com.samsung.android.dbsc": "Samsung DBSC",
        "com.sec.android.app.chromecustomizations": "Chrome Customizations",
        "com.android.egg": "Android Easter Egg",
        "com.android.traceur": "System Tracing",
        "com.google.android.apps.restore": "Android Restore",
        "com.google.android.gms.location.history": "Location History",
        "android.autoinstalls.config.samsung": "Samsung Auto-Install Config",
        "com.samsung.android.app.sbrowseredge": "Samsung Internet Edge Panel",
        "com.samsung.android.app.taskedge": "Task Edge Panel",
        "com.samsung.android.app.clipboardedge": "Clipboard Edge Panel",
        "com.miui.systemAdSolution": "MIUI System Ads",
        "com.miui.msa.global": "MIUI MSA (Ads)",
        "com.miui.analytics": "MIUI Analytics",
        "com.xiaomi.gamecenter": "Xiaomi Game Center",
        "com.xiaomi.smarthome": "Mi Home",
        "com.miui.daemon": "MIUI Daemon",
        "com.miui.hybrid": "MIUI Hybrid Apps",
        "com.miui.cloudservice": "Mi Cloud Service",
        "com.xiaomi.account": "Mi Account",
        "com.xiaomi.finddevice": "Find Device",
        "com.xiaomi.xmsf": "Xiaomi Service Framework",
    })

    def pretty_label(self) -> str:
        if self.label:
            return self.label
        if self.package in self.LABEL_OVERRIDES:
            return self.LABEL_OVERRIDES[self.package]
        tail = self.package.split(".")[-1]
        spaced = tail.replace("_", " ").replace("-", " ")
        # camelCase -> words: daemonService -> daemon Service, SmartKey -> Smart Key
        import re as _re
        spaced = _re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", spaced)
        spaced = _re.sub(r"(?<=[A-Z])(?=[A-Z][a-z])", " ", spaced)
        words = spaced.split()
        return " ".join(w[:1].upper() + w[1:] for w in words) if words else tail
