"""Local SQLite storage: scan history + backup/restore records. Nothing leaves the PC."""
import os
import sqlite3
import sys
import time


class Store:
    def __init__(self, path=None):
        if path is None:
            if getattr(sys, "frozen", False):
                # Installed app: Program Files / install dir may be read-only.
                # User data always lives in %LOCALAPPDATA%\BloatOff.
                base = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "BloatOff")
            else:
                base = os.path.dirname(os.path.abspath(__file__))
            os.makedirs(base, exist_ok=True)
            path = os.path.join(base, "bloats.db")
        self.path = path
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._init()

    def _init(self):
        c = self.conn
        c.executescript(
            """
            CREATE TABLE IF NOT EXISTS scans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created REAL, brand TEXT, model TEXT, android TEXT,
                total_apps INTEGER, waste_apps INTEGER, waste_kb INTEGER
            );
            CREATE TABLE IF NOT EXISTS backups (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created REAL, scan_id INTEGER, package TEXT, label TEXT,
                action TEXT, restored INTEGER DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS protected_apps (
                package TEXT PRIMARY KEY, created REAL
            );
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY, value TEXT
            );
            """
        )
        c.commit()

    def save_scan(self, device: dict, apps: list) -> int:
        waste = [a for a in apps if a.category in ("safe", "careful")]
        cur = self.conn.execute(
            "INSERT INTO scans(created,brand,model,android,total_apps,waste_apps,waste_kb)"
            " VALUES(?,?,?,?,?,?,?)",
            (time.time(), device.get("brand", ""), device.get("model", ""),
             device.get("android", ""), len(apps), len(waste),
             sum(a.size_kb for a in waste)),
        )
        self.conn.commit()
        return int(cur.lastrowid)

    def record_backup(self, scan_id, package, label, action):
        self.conn.execute(
            "INSERT INTO backups(created,scan_id,package,label,action) VALUES(?,?,?,?,?)",
            (time.time(), scan_id, package, label, action),
        )
        self.conn.commit()

    def pending_backups(self):
        rows = self.conn.execute(
            "SELECT * FROM backups WHERE restored=0 ORDER BY created"
        ).fetchall()
        return [dict(r) for r in rows]

    def mark_restored(self, packages):
        if not packages:
            return
        q = ",".join("?" * len(packages))
        self.conn.execute(
            f"UPDATE backups SET restored=1 WHERE restored=0 AND package IN ({q})",
            list(packages),
        )
        self.conn.commit()

    # ---- protected apps ("apps I use" — never removable) -----------------
    def protected_set(self):
        rows = self.conn.execute("SELECT package FROM protected_apps").fetchall()
        return {r["package"] for r in rows}

    def protect(self, package):
        self.conn.execute(
            "INSERT OR IGNORE INTO protected_apps(package, created) VALUES(?,?)",
            (package, time.time()))
        self.conn.commit()

    def unprotect(self, package):
        self.conn.execute("DELETE FROM protected_apps WHERE package=?", (package,))
        self.conn.commit()

    def set_protected(self, packages):
        """Replace the protected set wholesale (used by the 'apps I use' dialog)."""
        self.conn.execute("DELETE FROM protected_apps")
        self.conn.executemany(
            "INSERT OR IGNORE INTO protected_apps(package, created) VALUES(?,?)",
            [(p, time.time()) for p in packages],
        )
        self.conn.commit()

    def seed_popular_once(self, packages):
        """First-ever scan: auto-protect popular apps found on the phone.
        Returns True if seeding happened now (flag saved so unprotecting sticks)."""
        row = self.conn.execute(
            "SELECT value FROM settings WHERE key='popular_seeded'").fetchone()
        if row:
            return False
        self.conn.executemany(
            "INSERT OR IGNORE INTO protected_apps(package, created) VALUES(?,?)",
            [(p, time.time()) for p in packages],
        )
        self.conn.execute(
            "INSERT OR REPLACE INTO settings(key, value) VALUES('popular_seeded','1')")
        self.conn.commit()
        return True

    def scans(self, limit=30):
        """Recent scan history rows (newest first) for the History viewer."""
        rows = self.conn.execute(
            "SELECT * FROM scans ORDER BY created DESC LIMIT ?", (int(limit),)
        ).fetchall()
        return [dict(r) for r in rows]

    def get_setting(self, key, default=None):
        try:
            row = self.conn.execute(
                "SELECT value FROM settings WHERE key=?", (key,)).fetchone()
            return row["value"] if row else default
        except Exception:  # noqa: BLE001
            return default

    def set_setting(self, key, value):
        try:
            self.conn.execute(
                "INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)", (key, str(value)))
            self.conn.commit()
        except Exception:  # noqa: BLE001
            pass

    def close(self):
        self.conn.close()
