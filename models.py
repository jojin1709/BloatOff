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

    def pretty_label(self) -> str:
        if self.label:
            return self.label
        if self.package in self.LABEL_OVERRIDES:
            return self.LABEL_OVERRIDES[self.package]
        tail = self.package.split(".")[-1]
        return tail.replace("_", " ").replace("-", " ").title()
