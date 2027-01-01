"""Demo mode: fake Redmi phone scan so the whole UI works without a real phone."""
import time

from classifier import classify
from models import AppItem

FAKE = [
    # package, label, size_mb, system
    ("com.miui.systemAdSolution", "Mi Ads System", 12, True),
    ("com.xiaomi.gamecenter", "Games (Xiaomi)", 84, True),
    ("com.miui.analytics", "MIUI Analytics", 6, True),
    ("com.miui.cloudservice", "Mi Cloud", 46, True),
    ("com.xiaomi.finddevice", "Find Device", 18, True),
    ("com.miui.miwallpaper", "Wallpaper Carousel", 22, True),
    ("com.miui.weather2", "Weather", 38, True),
    ("com.miui.gallery", "Gallery", 96, True),
    ("com.miui.securitycenter", "Security", 64, True),
    ("com.miui.home", "MIUI Launcher", 80, True),
    ("com.android.settings", "Settings", 120, True),
    ("com.google.android.gms", "Google Play Services", 310, True),
    ("com.android.systemui", "System UI", 55, True),
    ("com.google.android.youtube", "YouTube", 150, True),
    ("com.spotify.music", "Spotify", 88, False),
    ("com.whatsapp", "WhatsApp", 180, False),
    ("com.miui.video", "Mi Video", 52, True),
    ("com.xiaomi.smarthome", "Mi Home", 110, True),
    ("com.miui.cleanmaster", "Clean Master", 15, True),
    ("com.baidu.autofloat", "Autofloat Ads", 9, True),
    ("com.miui.player", "Music", 30, True),
    ("com.android.chrome", "Chrome", 170, True),
    ("com.google.android.gm", "Gmail", 140, True),
    ("com.miui.hybrid", "Hybrid Apps", 25, True),
    ("org.example.myapp", "My Own App", 20, False),
    ("com.oppo.safe", "Unknown OEM Service", 14, True),
]


class DemoEngine:
    """Mimics AdbEngine API (scan/apply) with fake data. No phone needed."""

    def __init__(self, on_log=None):
        self.on_log = on_log or (lambda msg: None)

    def device_info(self):
        total_kb = 128 * 1024 * 1024
        used_kb = 91 * 1024 * 1024
        return {"brand": "Xiaomi", "model": "Redmi Note 13 (DEMO)", "manufacturer": "Xiaomi",
                "android": "14", "sdk": "34", "storage_total": str(total_kb),
                "storage_used": str(used_kb), "storage_pct": 71,
                "storage_total_kb": total_kb, "storage_used_kb": used_kb,
                "storage_free_kb": total_kb - used_kb}

    def scan(self, db, on_app=None, should_cancel=lambda: False):
        info = self.device_info()
        self.on_log("DEMO MODE — fake Redmi phone, no real device connected.")
        apps = []
        for pkg, label, mb, system in FAKE:
            if should_cancel():
                break
            app = AppItem(package=pkg, label=label, size_kb=int(mb * 1024), system=system,
                          installer="com.miui.packageinstaller" if system else "com.android.vending")
            classify(app, db, "xiaomi")
            apps.append(app)
            if on_app:
                on_app(app)
            time.sleep(0.05)
        return info, apps

    def apply(self, item, action):
        if action == "disable":
            item.status = "disabled"
            return True
        if action == "uninstall":
            item.status = "removed"
            return True
        if action == "restore":
            item.status = "active"
            return True
        return False
