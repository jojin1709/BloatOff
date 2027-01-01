"""BloatOff desktop UI (PySide6). Dark theme, worker threads, virtualized table."""
import os

from PySide6.QtCore import QAbstractTableModel, QModelIndex, QObject, QPropertyAnimation, Qt, QSortFilterProxyModel, QThread, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QIcon, QKeySequence, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QShortcut
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QButtonGroup, QComboBox, QDialog, QDialogButtonBox, QGraphicsOpacityEffect,
    QFileDialog, QFormLayout, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMainWindow,
    QMenu, QMessageBox, QPlainTextEdit, QProgressBar, QPushButton, QRadioButton,
    QCheckBox, QFrame, QScrollArea, QSizePolicy, QSplitter, QStackedWidget, QStyledItemDelegate, QTableView, QVBoxLayout, QWidget,
)

from classifier import BloatDB, brand_key_from
from storage import Store

APP_VERSION = "1.2.3"  # keep in sync with packaging/BloatOff.iss MyAppVersion and git tag

ACCENT = "#f59e0b"
GREEN = "#38bdf8"  # SAFE tag now sky, not green (user: no green theme)
AMBER = "#f59e0b"
RED = "#ef4444"

# Design tokens: warm charcoal workshop palette + amber accent (ui-ux-pro-max + frontend-design:
# distinctive to the subject, green reserved for freed/safe semantics only)
QSS = """
QMainWindow, QWidget#page, QDialog { background:#000000; color:#fafafa; font-size:15px; }
QLabel { background:transparent; }
QLabel#title { font-size:32px; font-weight:700; color:#f5f5f5; }
QLabel#subtitle { font-size:15px; color:#a3a3a3; }
QFrame#card, QWidget#card { background:#111111; border:1px solid #262626; border-radius:12px; }
QWidget#heroCard { background:#111111; border:1px solid #262626; border-left:6px solid #f59e0b; border-radius:12px; }
QLabel#heroBig { font-size:28px; font-weight:700; color:#fbbf24; }
QLabel#heroGb { font-size:28px; font-weight:700; color:#f5f5f5; }
QPushButton { background:#1a1a1a; border:1px solid #2e2e2e; border-radius:8px;
              padding:10px 18px; min-height:44px; font-weight:600; }
QPushButton:hover { background:#262626; }
QPushButton:pressed { background:#000000; }
QPushButton:focus { outline:none; border:2px solid #f59e0b; }
QPushButton#primary:disabled { background:#171717; color:#78716c; }
QPushButton#link { background:transparent; border:none; color:#fbbf24; text-decoration:underline; min-height:28px; padding:4px 6px; }
QPushButton#link:hover { color:#f5f5f5; background:transparent; }
QProgressBar#storageBar { background:#222222; border:1px solid #2e2e2e; border-radius:6px; height:12px; }
QProgressBar#storageBar::chunk { background:#f59e0b; border-radius:6px; }
QPushButton:checked { background:#f59e0b; border-color:#f59e0b; color:#1c1917; }
QPushButton#primary { background:#f59e0b; border:none; color:#1c1917; font-size:16px; padding:12px 26px; min-height:44px; }
QPushButton#primary:hover { background:#fbbf24; color:#1c1917; }
QPushButton#danger { background:#b91c1c; border:none; color:white; font-size:15px; padding:11px 22px; min-height:44px; }
QPushButton:disabled { color:#78716c; background:#171717; }
QLineEdit { background:#111111; border:1px solid #2e2e2e; border-radius:10px; padding:10px 12px; min-height:40px; }
QLineEdit:focus { border:2px solid #f59e0b; }
QTableView { background:#0a0a0a; border:1px solid #262626; gridline-color:#222222;
             selection-background-color:#92400e; selection-color:white; outline:none; }
QTableView::item:selected { background:#92400e; color:white; }
QTableView::item { padding:6px 8px; }
QHeaderView::section { background:#1a1a1a; color:#f5f5f5; border:none; padding:9px 8px; font-weight:700; }
QProgressBar { background:#1a1a1a; border:1px solid #2e2e2e; border-radius:8px; height:16px; text-align:center; }
QProgressBar::chunk { background:#f59e0b; border-radius:8px; }
QPlainTextEdit { background:#000000; border:1px solid #262626; border-radius:10px; color:#fbbf24; }
QToolTip { background:#f5f5f5; color:#000000; border:none; padding:6px 10px; }
"""


def parse_version(tag):
    """'v1.10.2' / '1.2' -> (1, 10, 2) tuple for comparison. Junk -> ()."""
    parts = []
    for chunk in str(tag).strip().lstrip("vV").split("."):
        digits = ""
        for ch in chunk:
            if ch.isdigit():
                digits += ch
            elif digits:
                break
        parts.append(int(digits) if digits else 0)
    return tuple(parts)


def is_newer_version(latest_tag, current=APP_VERSION):
    return parse_version(latest_tag) > parse_version(current)


def results_to_csv(apps):
    """Pure export builder: header + one row per app (also used for .txt)."""
    import csv
    import io
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["package", "label", "size_mb", "type", "tag", "status", "protected", "reason"])
    for a in apps:
        tag = "MY APP" if a.protected else a.category.upper()
        kind = "System" if a.system else "User"
        w.writerow([a.package, a.pretty_label(), f"{a.size_kb / 1024:.1f}", kind,
                    tag, a.status, "yes" if a.protected else "no",
                    (a.reason or "").replace("\n", " ")])
    return buf.getvalue()


class UpdateChecker(QThread):
    """Ask GitHub for the latest BloatOff release tag (per-tag updater)."""
    result = Signal(object)  # (tag, url) when newer, else None; ("error", msg) on failure

    def run(self):
        import json as _json
        import urllib.request as _url
        try:
            req = _url.Request(
                "https://api.github.com/repos/jojin1709/BloatOff/releases/latest",
                headers={"Accept": "application/vnd.github+json", "User-Agent": "BloatOff-Updater"})
            with _url.urlopen(req, timeout=8) as resp:
                data = _json.loads(resp.read().decode("utf-8"))
            tag = str(data.get("tag_name", ""))
            if tag and is_newer_version(tag):
                self.result.emit((tag, str(data.get("html_url", ""))))
            else:
                self.result.emit(None)
        except Exception as e:  # noqa: BLE001
            self.result.emit(("error", str(e)))


def _asset_path(name):
    """Bundled asset path, dev (repo assets/) and frozen (_MEIPASS/assets/) aware."""
    import sys as _sys
    if getattr(_sys, "frozen", False):
        return os.path.join(getattr(_sys, "_MEIPASS", ""), "assets", name)
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", name)


def _app_icon():
    try:
        return QIcon(_asset_path("bloat-off.ico"))
    except Exception:  # noqa: BLE001
        return QIcon()


def fmt_mb(kb):
    if kb and kb < 102:  # <0.1 MB would round to a misleading "0.0 MB"
        return "<0.1 MB"
    return f"{kb/1024:.1f} MB" if kb < 1024 * 1024 else f"{kb/1024/1024:.2f} GB"


def fmt_storage(kb):
    """Human storage size for users: 23146480 (KB blocks) -> '22.1 GB'. Never raw numbers."""
    try:
        kb = int(kb or 0)
    except (TypeError, ValueError):
        return "—"
    if kb <= 0:
        return "—"
    gb = kb / (1024 * 1024)
    if gb >= 1:
        return f"{int(gb)} GB" if gb == int(gb) else f"{gb:.1f} GB"
    mb = kb / 1024
    return f"{mb:.0f} MB" if mb >= 1 else f"{kb} KB"


def _info_kb(info, kb_key, str_key):
    """KB number from device_info, with fallback parsing of legacy strings ('128G', '23146480')."""
    v = info.get(kb_key)
    if v:
        try:
            return int(v)
        except (TypeError, ValueError):
            pass
    raw = str(info.get(str_key, "") or "").strip()
    mult = {"K": 1, "M": 1024, "G": 1024 * 1024, "T": 1024 * 1024 * 1024}
    if raw and raw[-1].upper() in mult:
        try:
            return int(float(raw[:-1]) * mult[raw[-1].upper()])
        except ValueError:
            return 0
    try:
        return int(float(raw)) if raw else 0
    except ValueError:
        return 0


_INSTALLER_NAMES = {
    "com.android.vending": "Google Play Store",
    "com.samsung.android.appfinder": "Samsung Galaxy Store",
    "org.fdroid.fdroid": "F-Droid",
}


def clean_installer(raw):
    """dumpsys gives 'null' for pre-installed apps — say that in plain English."""
    v = (raw or "").strip()
    if not v or v.lower() == "null":
        return "Pre-installed (came with the phone)"
    return _INSTALLER_NAMES.get(v, v)


def clean_date(raw, system):
    """System apps report build-era dates like 2008-12-31 — that's 'came with the phone'."""
    v = (raw or "").strip()
    if not v or v == "null":
        return "—"
    year = v[:4]
    if system and year.isdigit() and int(year) < 2012:
        return "Pre-installed (came with the phone)"
    return v


TAG_MEANINGS = {
    "safe": ("SAFE", "#38bdf8", "Known bloat. Safe to remove — many people remove this."),
    "careful": ("CAREFUL", "#f59e0b", "Probably bloat, but check first — removing it may affect a feature you use."),
    "keep": ("KEEP", "#f87171", "Do not remove: essential system app, or installed by you."),
}


SORT_ROLE = Qt.ItemDataRole.UserRole + 1  # numeric size sorting (no Qt.SortRole in Qt6)

_AVATAR_CACHE = {}


def _avatar_icon(item):
    """Generated initial-avatar per app (no emoji icons). Color encodes tag, letter identifies app."""
    letter = (item.pretty_label() or "?").strip()[:1].upper()
    key = (letter, item.category, bool(item.protected))
    if key in _AVATAR_CACHE:
        return _AVATAR_CACHE[key]
    bg = {"safe": "#0c2d3a", "careful": "#451a03", "keep": "#262626"}.get(item.category, "#262626")
    fg = {"safe": "#7dd3fc", "careful": "#fbbf24", "keep": "#e5e5e5"}.get(item.category, "#e5e5e5")
    if item.protected:
        bg, fg = "#082f49", "#38bdf8"
    pix = QPixmap(28, 28)
    pix.fill(QColor(bg))
    painter = QPainter(pix)
    painter.setPen(QColor(fg))
    font = QFont()
    font.setBold(True)
    font.setPointSize(11)
    painter.setFont(font)
    painter.drawText(pix.rect(), Qt.AlignCenter, letter)
    painter.end()
    icon = QIcon(pix)
    _AVATAR_CACHE[key] = icon
    return icon


# ---------------------------------------------------------------- model
class AppTableModel(QAbstractTableModel):
    COLUMNS = ["", "App", "Package", "Size", "Type", "Tag", "Status"]

    def __init__(self):
        super().__init__()
        self.items = []
        self.index_by_pkg = {}
        self.checked = set()
        self.filter_category = "all"
        self.search = ""

    # scan streaming
    def add_item(self, item):
        row = len(self.items)
        self.beginInsertRows(QModelIndex(), row, row)
        self.index_by_pkg[item.package] = row
        self.items.append(item)
        self.endInsertRows()

    def clear(self):
        self.beginResetModel()
        self.items = []
        self.index_by_pkg = {}
        self.checked = set()
        self.endResetModel()

    def update_status(self, package, status):
        row = self.index_by_pkg.get(package)
        if row is None:
            return
        self.items[row].status = status
        self.checked.discard(package)
        idx = self.index(row, 0)
        last = self.index(row, len(self.COLUMNS) - 1)
        self.dataChanged.emit(idx, last)

    def checked_items(self):
        return [a for a in self.items if a.package in self.checked]

    def select_safe(self):
        # Protected ("apps I use") and locked apps are NEVER auto-selected.
        self.checked = {a.package for a in self.items
                        if a.category == "safe" and a.status == "active" and not a.locked}
        self.dataChanged.emit(self.index(0, 0), self.index(max(len(self.items) - 1, 0), 0))

    def clear_selection(self):
        """Unselect all ticked apps (the 'Unselect All' button)."""
        if self.checked:
            self.checked = set()
            self.dataChanged.emit(self.index(0, 0), self.index(max(len(self.items) - 1, 0), 0))

    def apply_protected(self, packages):
        """Mark every app in `packages` as protected (user uses it). Protected apps
        are un-ticked immediately and can never be ticked again."""
        pkgs = set(packages or [])
        for a in self.items:
            a.protected = a.package in pkgs
            if a.protected:
                self.checked.discard(a.package)
        self.dataChanged.emit(self.index(0, 0), self.index(max(len(self.items) - 1, 0), 0))

    # qt model
    def rowCount(self, parent=QModelIndex()):
        return len(self.items)

    def columnCount(self, parent=QModelIndex()):
        return len(self.COLUMNS)

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if role == Qt.DisplayRole and orientation == Qt.Horizontal:
            return self.COLUMNS[section]
        return None

    def flags(self, index):
        f = super().flags(index)
        item = self.items[index.row()]
        # Checkable unless locked: protected ("I use this"), essential, or do-not-remove.
        # Active apps = tick for removal; Disabled/Removed apps = tick to RESTORE just that app.
        # User-installed KEEP apps ARE checkable manually (never via Select-all-Safe).
        if index.column() == 0 and not item.locked and item.status in ("active", "disabled", "removed"):
            f |= Qt.ItemIsUserCheckable
        return f

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        item = self.items[index.row()]
        col = index.column()
        if role == Qt.CheckStateRole and col == 0:
            return Qt.Checked if item.package in self.checked else Qt.Unchecked
        if role == Qt.DecorationRole and col == 1:
            return _avatar_icon(item)
        if role == SORT_ROLE:
            return item.size_kb if col == 3 else item.label.lower()
        if role == Qt.BackgroundRole and item.package in self.checked:
            return QColor(245, 158, 11, 40)  # subtle amber tint on selected rows
        if role == Qt.ForegroundRole and col == 5:
            if item.protected:
                return QColor("#38bdf8")
            return QColor({"safe": GREEN, "careful": AMBER, "keep": RED}.get(item.category, "#e2e8f0"))
        if role == Qt.ForegroundRole and col in (2, 4):
            return QColor("#a3a3a3")
        if role == Qt.FontRole and col == 2:
            return QFont("Consolas", 11)
        if role == Qt.FontRole and col == 5:
            font = QFont()
            font.setBold(True)
            return font
        if role == Qt.ToolTipRole:
            return item.package if col == 2 else item.pretty_label()
        if role != Qt.DisplayRole:
            return None
        if col == 1:
            return item.pretty_label()
        if col == 2:
            return item.package
        if col == 3:
            return fmt_mb(item.size_kb) if item.size_kb else "—"
        if col == 4:
            return "System" if item.system else "User"
        if col == 5:
            if item.protected:
                return "MY APP"
            return {"safe": "SAFE", "careful": "CAREFUL", "keep": "KEEP"}[item.category]
        if col == 6:
            return {"active": "Active", "disabled": "Disabled", "removed": "Removed",
                    "blocked": "Can't remove"}.get(item.status, item.status.title())
        return None

    def setData(self, index, value, role=Qt.EditRole):
        if index.column() == 0 and role == Qt.CheckStateRole:
            if self.items[index.row()].locked:
                return False
            pkg = self.items[index.row()].package
            if value == Qt.Checked:
                self.checked.add(pkg)
            else:
                self.checked.discard(pkg)
            self.dataChanged.emit(index, index)
            return True
        return False


class FilterProxy:
    pass


class AppFilterProxy(QSortFilterProxyModel):
    def __init__(self, model):
        super().__init__()
        self.setSourceModel(model)
        self.setSortRole(SORT_ROLE)
        self._model = model

    def filterAcceptsRow(self, source_row, source_parent):
        item = self._model.items[source_row]
        cat = self._model.filter_category
        if cat == "myapps":
            if not item.protected:
                return False
        elif cat != "all" and item.category != cat:
            return False
        q = self._model.search.strip().lower()
        if q and q not in (item.pretty_label() + " " + item.package).lower():
            return False
        return True


# ---------------------------------------------------------------- workers
class ScanWorker(QThread):
    step = Signal(str)
    log = Signal(str)
    app_found = Signal(object)
    done = Signal(object, object)
    failed = Signal(str)

    def __init__(self, engine, db):
        super().__init__()
        self.engine = engine
        self.db = db

    def run(self):
        # Route engine logs through our signal (never touch widgets from worker thread)
        self.engine.on_log = lambda m: self.log.emit(str(m))
        try:
            self.step.emit("Scanning your phone…")
            info, apps = self.engine.scan(
                self.db,
                on_app=lambda a: self.app_found.emit(a),
                should_cancel=lambda: self.isInterruptionRequested(),
            )
            if self.isInterruptionRequested():
                self.failed.emit("Scan cancelled.")
                return
            self.done.emit(info, apps)
        except Exception as e:  # noqa: BLE001 - surface to UI
            self.failed.emit(str(e))


class ActionWorker(QThread):
    log = Signal(str)
    item_done = Signal(str, bool, str)
    finished_all = Signal(int, int)  # ok, failed

    def __init__(self, engine, actions, store=None, scan_id=0):
        super().__init__()
        self.engine = engine
        self.actions = actions  # list[(AppItem, action)]
        self.store = store
        self.scan_id = scan_id

    def run(self):
        ok = fail = 0
        for item, action in self.actions:
            if self.isInterruptionRequested():
                break
            try:
                success = self.engine.apply(item, action)
            except Exception as e:  # noqa: BLE001
                success, msg = False, str(e)
                self.log.emit(f"Failed {item.package}: {msg}")
                self.item_done.emit(item.package, False, msg)
                fail += 1
                continue
            effective = getattr(self.engine, "last_action_effective", "") or action
            if success:
                # Backup recorded only AFTER the phone actually removed it —
                # failed apps must never pollute the Restore list.
                if self.store and effective in ("disable", "uninstall"):
                    try:
                        self.store.record_backup(self.scan_id, item.package,
                                                 item.pretty_label(), effective)
                    except Exception:  # noqa: BLE001
                        pass
                how = "disabled" if effective == "disable" else (
                    "removed (uninstall, data kept)" if effective == "uninstall" else "restored")
                msg = how
                ok += 1
            else:
                raw = getattr(self.engine, "last_action_output", "") or ""
                try:
                    from adb_engine import AdbEngine
                    reason = AdbEngine.clean_pm_error(raw)
                except Exception:  # noqa: BLE001
                    reason = "phone refused"
                msg = f"couldn't remove — {reason}"
                fail += 1
            self.item_done.emit(item.package, success, msg)
            self.log.emit(f"{item.package}: {msg}")
        self.finished_all.emit(ok, fail)


class SettingsDialog(QDialog):
    """App preferences (persisted in the local settings table)."""

    def __init__(self, win, parent=None):
        super().__init__(parent)
        self.win = win
        self.setWindowTitle("BloatOff Settings")
        self.setWindowIcon(_app_icon())
        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(12)
        ver = QLabel(f"BloatOff v{APP_VERSION}")
        ver.setStyleSheet("font-weight:700; color:#fbbf24;")
        lay.addWidget(ver)
        self.chk_confirm = QCheckBox("Ask for confirmation before removing apps")
        self.chk_confirm.setChecked(win._opt_confirm)
        self.chk_autoscan = QCheckBox("Auto-scan right after a phone connects")
        self.chk_autoscan.setChecked(win._opt_autoscan)
        self.chk_updates = QCheckBox("Check GitHub for a newer release on startup")
        self.chk_updates.setChecked(win._opt_updates)
        for c in (self.chk_confirm, self.chk_autoscan, self.chk_updates):
            lay.addWidget(c)
        btn_check = QPushButton("Check for updates now")
        btn_check.clicked.connect(lambda: win._check_for_updates(force=True))
        lay.addWidget(btn_check, 0, Qt.AlignLeft)
        # --- Optional AI Smart Select (BYOK) ---
        from ai_select import PROVIDERS as _PROVIDERS
        ai_title = QLabel("AI Smart Select (optional — bring your own key)")
        ai_title.setStyleSheet("font-weight:700; color:#fbbf24;")
        lay.addWidget(ai_title)
        ai_note = QLabel("Off by default. When enabled, Smart Select sends only the tickable app list "
                         "(package, label, size, tag — never your protected apps or device IDs) plus your "
                         "request text to the provider you choose, over HTTPS. Your key is stored only in "
                         "this PC's BloatOff settings and sent only to that provider.")
        ai_note.setWordWrap(True)
        ai_note.setStyleSheet("color:#a3a3a3; font-size:13px;")
        lay.addWidget(ai_note)
        self.chk_ai = QCheckBox("Enable AI Smart Select")
        self.chk_ai.setChecked(bool(win._ai_cfg.get("enabled")))
        lay.addWidget(self.chk_ai)
        form = QFormLayout()
        self.ai_provider = QComboBox()
        for key, preset in _PROVIDERS.items():
            self.ai_provider.addItem(preset["label"], key)
        _idx = self.ai_provider.findData(win._ai_cfg.get("provider", "openai"))
        if _idx >= 0:
            self.ai_provider.setCurrentIndex(_idx)
        self.ai_base = QLineEdit(win._ai_cfg.get("base", ""))
        self.ai_base.setPlaceholderText("Endpoint URL (auto-filled per provider)")
        self.ai_model = QLineEdit(win._ai_cfg.get("model", ""))
        self.ai_model.setPlaceholderText("Model name")
        self.ai_key = QLineEdit(win._ai_cfg.get("key", ""))
        self.ai_key.setEchoMode(QLineEdit.Password)
        self.ai_key.setPlaceholderText("Your API key (not needed for local LLM servers)")
        # Pasting a key clearly means intent to use AI — tick Enable for them.
        self.ai_key.textChanged.connect(
            lambda t: self.chk_ai.setChecked(True) if t.strip() else None)
        form.addRow(QLabel("Provider"), self.ai_provider)
        form.addRow(QLabel("Endpoint"), self.ai_base)
        form.addRow(QLabel("Model"), self.ai_model)
        form.addRow(QLabel("API key"), self.ai_key)
        lay.addLayout(form)

        def _preset_changed(i):
            preset = _PROVIDERS.get(self.ai_provider.itemData(i) or "openai", {})
            if preset:
                self.ai_base.setText(preset.get("base", ""))
                self.ai_model.setText(preset.get("model", ""))
        self.ai_provider.currentIndexChanged.connect(_preset_changed)
        btns = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        btns.accepted.connect(self._save)
        btns.rejected.connect(self.reject)
        lay.addWidget(btns)

    def _save(self):
        w = self.win
        w._opt_confirm = self.chk_confirm.isChecked()
        w._opt_autoscan = self.chk_autoscan.isChecked()
        w._opt_updates = self.chk_updates.isChecked()
        provider_key = self.ai_provider.currentData() or "openai"
        w._ai_cfg = {
            "enabled": self.chk_ai.isChecked(),
            "provider": provider_key,
            "key": self.ai_key.text().strip(),
            "model": self.ai_model.text().strip(),
            "base": self.ai_base.text().strip(),
        }
        try:
            w.store.set_setting("confirm_remove", "1" if w._opt_confirm else "0")
            w.store.set_setting("auto_scan", "1" if w._opt_autoscan else "0")
            w.store.set_setting("check_updates", "1" if w._opt_updates else "0")
            w.store.set_setting("ai_enabled", "1" if w._ai_cfg["enabled"] else "0")
            w.store.set_setting("ai_provider", provider_key)
            w.store.set_setting("ai_key", w._ai_cfg["key"])
            w.store.set_setting("ai_model", w._ai_cfg["model"])
            w.store.set_setting("ai_base", w._ai_cfg["base"])
        except Exception:  # noqa: BLE001
            pass
        w._refresh_smart_button()
        w.set_status("Settings saved.")
        self.accept()


class HistoryDialog(QDialog):
    """Past scans (aggregate rows saved locally at every scan)."""

    def __init__(self, scans, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Scan history")
        self.setWindowIcon(_app_icon())
        self.resize(560, 420)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(10)
        info = QLabel("Every scan BloatOff has run on this PC, newest first. "
                      "Counts are from scan time (removed apps may overwrite later scans).")
        info.setWordWrap(True)
        info.setStyleSheet("color:#a3a3a3;")
        lay.addWidget(info)
        lst = QListWidget()
        if not scans:
            lst.addItem("No scans yet — connect a phone and scan once.")
        for s in scans:
            import datetime as _dt
            when = _dt.datetime.fromtimestamp(s.get("created") or 0).strftime("%Y-%m-%d %H:%M")
            device = " ".join(x for x in (s.get("brand") or "", s.get("model") or "") if x) or "Phone"
            lst.addItem(f"{when}   ·   {device} (Android {s.get('android') or '?'})   ·   "
                        f"{s.get('total_apps', 0)} apps   ·   {s.get('waste_apps', 0)} waste "
                        f"({fmt_mb(s.get('waste_kb') or 0)})")
        lay.addWidget(lst, 1)
        btns = QDialogButtonBox(QDialogButtonBox.Close)
        btns.rejected.connect(self.reject)
        btns.accepted.connect(self.accept)
        lay.addWidget(btns)


class ProtectedDialog(QDialog):
    """Tick the apps you use daily. Ticked = protected forever (never removable).
    Saved locally on this PC only. Popular apps (WhatsApp, Facebook…) start pre-ticked."""

    def __init__(self, apps, protected, parent=None, preselect=None):
        super().__init__(parent)
        self.setWindowTitle("Apps I use — protect these")
        self.setWindowIcon(_app_icon())
        _screen = QApplication.primaryScreen().availableGeometry()
        self.resize(min(520, max(400, int(_screen.width() * 0.8))),
                    min(640, max(440, int(_screen.height() * 0.85))))
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(10)
        info = QLabel("Tick every app you use (WhatsApp, Facebook, Instagram, your games…). "
                      "Ticked apps are <b>locked</b> — BloatOff can never remove them, and "
                      "'Select all Safe' skips them. Unticked apps keep their SAFE / CAREFUL / KEEP tag.")
        info.setWordWrap(True)
        info.setStyleSheet("color:#a3a3a3;")
        lay.addWidget(info)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search your apps…")
        lay.addWidget(self.search)
        self.list = QListWidget()
        for app in sorted(apps, key=lambda a: a.pretty_label().lower()):
            it = QListWidgetItem(f"{app.pretty_label()}   ·   {app.package}")
            it.setData(Qt.UserRole, app.package)
            it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
            it.setCheckState(Qt.Checked if app.package in protected else Qt.Unchecked)
            self.list.addItem(it)
        if preselect:
            # The app the user had selected in the results table: tick it and
            # highlight it so one Save turns it into a protected MY APP.
            for i in range(self.list.count()):
                it = self.list.item(i)
                if it.data(Qt.UserRole) == preselect:
                    it.setCheckState(Qt.Checked)
                    self.list.setCurrentItem(it)
                    self.list.scrollToItem(it)
                    break
        self.search.textChanged.connect(self._apply_search)
        lay.addWidget(self.list, 1)
        self.lbl_count = QLabel("")
        self.lbl_count.setStyleSheet("color:#38bdf8; font-weight:700;")
        self.list.itemChanged.connect(lambda *_: self._update_count())
        lay.addWidget(self.lbl_count)
        self._update_count()
        btns = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        lay.addWidget(btns)

    def _apply_search(self, text):
        q = text.strip().lower()
        for i in range(self.list.count()):
            it = self.list.item(i)
            it.setHidden(bool(q) and q not in it.text().lower())

    def _update_count(self):
        n = sum(1 for i in range(self.list.count())
                if self.list.item(i).checkState() == Qt.Checked)
        tot = self.list.count()
        self.lbl_count.setText(f"{n} of {tot} apps protected")

    def protected_packages(self):
        return {self.list.item(i).data(Qt.UserRole) for i in range(self.list.count())
                if self.list.item(i).checkState() == Qt.Checked}


class DetectWorker(QThread):
    """Phone detection on a background thread — the UI must never freeze
    (Wi-Fi discovery / port scans can take tens of seconds)."""
    log = Signal(str)
    done = Signal(object)
    failed = Signal(str)

    def __init__(self, engine, picked_serial=None, parent=None):
        super().__init__(parent)
        self.engine = engine
        self.picked_serial = picked_serial

    def run(self):
        eng = self.engine
        try:
            if self.picked_serial:
                eng.serial = self.picked_serial
            try:
                eng.require_device()
            except Exception:
                self.log.emit("No USB phone — searching Wi-Fi for your paired phone…")
                ok, _addr = eng.discover_and_connect(
                    on_log=lambda m: self.log.emit(str(m)))
                if not ok:
                    raise
                eng.require_device()
            self.done.emit(eng.device_info())
        except Exception as e:  # noqa: BLE001
            self.failed.emit(str(e))


class AiSelectWorker(QThread):
    """BYOK AI request on a background thread — the UI never freezes on the network."""
    done = Signal(object, object)   # validated picks, {package: why}
    failed = Signal(str)

    def __init__(self, apps, text, cfg, parent=None):
        super().__init__(parent)
        self.apps = apps
        self.text = text
        self.cfg = cfg

    def run(self):
        from ai_select import AiError, ai_select
        try:
            picks, info = ai_select(self.apps, self.text, self.cfg)
            self.done.emit(picks, (info or {}).get("why", {}))
        except AiError as e:
            self.failed.emit(str(e))
        except Exception as e:  # noqa: BLE001
            self.failed.emit(str(e))


class AiReviewDialog(QDialog):
    """Shows the AI's answer per app — what it does and why it was picked —
    so the user can untick/filter before anything gets ticked."""

    def __init__(self, picks, why_map, provider_label, request, parent=None):
        super().__init__(parent)
        self.setWindowTitle("AI suggestions — review before ticking")
        self.setWindowIcon(_app_icon())
        self.resize(640, 520)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(12)
        info = QLabel(f"<b>{provider_label}</b> matched <b>{len(picks)}</b> apps for "
                      f"“{request}”. Each line says what the service does — untick anything you want to keep.")
        info.setWordWrap(True)
        info.setStyleSheet("color:#a3a3a3;")
        lay.addWidget(info)
        self.list = QListWidget()
        for a in picks:
            why = (why_map or {}).get(a.package, "") or (a.reason or "No description available.")
            tag = "MY APP" if a.protected else a.category.upper()
            text = f"{a.pretty_label()} — {why}  ({fmt_mb(a.size_kb)} · {tag})"
            it = QListWidgetItem(text)
            it.setData(Qt.UserRole, a.package)
            it.setToolTip(a.package)
            it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
            it.setCheckState(Qt.Checked)
            self.list.addItem(it)
        lay.addWidget(self.list, 1)
        btns = QHBoxLayout()
        btns.addStretch(1)
        btn_keep = QPushButton("Keep built-in picks instead")
        btn_keep.clicked.connect(self.reject)
        btn_tick = QPushButton("Tick selected apps")
        btn_tick.setObjectName("primary")
        btn_tick.clicked.connect(self.accept)
        btns.addWidget(btn_keep)
        btns.addWidget(btn_tick)
        lay.addLayout(btns)

    def selected_packages(self):
        return {self.list.item(i).data(Qt.UserRole) for i in range(self.list.count())
                if self.list.item(i).checkState() == Qt.Checked}


class _QrWorker(QThread):
    """Background: wait for phone to scan our QR (mDNS poll inside engine), then pair+connect."""

    status = Signal(str)
    done = Signal(bool, str)

    def __init__(self, callback, payload, parent=None):
        super().__init__(parent)
        self._callback = callback
        self._payload = payload

    def run(self):
        try:
            connected, msg = self._callback(
                self._payload,
                lambda m: self.status.emit(str(m)),
                lambda: self.isInterruptionRequested(),
            )
        except Exception as e:  # noqa: BLE001
            connected, msg = False, str(e)
        self.done.emit(bool(connected), msg)


class WirelessDialog(QDialog):
    """Wireless ADB connect: enter IP + pairing port/code from the phone, or just IP + connect port."""

    connected = Signal()

    def __init__(self, on_pair_connect, on_connect, on_disconnect, on_qr_pair=None, on_qr_generated=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Connect via Wi-Fi (Wireless ADB)")
        self.setWindowIcon(_app_icon())
        _screen = QApplication.primaryScreen().availableGeometry()
        self.resize(min(560, max(420, int(_screen.width() * 0.92))),
                    min(820, max(520, int(_screen.height() * 0.92))))
        self._on_pair_connect = on_pair_connect
        self._on_connect = on_connect
        self._on_disconnect = on_disconnect
        self._on_qr_pair = on_qr_pair
        self._on_qr_generated = on_qr_generated
        self._qr_worker = None
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 12, 16, 12)
        root.setSpacing(10)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        content = QWidget()
        content.setObjectName("page")
        lay = QVBoxLayout(content)
        lay.setSpacing(12)
        root.addWidget(scroll, 1)
        scroll.setWidget(content)
        info = QLabel(
            "On your phone: Settings → Developer options → <b>Wireless debugging ON</b>.<br>"
            "• <b>Step 1 — Pair (first time only):</b> tap 'Pair device with pairing code'. "
            "Copy the full <b>Pairing address</b> (like 192.168.1.100:37123 — port is usually 5 digits) "
            "and the 6-digit code. <b>Keep that popup OPEN</b> and press <b>1 · Pair</b> here quickly — "
            "closing the popup kills pairing ('protocol fault').<br>"
            "• <b>Step 2 — Connect:</b> after pairing succeeds the popup closes. "
            "Copy the <b>Connect address</b> from the main Wireless debugging screen "
            "(like 192.168.1.100:44553, different port) and press <b>Connect Only</b>.<br>"
            "• <b>Next times:</b> only Step 2 is needed. Phone and PC must be on the same Wi-Fi."
        )
        info.setWordWrap(True)
        info.setStyleSheet("color:#a3a3a3;")
        lay.addWidget(info)
        qr_box = QWidget()
        qr_box.setObjectName("card")
        ql = QVBoxLayout(qr_box)
        ql.setContentsMargins(14, 10, 14, 10)
        ql.setSpacing(8)
        q_title = QLabel("Easiest: scan QR with your phone")
        q_title.setStyleSheet("font-weight:700; color:#fbbf24;")
        q_help = QLabel("Press Generate QR, then on your phone open Wireless debugging → "
                        "'Pair device with QR code' and scan the code below with the phone camera. "
                        "Phone and PC on the same Wi-Fi. Keep this window open until connected.")
        q_help.setWordWrap(True)
        q_help.setStyleSheet("color:#a3a3a3;")
        self.qr_label = QLabel("QR code appears here")
        self.qr_label.setAlignment(Qt.AlignCenter)
        self.qr_label.setFixedSize(200, 200)
        self.qr_label.setStyleSheet(
            "background:#ffffff; color:#111111; border-radius:12px; font-size:14px; padding:10px;")
        qr_btns = QHBoxLayout()
        self.btn_gen_qr = QPushButton("Generate QR — scan with phone")
        self.btn_gen_qr.setObjectName("primary")
        self.btn_gen_qr.clicked.connect(self._generate_qr)
        self.btn_qr = QPushButton("Load QR image instead")
        self.btn_qr.clicked.connect(self._qr_pair)
        qr_btns.addWidget(self.btn_gen_qr)
        qr_btns.addWidget(self.btn_qr)
        ql.addWidget(q_title)
        ql.addWidget(q_help)
        ql.addWidget(self.qr_label, 0, Qt.AlignCenter)
        ql.addLayout(qr_btns)
        lay.addWidget(qr_box)
        # Manual method (collapsed by default — QR above is the easy path)
        self.chk_manual = QCheckBox("Other way: manual IP + pairing code")
        lay.addWidget(self.chk_manual)
        self.manual_widget = QWidget()
        manual_lay = QVBoxLayout(self.manual_widget)
        manual_lay.setContentsMargins(0, 4, 0, 0)
        manual_lay.setSpacing(8)
        form = QFormLayout()
        self.pair_addr_edit = QLineEdit()
        self.pair_addr_edit.setPlaceholderText("192.168.1.100:37123")
        self.code_edit = QLineEdit()
        self.code_edit.setPlaceholderText("6-digit code from phone")
        self.code_edit.setMaxLength(6)
        self.connect_addr_edit = QLineEdit()
        self.connect_addr_edit.setPlaceholderText("192.168.1.100:44553")
        for label, w in (("Pairing address (first time)", self.pair_addr_edit),
                         ("Pairing code (first time)", self.code_edit),
                         ("Connect address", self.connect_addr_edit)):
            form.addRow(QLabel(label), w)
        manual_lay.addLayout(form)
        manual_btns = QHBoxLayout()
        self.btn_pair = QPushButton("1 · Pair")
        self.btn_pair.setObjectName("primary")
        self.btn_pair.clicked.connect(self._pair_only)
        self.btn_connect = QPushButton("2 · Connect Only")
        self.btn_connect.clicked.connect(self._connect_only)
        self.btn_disconnect = QPushButton("Disconnect")
        self.btn_disconnect.clicked.connect(self._disconnect)
        for b in (self.btn_pair, self.btn_connect, self.btn_disconnect):
            manual_btns.addWidget(b)
        manual_lay.addLayout(manual_btns)
        self.manual_widget.setVisible(False)
        self.chk_manual.toggled.connect(self.manual_widget.setVisible)
        lay.addWidget(self.manual_widget)
        # Sticky footer (always visible, never cut off): status + Close
        self.status = QLabel("")
        self.status.setWordWrap(True)
        self.status.setStyleSheet("color:#fbbf24;")
        root.addWidget(self.status)
        footer = QHBoxLayout()
        footer.addStretch(1)
        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.reject)
        footer.addWidget(self.btn_close)
        root.addLayout(footer)

    def _valid_pair(self):
        from adb_engine import AdbEngine
        pair = AdbEngine.split_hostport(self.pair_addr_edit.text())
        if not pair or pair[1] is None:
            self.status.setText("Paste the full Pairing address from the popup, like 192.168.1.100:37123 (port is usually 5 digits — copy it exactly).")
            return None
        code = self.code_edit.text().strip()
        if len(code) != 6 or not code.isdigit():
            self.status.setText("Enter the 6-digit pairing code shown on your phone.")
            return None
        self.pair_addr_edit.setText(f"{pair[0]}:{pair[1]}")
        return pair[0], pair[1], code

    def _valid_connect(self):
        from adb_engine import AdbEngine
        conn = AdbEngine.split_hostport(self.connect_addr_edit.text())
        if not conn or conn[1] is None:
            self.status.setText("Paste the full Connect address from the phone's main Wireless debugging screen, like 192.168.1.100:44553 (IP and port together).")
            return None
        self.connect_addr_edit.setText(f"{conn[0]}:{conn[1]}")
        return conn

    def _generate_qr(self):
        if self._on_qr_generated is None:
            self.status.setText("QR pairing is not available in this build.")
            return
        try:
            from adb_engine import AdbEngine
            from qr_pair import payload_to_png
            payload, _service, _pw = AdbEngine.generate_qr_payload()
            png = payload_to_png(payload)
        except Exception as e:  # noqa: BLE001
            self.status.setText(str(e))
            self.status.setStyleSheet("color:#f87171;")
            return
        pix = QPixmap()
        if not pix.loadFromData(png):
            self.status.setText("Could not render QR image.")
            self.status.setStyleSheet("color:#f87171;")
            return
        self.qr_label.setPixmap(pix.scaled(185, 185, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        self.qr_label.setText("")
        if self._qr_worker is not None and self._qr_worker.isRunning():
            self._qr_worker.requestInterruption()
        self._qr_worker = _QrWorker(self._on_qr_generated, payload, self)
        self._qr_worker.status.connect(lambda m: self.status.setText(str(m)))
        self._qr_worker.done.connect(self._on_qr_generated_done)
        self.status.setStyleSheet("color:#fbbf24;")
        self.status.setText("QR ready — scan it with your phone camera now (Wireless debugging → Pair device with QR code)…")
        self._qr_worker.start()

    def _on_qr_generated_done(self, connected, msg):
        paired_only = (not connected) and msg.startswith("Paired")
        self.status.setText(msg)
        self.status.setStyleSheet("color:#fbbf24;" if (connected or paired_only) else "color:#f87171;")
        if connected:
            self.connected.emit()
            self.accept()
        elif paired_only:
            # Auto-open the manual connect step so the user only pastes one address.
            self.chk_manual.setChecked(True)
            self.connect_addr_edit.setFocus()

    def reject(self):
        if self._qr_worker is not None and self._qr_worker.isRunning():
            self._qr_worker.requestInterruption()
        super().reject()

    def _qr_pair(self):
        if self._on_qr_pair is None:
            self.status.setText("QR pairing is not available in this build.")
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "Select QR screenshot from your phone", "",
            "Images (*.png *.jpg *.jpeg *.webp)")
        if not path:
            return
        self._busy("Reading QR code…")
        try:
            from qr_pair import decode_qr_image
            payload = decode_qr_image(path)
        except Exception as e:  # noqa: BLE001
            self.status.setText(str(e))
            self.status.setStyleSheet("color:#f87171;")
            return
        self._busy("QR read. Finding your phone on Wi-Fi…")
        try:
            connected, msg = self._on_qr_pair(payload, lambda m: self.status.setText(str(m)))
        except Exception as e:  # noqa: BLE001
            connected, msg = False, str(e)
        self.status.setText(msg)
        is_paired_msg = msg.startswith("Paired")
        self.status.setStyleSheet("color:#fbbf24;" if (connected or is_paired_msg) else "color:#f87171;")
        if connected:
            self.connected.emit()
            self.accept()
        elif is_paired_msg:
            self.chk_manual.setChecked(True)
            self.connect_addr_edit.setFocus()

    def _busy(self, text):
        self.status.setText(text)
        QApplication.processEvents()

    def _pair_only(self):
        v = self._valid_pair()
        if not v:
            return
        self._busy("Pairing… keep the popup OPEN on your phone…")
        ok, msg = self._on_pair_connect(*v)
        if ok:
            self.status.setText("Paired! Now copy the Connect address from the main Wireless debugging screen and press Connect Only.")
            self.status.setStyleSheet("color:#fbbf24;")
            self.btn_pair.setText("Paired")
            self.btn_pair.setEnabled(False)
        else:
            hint = ""
            if "protocol fault" in (msg or "").lower():
                hint = (" Pairing window closed/expired or port copied wrong — tap "
                        "'Pair device with pairing code' again, keep popup OPEN, copy the full "
                        "address exactly (5-digit port), then press Pair quickly.")
            self.status.setText("Pairing failed: " + (msg or "") + hint)
            self.status.setStyleSheet("color:#f87171;")

    def _connect_only(self):
        v = self._valid_connect()
        if not v:
            return
        self._busy("Connecting…")
        ok, msg = self._on_connect(*v)
        self.status.setText(("Connected! " + msg) if ok else ("Connect failed: " + msg))
        self.status.setStyleSheet("color:#fbbf24;" if ok else "color:#f87171;")
        if ok:
            self.connected.emit()
            self.accept()

    def _disconnect(self):
        v = self._valid_connect()
        if not v:
            return
        self._busy("Disconnecting…")
        ok, msg = self._on_disconnect(*v)
        self.status.setText(msg or "Disconnected.")


class CheckDelegate(QStyledItemDelegate):
    """Custom checkbox column: big rounded box, amber fill + black tick when checked.
    Editor disabled here — MainWindow._on_table_clicked handles toggling."""

    def paint(self, painter, option, index):
        if index.column() != 0:
            super().paint(painter, option, index)
            return
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        checked = index.data(Qt.CheckStateRole) == Qt.Checked
        selectable = index.model().items[index.row()].category != "keep" if hasattr(index.model(), "items") else True
        # proxy index -> source item via model row() already source-mapped by view for delegate? use item from data package col
        size = 20
        x = option.rect.x() + (option.rect.width() - size) // 2
        y = option.rect.y() + (option.rect.height() - size) // 2
        from PySide6.QtCore import QRectF
        rect = QRectF(x, y, size, size)
        if checked:
            painter.setBrush(QColor("#f59e0b"))
            painter.setPen(QColor("#f59e0b"))
        else:
            painter.setBrush(QColor("#111111"))
            painter.setPen(QPen(QColor("#78716c"), 2))
        painter.drawRoundedRect(rect, 5, 5)
        if checked:
            pen = QPen(QColor("#000000"), 3)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            painter.setPen(pen)
            tick = QPainterPath()
            tick.moveTo(x + 4, y + 10)
            tick.lineTo(x + 9, y + 15)
            tick.lineTo(x + 16, y + 5)
            painter.drawPath(tick)
        painter.restore()

    def editorEvent(self, event, model, option, index):
        return False  # toggling handled by table.clicked handler


class PhoneHero(QWidget):
    """Animated phone illustration: pulsing rings + gentle bob. Green check when connected."""

    def __init__(self):
        super().__init__()
        self.setFixedSize(210, 250)
        self.connected = False
        self.model_text = ""
        self._t = 0.0
        self._timer = QTimer(self)
        self._timer.setInterval(40)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    def set_connected(self, connected, model_text=""):
        self.connected = connected
        self.model_text = model_text
        self.update()

    def _tick(self):
        self._t = (self._t + 0.03) % 1.0
        self.update()

    def paintEvent(self, event):
        import math
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        cx, cy = self.width() // 2, self.height() // 2 - 8
        bob = 4 * math.sin(self._t * 6.2831)
        # pulse rings
        for i in range(3):
            frac = (self._t + i / 3.0) % 1.0
            r = 55 + frac * 75
            col = QColor("#f59e0b" if self.connected else "#525252")
            col.setAlpha(int(120 * (1 - frac)))
            p.setPen(Qt.PenStyle.SolidLine)
            from PySide6.QtGui import QPen
            pen = QPen(col, 2)
            p.setPen(pen)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(int(cx - r), int(cy - r * 0.92), int(r * 2), int(r * 1.84))
        # USB cable
        cable = QPainterPath()
        cable.moveTo(cx, cy + 92 + bob)
        cable.cubicTo(cx - 30, cy + 130, cx + 30, cy + 140, cx, self.height() - 4)
        p.setPen(QColor("#525252"))
        p.drawPath(cable)
        # phone body
        x, y, w, h = cx - 46, cy - 92 + int(bob), 92, 184
        grad = QLinearGradient(x, y, x, y + h)
        if self.connected:
            grad.setColorAt(0, "#451a03")
            grad.setColorAt(1, "#000000")
        else:
            grad.setColorAt(0, "#262626")
            grad.setColorAt(1, "#000000")
        p.setBrush(grad)
        p.setPen(QColor("#737373"))
        p.drawRoundedRect(x, y, w, h, 14, 14)
        # screen
        p.setBrush(QColor("#000000"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(x + 8, y + 22, w - 16, h - 44, 8, 8)
        # notch
        p.setBrush(QColor("#404040"))
        p.drawRoundedRect(cx - 12, y + 6, 24, 6, 3, 3)
        if self.connected:
            # check mark
            p.setPen(QColor("#fbbf24"))
            from PySide6.QtGui import QPen
            pen = QPen(QColor("#fbbf24"), 5)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            p.setPen(pen)
            p.setBrush(Qt.BrushStyle.NoBrush)
            check = QPainterPath()
            check.moveTo(cx - 20, cy + int(bob) + 2)
            check.lineTo(cx - 6, cy + int(bob) + 16)
            check.lineTo(cx + 22, cy + int(bob) - 16)
            p.drawPath(check)
            if self.model_text:
                p.setPen(QColor("#a3a3a3"))
                f = QFont()
                f.setPointSize(9)
                p.setFont(f)
                p.drawText(x, int(cy + 38 + bob), w, 16, Qt.AlignCenter, self.model_text[:18])
        else:
            p.setPen(QColor("#737373"))
            f = QFont()
            f.setPointSize(10)
            p.setFont(f)
            p.drawText(x, int(cy + bob), w, 18, Qt.AlignCenter, "waiting…")
        p.end()


# ---------------------------------------------------------------- window
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("BloatOff — Remove phone bloat from your PC")
        self.setWindowIcon(_app_icon())
        self.resize(1120, 740)
        self.setMinimumSize(820, 560)
        _geo = QApplication.primaryScreen().availableGeometry()
        self.move(_geo.center() - self.rect().center())
        self.setStyleSheet(QSS)
        self.db = BloatDB(os.path.join(os.path.dirname(os.path.abspath(__file__)), "bloatdb"))
        self.store = Store()
        self._opt_confirm = self.store.get_setting("confirm_remove", "1") != "0"
        self._opt_autoscan = self.store.get_setting("auto_scan", "1") != "0"
        self._opt_updates = self.store.get_setting("check_updates", "1") != "0"
        self._update_checker = None
        # Optional AI Smart Select (BYOK): off unless the user enables it.
        self._ai_cfg = {
            "enabled": self.store.get_setting("ai_enabled", "0") == "1",
            "provider": self.store.get_setting("ai_provider", "openai") or "openai",
            "key": self.store.get_setting("ai_key", "") or "",
            "model": self.store.get_setting("ai_model", "") or "",
            "base": self.store.get_setting("ai_base", "") or "",
        }
        self._ai_consent = False  # per-session: shown once before first AI request
        self.engine = None
        self.device = None
        self.scan_id = 0
        self.apps = []
        self.model = AppTableModel()
        self.proxy = AppFilterProxy(self.model)
        self.scan_worker = None
        self.action_worker = None
        self._build_ui()
        self._connect_model_signals()
        self._refresh_smart_button()
        if self._opt_updates:
            self._check_for_updates()

    def real_engine(self):
        from adb_engine import AdbEngine
        return AdbEngine(on_log=lambda m: self.lbl_warn.setText(str(m)))

    # -- UI construction ---------------------------------------------------
    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        self.stack = QStackedWidget()
        root.addWidget(self.stack)
        self.connect_page = self._connect_page()
        self.scan_page = self._scan_page()
        self.results_page = self._results_page()
        for p in (self.connect_page, self.scan_page, self.results_page):
            self.stack.addWidget(p)
        self.status_label = QLabel("Ready.")
        root.addWidget(self.status_label)

    def _connect_page(self):
        w = QWidget()
        w.setObjectName("page")
        outer = QHBoxLayout(w)
        outer.setContentsMargins(24, 20, 24, 20)
        outer.addStretch(1)
        centre = QWidget()
        centre.setMaximumWidth(920)
        lay = QVBoxLayout(centre)
        lay.setSpacing(16)
        outer.addWidget(centre, 1)
        outer.addStretch(1)
        header = QHBoxLayout()
        header.setSpacing(20)
        left = QVBoxLayout()
        left.setSpacing(8)
        # Logo (contains the BloatOff wordmark itself) — no separate text title.
        # Scaled-contents + preferred policy: the image always fits its allocated
        # rect, so it can never paint over the subtitle below it.
        logo = QLabel()
        logo.setAccessibleName("BloatOff")
        logo.setObjectName("title")
        _pix = QPixmap(_asset_path("bloat-off-logo.png"))
        if not _pix.isNull():
            logo.setPixmap(_pix.scaled(120, 120, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            logo.setScaledContents(True)
            logo.setMaximumSize(120, 120)
            logo.setMinimumSize(0, 0)
            logo.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
            logo.setAlignment(Qt.AlignLeft | Qt.AlignTop)
            left.addWidget(logo)
            left.addSpacing(10)
        sub = QLabel("Your new phone came full of waste apps. Connect it here, "
                     "see every bloat app, remove them in minutes — safely, with restore.")
        sub.setWordWrap(True)
        sub.setMaximumWidth(460)
        sub.setStyleSheet("color:#a3a3a3; font-size:15px;")
        left.addWidget(sub)
        left.addStretch(1)
        header.addLayout(left, 1)
        self.phone_hero = PhoneHero()
        header.addWidget(self.phone_hero)
        lay.addLayout(header)
        card = QWidget()
        card.setObjectName("card")
        cl = QFormLayout(card)
        self.lbl_device = QLabel("No phone detected yet.")
        self.lbl_device.setStyleSheet("color:#fbbf24; font-weight:700;")
        self.lbl_brand = QLabel("—")
        self.lbl_model = QLabel("—")
        self.lbl_android = QLabel("—")
        self.lbl_storage = QLabel("—")
        self.device_combo = QComboBox()
        self.device_combo.setToolTip("Connected devices found by ADB. 'Auto' picks Wi-Fi/real phones first; "
                                      "choose a serial to always use that specific device.")
        self.device_combo.addItem("Auto — pick for me", "")
        for name, widget in (("Phone", self.lbl_device), ("Brand", self.lbl_brand),
                             ("Model", self.lbl_model), ("Android", self.lbl_android),
                             ("Storage", self.lbl_storage), ("Device", self.device_combo)):
            cl.addRow(QLabel(name), widget)
        lay.addWidget(card)
        self.storage_bar = QProgressBar()
        self.storage_bar.setObjectName("storageBar")
        self.storage_bar.setRange(0, 100)
        self.storage_bar.setValue(0)
        self.storage_bar.setFormat("Storage usage appears after you detect your phone")
        self.storage_bar.setMaximumHeight(18)
        lay.addWidget(self.storage_bar)
        row = QHBoxLayout()
        self.btn_detect = QPushButton("1 · Detect My Phone")
        self.btn_detect.clicked.connect(self.detect_phone)
        self.btn_scan = QPushButton("2 · Scan My Phone")
        self.btn_scan.setObjectName("primary")
        self.btn_scan.setEnabled(False)
        self.btn_scan.clicked.connect(self.start_scan)
        row.addWidget(self.btn_detect)
        self.btn_wifi = QPushButton("Connect via Wi-Fi")
        self.btn_wifi.setToolTip("Wireless ADB: enter IP + port shown on your phone")
        self.btn_wifi.clicked.connect(self.open_wireless)
        row.addWidget(self.btn_wifi)
        row.addWidget(self.btn_scan)
        lay.addLayout(row)
        self.lbl_warn = QLabel("")
        self.lbl_warn.setStyleSheet("color:#f59e0b;")
        self.lbl_warn.setWordWrap(True)
        lay.addWidget(self.lbl_warn)
        steps = QHBoxLayout()
        for num, text in (
            ("1", "Plug USB cable"),
            ("2", "Build number ×7 → Developer Options ON"),
            ("3", "USB debugging ON → tap Allow on phone"),
        ):
            card_step = QWidget()
            card_step.setObjectName("card")
            sl = QVBoxLayout(card_step)
            sl.setContentsMargins(14, 10, 14, 10)
            n = QLabel(f"Step {num}")
            n.setStyleSheet("color:#fbbf24; font-weight:700; font-size:13px;")
            body = QLabel(text)
            body.setWordWrap(True)
            sl.addWidget(n)
            sl.addWidget(body)
            steps.addWidget(card_step, 1)
        lay.addLayout(steps)
        help_text = QLabel("adb not found? Run once:  python download_adb.py   •   All your data stays on this PC — nothing is uploaded.")
        help_text.setWordWrap(True)
        help_text.setStyleSheet("color:#a3a3a3;")
        lay.addWidget(help_text)
        row2 = QHBoxLayout()
        self.btn_history = QPushButton("History…")
        self.btn_history.setToolTip("Past scans saved on this PC")
        self.btn_history.clicked.connect(self.show_history)
        self.btn_settings = QPushButton("Settings…")
        self.btn_settings.setToolTip("Preferences + check for updates")
        self.btn_settings.clicked.connect(lambda: SettingsDialog(self, self).exec())
        row2.addWidget(self.btn_history)
        row2.addWidget(self.btn_settings)
        row2.addStretch(1)
        credit = QLabel("Developed by JOJIN JOHN")
        credit.setStyleSheet("color:#f59e0b; font-weight:700; font-size:14px;")
        row2.addWidget(credit)
        row2.addStretch(1)
        lay.addLayout(row2)
        lay.insertStretch(0, 1)
        lay.addStretch(1)
        # Scrollable page: on short windows the content scrolls instead of
        # being squeezed (which caused the logo/subtitle overlap).
        scroll = QScrollArea()
        scroll.setObjectName("page")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setWidget(w)
        return scroll

    def _scan_page(self):
        w = QWidget()
        w.setObjectName("page")
        lay = QVBoxLayout(w)
        lay.setContentsMargins(40, 30, 40, 30)
        lay.setSpacing(14)
        self.scan_banner = QLabel("Scanning… keep the phone connected.")
        lay.addWidget(self.scan_banner)
        self.scan_step = QLabel("Starting…")
        self.scan_step.setStyleSheet("font-size:18px; font-weight:700;")
        lay.addWidget(self.scan_step)
        self.scan_progress = QProgressBar()
        self.scan_progress.setRange(0, 0)  # indeterminate busy bar
        lay.addWidget(self.scan_progress)
        self.scan_count = QLabel("0 apps found")
        lay.addWidget(self.scan_count)
        self.scan_log = QPlainTextEdit()
        self.scan_log.setReadOnly(True)
        lay.addWidget(self.scan_log, 1)
        row = QHBoxLayout()
        self.btn_home_scan = QPushButton("← Home")
        self.btn_home_scan.setToolTip("Stop and go back to the home / connect screen")
        self.btn_home_scan.clicked.connect(self.go_home_from_scan)
        row.addWidget(self.btn_home_scan)
        self.btn_copy_log = QPushButton("Copy Log")
        self.btn_copy_log.setToolTip("Copy everything shown in the log above to the clipboard — "
                                      "paste it anywhere to share what was done")
        self.btn_copy_log.clicked.connect(self.copy_log)
        row.addWidget(self.btn_copy_log)
        self.btn_save_log = QPushButton("Save Log…")
        self.btn_save_log.setToolTip("Save the log above as a .txt file")
        self.btn_save_log.clicked.connect(self.save_log)
        row.addWidget(self.btn_save_log)
        row.addStretch(1)
        self.btn_back_results = QPushButton("← Back to Results")
        self.btn_back_results.setObjectName("primary")
        self.btn_back_results.setToolTip("Job finished — go back to the results list")
        self.btn_back_results.setEnabled(False)  # enabled when a remove/restore job finishes
        self.btn_back_results.clicked.connect(lambda: self._show_page(self.results_page))
        row.addWidget(self.btn_back_results)
        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.clicked.connect(self.cancel_worker)
        row.addWidget(self.btn_cancel)
        lay.addLayout(row)
        return w

    def _results_page(self):
        w = QWidget()
        w.setObjectName("page")
        lay = QVBoxLayout(w)
        lay.setContentsMargins(24, 18, 24, 18)
        lay.setSpacing(12)
        head = QHBoxLayout()
        title = QLabel("Scan Results")
        title.setStyleSheet("font-size:22px; font-weight:700;")
        head.addWidget(title)
        head.addStretch(1)
        self.btn_home_results = QPushButton("← Home")
        self.btn_home_results.setToolTip("Back to the home / connect screen")
        self.btn_home_results.clicked.connect(lambda: self._show_page(self.connect_page))
        head.addWidget(self.btn_home_results)
        self.btn_rescan = QPushButton("↻ Refresh")
        self.btn_rescan.setToolTip("Re-scan the phone now — refreshes sizes, tags and status for every app")
        self.btn_rescan.clicked.connect(self.start_scan)
        head.addWidget(self.btn_rescan)
        lay.addLayout(head)

        hero = QWidget()
        hero.setObjectName("heroCard")
        hl = QHBoxLayout(hero)
        hl.setContentsMargins(16, 12, 16, 12)
        hl.setSpacing(12)
        self.hero_big = QLabel("—")
        self.hero_big.setObjectName("heroBig")
        self.hero_sub = QLabel("waste apps")
        self.hero_sub.setWordWrap(True)
        self.hero_gb = QLabel("")
        self.hero_gb.setObjectName("heroGb")
        hl.addWidget(self.hero_big)
        hl.addWidget(self.hero_gb)
        hl.addWidget(self.hero_sub)
        hl.addStretch(1)
        self.hero_freed = QLabel("")
        self.hero_freed.setStyleSheet("color:#fbbf24; font-weight:700;")
        hl.addWidget(self.hero_freed)
        lay.addWidget(hero)

        filters = QHBoxLayout()
        self.filter_group = QButtonGroup(self)
        for key, text in (("all", "All"), ("safe", "Safe"), ("careful", "Careful"), ("keep", "Keep"), ("myapps", "My Apps")):
            b = QPushButton(text)
            b.setCheckable(True)
            b.setChecked(key == "all")
            b.clicked.connect(lambda _=False, k=key: self.set_filter(k))
            self.filter_group.addButton(b)
            filters.addWidget(b)
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Search apps by name or package…")
        self.search_box.setToolTip("Ctrl+F to jump here")
        self.search_box.setAccessibleName("Search apps")
        self.search_box.textChanged.connect(self._on_search)
        filters.addWidget(self.search_box, 1)
        self.btn_sort = QPushButton("Sort by Size")
        self.btn_sort.setCheckable(True)
        self.btn_sort.toggled.connect(lambda on: self.proxy.sort(3, Qt.DescendingOrder if on else Qt.AscendingOrder))
        filters.addWidget(self.btn_sort)
        lay.addLayout(filters)

        use_row = QHBoxLayout()
        use_info = QLabel("Apps you use daily (WhatsApp, Facebook…) can never be removed — "
                          "select an app, press Choose, Save. Or right-click one app → protect it:")
        use_info.setStyleSheet("color:#a3a3a3;")
        use_row.addWidget(use_info)
        self.btn_choose_used = QPushButton("Choose apps I use…")
        self.btn_choose_used.setToolTip("Opens your 'apps I use' list with the currently selected app "
                                          "already ticked — press Save to lock it as MY APP. "
                                          "Ticked apps can never be selected or removed. Saved on this PC only.")
        self.btn_choose_used.clicked.connect(self.choose_used_apps)
        use_row.addWidget(self.btn_choose_used)
        use_row.addStretch(1)
        lay.addLayout(use_row)

        smart_row = QHBoxLayout()
        smart_label = QLabel("Smart Select:")
        smart_label.setStyleSheet("color:#a3a3a3; font-weight:700;")
        smart_row.addWidget(smart_label)
        self.smart_box = QLineEdit()
        self.smart_box.setPlaceholderText(
            'Describe what to remove — e.g. "games over 50 MB", "samsung ads junk except clock", "all safe bloat"')
        self.smart_box.setToolTip("Plain-English requests: categories (games, social, ads…), brands "
                                   "(samsung, xiaomi…), sizes (over 100 MB), exclusions (except/keep …). "
                                   "Only tickable SAFE/CAREFUL apps are ever selected — protected apps stay locked.")
        self.smart_box.returnPressed.connect(self.smart_select)
        smart_row.addWidget(self.smart_box, 1)
        self.btn_smart = QPushButton("Smart Select")
        self.btn_smart.setToolTip("Ticks every matching removable app. You review before pressing Remove Selected.")
        self.btn_smart.clicked.connect(self.smart_select)
        smart_row.addWidget(self.btn_smart)
        lay.addLayout(smart_row)

        split = QSplitter(Qt.Horizontal)
        self.table = QTableView()
        self.table.setModel(self.proxy)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSortingEnabled(True)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(36)
        hdr = self.table.horizontalHeader()
        hdr.setStretchLastSection(False)
        hdr.setSectionResizeMode(0, QHeaderView.Fixed)       # checkbox
        hdr.setSectionResizeMode(1, QHeaderView.Interactive)  # App
        hdr.setSectionResizeMode(2, QHeaderView.Stretch)      # Package fills leftover
        for col in (3, 4, 5, 6):
            hdr.setSectionResizeMode(col, QHeaderView.Fixed)
        for col, width in ((0, 40), (1, 210), (3, 95), (4, 78), (5, 102), (6, 92)):
            self.table.setColumnWidth(col, width)
        hdr.setSortIndicator(3, Qt.DescendingOrder)  # Size column, not checkbox column
        hdr.setToolTip("Size = APK file size only. App data/cache is not counted, so space freed after removal can differ.")
        self.table.setItemDelegateForColumn(0, CheckDelegate(self.table))
        self.table.selectionModel().selectionChanged.connect(self._on_select)
        self.table.clicked.connect(self._on_table_clicked)
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._on_row_context_menu)
        split.addWidget(self.table)
        self.detail = QLabel(
            "<b>App details</b><br><br>Select any app to see why it is tagged.<br><br>"
            "<font color=\"#7dd3fc\"><b>SAFE</b></font> — known bloat. Safe to remove.<br>"
            "<font color=\"#f59e0b\"><b>CAREFUL</b></font> — probably bloat, but check first.<br>"
            "<font color=\"#f87171\"><b>KEEP</b></font> — essential, or installed by you.<br>"
            "<font color=\"#38bdf8\"><b>MY APP</b></font> — you use this. Locked, never removed.<br><br>"
            "<b>Right-click any app → “I use this — protect it”</b> to lock it forever.<br>"
            "Every removal is backed up first. Restore All brings everything back."
        )
        self.detail.setWordWrap(True)
        self.detail.setAlignment(Qt.AlignTop)
        self.detail.setObjectName("card")
        self.detail.setMinimumWidth(240)
        self.detail.setMaximumWidth(300)
        split.addWidget(self.detail)
        split.setSizes([820, 280])
        split.setCollapsible(0, False)
        lay.addWidget(split, 1)

        bottom = QHBoxLayout()
        self.lbl_selected = QLabel("0 selected")
        bottom.addWidget(self.lbl_selected)
        self.btn_select_safe = QPushButton("Select all Safe")
        self.btn_select_safe.setToolTip("Tick every SAFE app except apps you protected ('My Apps')")
        self.btn_select_safe.clicked.connect(self.model.select_safe)
        bottom.addWidget(self.btn_select_safe)
        self.btn_unselect_all = QPushButton("Unselect All")
        self.btn_unselect_all.setToolTip("Untick every selected app — nothing will be removed")
        self.btn_unselect_all.clicked.connect(self.model.clear_selection)
        bottom.addWidget(self.btn_unselect_all)
        self.btn_export = QPushButton("Export…")
        self.btn_export.setToolTip("Save the full results list as CSV or Text (package, tag, size, status, reason)")
        self.btn_export.clicked.connect(self.export_results)
        bottom.addWidget(self.btn_export)
        bottom.addStretch(1)
        self.btn_restore = QPushButton("Restore All Removed")
        self.btn_restore.clicked.connect(self.restore_all)
        bottom.addWidget(self.btn_restore)
        self.btn_remove = QPushButton("Remove Selected")
        self.btn_remove.setObjectName("danger")
        self.btn_remove.setToolTip("Backup is saved first. Ctrl+Enter")
        self.btn_remove.clicked.connect(self.confirm_remove)
        bottom.addWidget(self.btn_remove)
        lay.addLayout(bottom)
        # Keyboard shortcuts (desktop UX guideline: visible focus + mnemonics)
        QShortcut(QKeySequence("Ctrl+F"), self, activated=self.search_box.setFocus)
        QShortcut(QKeySequence("Ctrl+Enter"), self, activated=self.confirm_remove)
        QShortcut(QKeySequence("F5"), self, activated=self.start_scan)
        self.btn_detect.setToolTip("Find the connected phone via ADB")
        self.btn_scan.setToolTip("Scan all apps on the phone (fast, batched)")
        self.btn_restore.setToolTip("Bring back every app removed in previous runs")
        return w

    # -- flows -------------------------------------------------------------
    def open_wireless(self):
        def do_pair_connect(ip, pair_port, code):
            return self.real_engine().pair(ip, pair_port, code)

        def do_connect(ip, port):
            return self.real_engine().connect(ip, port)

        def do_disconnect(ip, port):
            return self.real_engine().disconnect(ip, port)

        def do_qr(payload, log):
            return self.real_engine().pair_with_qr(payload, on_log=log)

        def do_qr_generated(payload, log, should_cancel):
            return self.real_engine().pair_with_generated_qr(payload, on_log=log, should_cancel=should_cancel)

        dlg = WirelessDialog(do_pair_connect, do_connect, do_disconnect, do_qr, do_qr_generated, self)
        dlg.connected.connect(self._detect_and_scan)
        dlg.exec()

    def _detect_and_scan(self):
        """Auto-flow after Wi-Fi connect: detect phone, then go straight to scanning."""
        self._auto_scan_after_detect = True
        self.detect_phone()

    def detect_phone(self):
        """Start background detection (UI stays responsive the whole time)."""
        if getattr(self, "_detect_worker", None) is not None and self._detect_worker.isRunning():
            return
        self.btn_detect.setText("Detecting your phone…")
        self.btn_detect.setEnabled(False)
        if self.engine is None:
            self.engine = self.real_engine()
        self._populate_device_combo()
        picked = self.device_combo.currentData() or None
        self._detect_worker = DetectWorker(self.engine, picked, self)
        _w = self._detect_worker  # identity guard vs stale workers
        self._detect_worker.log.connect(
            lambda m, w=_w: self.lbl_warn.setText(str(m)) if self._detect_worker is w else None)
        self._detect_worker.done.connect(
            lambda info, w=_w: self._on_detect_done(info) if self._detect_worker is w else None)
        self._detect_worker.failed.connect(
            lambda msg, w=_w: self._on_detect_failed(msg) if self._detect_worker is w else None)
        self._detect_worker.start()

    def _on_detect_failed(self, msg):
        self.device = None
        self.lbl_warn.setText(str(msg))
        self.lbl_device.setText("No phone detected.")
        self.lbl_device.setStyleSheet("color:#f87171; font-weight:700;")
        self.btn_scan.setEnabled(False)
        self.btn_detect.setText("1 · Detect My Phone")
        self.btn_detect.setEnabled(True)
        if hasattr(self, "phone_hero"):
            self.phone_hero.set_connected(False)

    def _on_detect_done(self, info):
        self._populate_device_combo()
        self.device = info
        self.lbl_warn.setText("")
        brand_raw = (info.get("brand", "") or "").strip()
        brand_disp = (brand_raw[:1].upper() + brand_raw[1:]) if brand_raw else "—"
        self.lbl_device.setText(f"{brand_disp} {info.get('model','')}".strip() or "Phone connected")
        self.lbl_device.setStyleSheet("color:#fbbf24; font-weight:700;")
        self.lbl_brand.setText(brand_disp)
        self.lbl_model.setText(info.get("model", "—"))
        self.lbl_android.setText(f"{info.get('android','—')} (API {info.get('sdk','—')})")
        total_kb = _info_kb(info, "storage_total_kb", "storage_total")
        used_kb = _info_kb(info, "storage_used_kb", "storage_used")
        free_kb = _info_kb(info, "storage_free_kb", "") or max(total_kb - used_kb, 0)
        if total_kb:
            self.lbl_storage.setText(
                f"{fmt_storage(used_kb)} used · {fmt_storage(free_kb)} free · {fmt_storage(total_kb)} total")
        else:
            self.lbl_storage.setText("—")
        self.btn_scan.setEnabled(True)
        self.btn_detect.setText("1 · Detect My Phone")
        self.btn_detect.setEnabled(True)
        if hasattr(self, "phone_hero"):
            self.phone_hero.set_connected(True, info.get("model", ""))
        pct = int(info.get("storage_pct") or 0)
        if not pct and total_kb:
            pct = round(used_kb * 100 / total_kb)
        if pct:
            self.storage_bar.setValue(pct)
            self.storage_bar.setFormat(
                f"{fmt_storage(used_kb)} used of {fmt_storage(total_kb)} ({pct}%) · {fmt_storage(free_kb)} free")
        _bkey = brand_key_from(info.get("brand", ""), info.get("model", ""))
        _brand_n = len(self.db.brands.get(_bkey, []))
        if _brand_n:
            self.set_status(f"Phone detected. Using the {brand_disp} bloat list ({_brand_n} brand packages + UAD base) — ready to scan.")
        else:
            self.set_status(f"Phone detected. Using the generic + UAD bloat list — ready to scan.")
        if getattr(self, "_auto_scan_after_detect", False):
            self._auto_scan_after_detect = False
            if self._opt_autoscan:
                # Brief pause so the connected animation + device details are visible, then auto-scan.
                self.set_status("Connected! Starting scan…")
                QTimer.singleShot(900, self.start_scan)
            else:
                self.set_status("Connected — press Scan My Phone when you're ready.")

    def _any_worker_running(self):
        return any(w is not None and w.isRunning()
                   for w in (getattr(self, "scan_worker", None), getattr(self, "action_worker", None),
                             getattr(self, "_detect_worker", None)))

    def _cancel_and_wait_workers(self):
        """One job at a time: stop any running scan/remove/restore/detect worker and
        disconnect its signals so stale log lines can never mix into a new job."""
        _workers = (getattr(self, "scan_worker", None), getattr(self, "action_worker", None),
                    getattr(self, "_detect_worker", None), getattr(self, "_ai_worker", None))
        for w in _workers:
            if w is not None and w.isRunning():
                w.requestInterruption()
        for w in _workers:
            if w is not None and w.isRunning():
                w.wait(1500)
            if w is not None:
                for sig in (getattr(w, "log", None), getattr(w, "step", None),
                            getattr(w, "app_found", None), getattr(w, "done", None),
                            getattr(w, "failed", None), getattr(w, "item_done", None),
                            getattr(w, "finished_all", None)):
                    if sig is not None:
                        try:
                            sig.disconnect()
                        except Exception:  # noqa: BLE001
                            pass

    def _set_results_busy(self, busy):
        for b in (getattr(self, "btn_rescan", None), getattr(self, "btn_remove", None),
                  getattr(self, "btn_restore", None), getattr(self, "btn_select_safe", None),
                  getattr(self, "btn_unselect_all", None), getattr(self, "btn_export", None)):
            if b is not None:
                b.setEnabled(not busy)

    def start_scan(self):
        if self.engine is None:
            self.detect_phone()
            if self.engine is None:
                return
        self._cancel_and_wait_workers()  # never overlap with a running remove/restore
        self._job_started()
        self.model.clear()
        self.apps = []
        self.scan_banner.setText("Scanning… keep the phone connected.")
        self._show_page(self.scan_page)
        self.scan_log.clear()
        self.scan_count.setText("0 apps found")
        from adb_engine import AdbEngine
        self.engine = AdbEngine()
        self.scan_worker = ScanWorker(self.engine, self.db)
        _w = self.scan_worker  # identity guard: stale workers can never write to the UI
        self.scan_worker.log.connect(lambda m, w=_w: self._scan_log(m) if self.scan_worker is w else None)
        self.scan_worker.step.connect(lambda s, w=_w: self.scan_step.setText(s) if self.scan_worker is w else None)
        self.scan_worker.app_found.connect(lambda a, w=_w: self._on_app_found(a) if self.scan_worker is w else None)
        self.scan_worker.done.connect(lambda i, a, w=_w: self._on_scan_done(i, a) if self.scan_worker is w else None)
        self.scan_worker.failed.connect(lambda m, w=_w: self._on_scan_failed(m) if self.scan_worker is w else None)
        self._set_results_busy(True)
        self.scan_worker.start()

    def _job_started(self):
        """Reset the Working page controls at the start of any scan/remove/restore."""
        self.scan_progress.setRange(0, 0)  # indeterminate busy bar
        self.btn_back_results.setEnabled(False)
        self.btn_cancel.setEnabled(True)

    def _job_finished_on_page(self, headline):
        """Stay HERE on the log page when finished (no auto-jump): show Done,
        fill the bar, and let the user read/copy the log, then press Back."""
        self.scan_step.setText(headline)
        self.scan_progress.setRange(0, 100)
        self.scan_progress.setValue(100)
        self.btn_cancel.setEnabled(False)
        self.btn_back_results.setEnabled(True)
        self.btn_back_results.setFocus()

    def copy_log(self):
        QApplication.clipboard().setText(self.scan_log.toPlainText())
        self.set_status("Log copied to clipboard — paste it anywhere to share what was done.")

    def save_log(self):
        path, _sel = QFileDialog.getSaveFileName(
            self, "Save log", "bloat-off-log.txt", "Text files (*.txt)")
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(self.scan_log.toPlainText())
            self.set_status(f"Log saved to {path}")
        except OSError as e:
            self.set_status(f"Could not save log: {e}")

    def _scan_log(self, msg):
        self.scan_log.appendPlainText(msg)

    def _on_app_found(self, app):
        self.apps.append(app)
        self.model.add_item(app)
        self.scan_count.setText(f"{len(self.apps)} apps found… safe bloat so far: "
                                f"{sum(1 for a in self.apps if a.category == 'safe')}")

    def _apply_protection(self, apps):
        """Apply saved 'apps I use' protection. First scan ever: auto-protect the
        popular apps found on this phone (WhatsApp, Facebook, YouTube…), once only."""
        try:
            from models import AppItem
            popular_found = [a.package for a in apps if AppItem.is_popular(a.package)]
            self.store.seed_popular_once(popular_found)
            protected = self.store.protected_set()
        except Exception:  # noqa: BLE001 - protection is best-effort, never block a scan
            protected = set()
        self.model.apply_protected(protected)
        return protected

    def set_app_protected(self, package, protected):
        """Protect/unprotect ONE app (right-click menu + dialog both end here).
        Protected = 'I use this' — locked forever, saved on this PC only."""
        current = {a.package for a in self.apps if a.protected}
        if protected:
            current.add(package)
        else:
            current.discard(package)
        try:  # single-row update: never disturbs other devices' protections
            if protected:
                self.store.protect(package)
            else:
                self.store.unprotect(package)
        except Exception:  # noqa: BLE001
            pass
        self.model.apply_protected(current)
        self.proxy.invalidateFilter()
        self._refresh_hero()
        self._update_selected_label()
        item = next((a for a in self.apps if a.package == package), None)
        name = item.pretty_label() if item else package
        if protected:
            self.set_status(f"{name} protected — you use it, so it can never be removed.")
        else:
            self.set_status(f"{name} unprotected — it can be ticked and removed again.")

    def _on_row_context_menu(self, pos):
        """Right-click any app: protect ('I use this') or unprotect it, instantly."""
        idx = self.table.indexAt(pos)
        if not idx.isValid():
            return
        src = self.proxy.mapToSource(idx)
        item = self.model.items[src.row()]
        menu = QMenu(self)
        if item.protected:
            act = menu.addAction(f"Unprotect {item.pretty_label()} (allow removal again)")
            act.triggered.connect(lambda _=False, p=item.package: self.set_app_protected(p, False))
        else:
            act = menu.addAction(f"✓ I use this — protect {item.pretty_label()}")
            act.setToolTip("Protected apps can never be ticked or removed — even by 'Select all Safe'")
            act.triggered.connect(lambda _=False, p=item.package: self.set_app_protected(p, True))
        menu.addSeparator()
        tick = menu.addAction("Untick" if item.package in self.model.checked else "Tick for removal")
        tick.setEnabled(not item.locked and item.status == "active")
        tick.triggered.connect(lambda _=False, i=idx: self._on_table_clicked(i))
        menu.exec(self.table.viewport().mapToGlobal(pos))

    def _apply_smart_ticks(self, apps_list, replace=False):
        """Tick smart-selected apps. replace=True swaps out the previous smart
        ticks (manual ticks elsewhere stay untouched)."""
        if replace:
            self.model.checked -= getattr(self, "_smart_ticked", set())
        self._smart_ticked = set()
        for a in apps_list:
            if not a.locked and a.status == "active":
                self.model.checked.add(a.package)
                self._smart_ticked.add(a.package)
        if apps_list:
            self.model.dataChanged.emit(self.model.index(0, 0),
                                        self.model.index(max(len(self.model.items) - 1, 0), 0))
        self._update_selected_label()

    def smart_select(self):
        """Plain-English request -> ticked matches (see intent_select.py).
        Locked/protected apps are never ticked; the user reviews before removing.
        With BYOK AI on: built-in picks tick instantly, then the AI answer
        (background thread, UI never freezes) replaces them when it arrives."""
        text = self.smart_box.text().strip()
        if not text:
            kind = "Ask AI" if self._ai_cfg.get("enabled") else "Smart Select"
            self.set_status(f"Type what you want removed first — e.g. 'games over 50 MB' — then press {kind}.")
            self.smart_box.setFocus()
            return
        from intent_select import select_by_intent
        matched, summary = select_by_intent(self.apps, text)
        self._apply_smart_ticks(matched, replace=True)
        skipped = summary["skipped_protected"]
        extra = f" ({skipped} matching apps skipped — protected/locked)" if skipped else ""
        if self._ai_cfg.get("enabled"):
            self.set_status(f"Smart Select: ticked {len(matched)} apps matching '{text}'{extra}. "
                            "Asking your AI provider too — its picks will replace these when it answers…")
            self._smart_select_ai_async(text)
        else:
            self.set_status(f"Smart Select: ticked {len(matched)} apps matching '{text}'{extra}. "
                            "Review the ticks, then press Remove Selected.")

    def _smart_select_ai_async(self, text):
        """Consent prompt, then fire the BYOK request on AiSelectWorker."""
        from ai_select import PROVIDERS, build_candidates
        cfg = self._ai_cfg
        preset = PROVIDERS.get(cfg.get("provider", "openai"), PROVIDERS["openai"])
        candidates = build_candidates(self.apps)
        if not candidates:
            return
        endpoint = cfg.get("base") or preset["base"] or "(not set)"
        if not self._ai_consent:
            answer = QMessageBox.question(
                self, "Send this to your AI provider?",
                f"AI Smart Select is ON ({preset['label']}).\n\n"
                f"It will send to {endpoint}:\n"
                f"• Your request: \"{text}\"\n"
                f"• {len(candidates)} tickable apps (package, label, size, tag, description)\n\n"
                f"Protected/locked apps are NEVER sent. Nothing else leaves this PC.\n"
                f"Continue?",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)
            if answer != QMessageBox.Yes:
                self.set_status("AI skipped (you said No) — built-in Smart Select picks are ticked.")
                return
            self._ai_consent = True
        if getattr(self, "_ai_worker", None) is not None and self._ai_worker.isRunning():
            return
        self.btn_smart.setEnabled(False)
        self.btn_smart.setText("Asking AI…")
        self.set_status(f"Asking {preset['label']}… (built-in picks are ticked meanwhile)")
        self._ai_pending_text = text
        self._ai_worker = AiSelectWorker(self.apps, text, cfg, self)
        _w = self._ai_worker  # identity guard vs stale results
        self._ai_worker.done.connect(lambda picks, why, w=_w: self._on_ai_done(picks, why) if self._ai_worker is w else None)
        self._ai_worker.failed.connect(lambda msg, w=_w: self._on_ai_failed(msg) if self._ai_worker is w else None)
        self._ai_worker.start()

    def _filter_ai_picks(self, picks, text):
        """Re-apply exclusions + safety rules to the AI answer (never trust it raw)."""
        from intent_select import parse_intent
        exclude = parse_intent(text)["exclude"]
        return [a for a in picks
                if a.status == "active" and not a.locked and a.category in ("safe", "careful")
                and not any(tok and tok in f"{a.package} {a.pretty_label()} {a.reason or ''}".lower()
                            for tok in exclude)]

    def _on_ai_done(self, picks, why_map):
        from ai_select import PROVIDERS
        preset = PROVIDERS.get(self._ai_cfg.get("provider", "openai"), PROVIDERS["openai"])
        text = getattr(self, "_ai_pending_text", "")
        picks = self._filter_ai_picks(picks, text)
        self.btn_smart.setEnabled(True)
        self._refresh_smart_button()
        if not picks:
            self.set_status(f"AI ({preset['label']}) found nothing matching '{text}' — built-in picks kept.")
            return
        dlg = AiReviewDialog(picks, why_map or {}, preset["label"], text, self)
        if dlg.exec() != QDialog.Accepted:
            self.set_status("Kept the built-in Smart Select picks (AI suggestions dismissed).")
            return
        chosen_pkgs = dlg.selected_packages()
        chosen = [a for a in picks if a.package in chosen_pkgs]
        self._apply_smart_ticks(chosen, replace=True)
        self.set_status(f"AI ({preset['label']}): ticked {len(chosen)} apps you approved for '{text}'. "
                        "Review the ticks, then press Remove Selected.")

    def _on_ai_failed(self, msg):
        self.btn_smart.setEnabled(True)
        self._refresh_smart_button()
        self.set_status(f"AI Smart Select failed ({msg}). Built-in picks are still ticked — review, then Remove Selected.")

    def _refresh_smart_button(self):
        """Relabel the talk box when AI is on so it's obvious where to 'chat'."""
        if self._ai_cfg.get("enabled"):
            from ai_select import PROVIDERS
            preset = PROVIDERS.get(self._ai_cfg.get("provider", "openai"), PROVIDERS["openai"])
            self.btn_smart.setText("Ask AI")
            self.smart_box.setPlaceholderText(
                f"Ask AI ({preset['label']}): describe what to remove — e.g. 'games I never use, except puzzle'…")
            self.smart_box.setToolTip("Type a request in plain English and press Ask AI. "
                                       "Only tickable apps are sent to your provider; protected apps stay locked.")
        else:
            self.btn_smart.setText("Smart Select")
            self.smart_box.setPlaceholderText(
                'Describe what to remove — e.g. "games over 50 MB", "all safe bloat"')

    def export_results(self):
        if not self.apps:
            QMessageBox.information(self, "Nothing to export", "Run a scan first.")
            return
        path, _sel = QFileDialog.getSaveFileName(
            self, "Export scan results", "bloat-off-results.csv",
            "CSV spreadsheet (*.csv);;Text list (*.txt)")
        if not path:
            return
        try:
            if path.lower().endswith(".txt"):
                lines = []
                for a in self.apps:
                    tag = "MY APP" if a.protected else a.category.upper()
                    lines.append(f"{a.package} [{tag}] {a.size_kb / 1024:.1f} MB {a.pretty_label()}")
                content = "\n".join(lines) + "\n"
            else:
                content = results_to_csv(self.apps)
            with open(path, "w", encoding="utf-8", newline="") as fh:
                fh.write(content)
            self.set_status(f"Exported {len(self.apps)} apps to {path}")
        except OSError as e:
            self.set_status(f"Export failed: {e}")

    def show_history(self):
        try:
            scans = self.store.scans(limit=50)
        except Exception:  # noqa: BLE001
            scans = []
        HistoryDialog(scans, self).exec()

    def _check_for_updates(self, force=False):
        if self._update_checker is not None and self._update_checker.isRunning():
            return
        self._update_checker = UpdateChecker(self)
        self._update_checker.result.connect(
            lambda r: self._on_update_result(r, force))
        self._update_checker.start()
        if force:
            self.set_status("Checking GitHub for the latest BloatOff release…")

    def _on_update_result(self, result, force=False):
        if isinstance(result, tuple) and result and result[0] == "error":
            if force:
                self.set_status(f"Update check failed ({result[1]}). Releases: github.com/jojin1709/BloatOff/releases")
            return
        if result is None:
            if force:
                self.set_status(f"You're up to date — BloatOff v{APP_VERSION} is the latest release.")
            return
        tag, url = result
        self.set_status(f"Update available: BloatOff {tag} is out — download: {url or 'github.com/jojin1709/BloatOff/releases'}")

    def _populate_device_combo(self):
        """Fill the device picker from adb; keep the user's pick if still attached."""
        try:
            devs = self.engine.devices() if self.engine is not None else []
        except Exception:  # noqa: BLE001
            devs = []
        previous = self.device_combo.currentData() if hasattr(self, "device_combo") else ""
        self.device_combo.clear()
        self.device_combo.addItem("Auto — pick for me", "")
        for d in devs:
            self.device_combo.addItem(d, d)
        from adb_engine import AdbEngine as _E
        auto = _E.choose_device(devs) if devs else ""
        target = previous if (previous and previous in devs) else auto
        idx = self.device_combo.findData(target)
        if idx >= 0:
            self.device_combo.setCurrentIndex(idx)
        if target and target in devs and self.engine is not None:
            self.engine.serial = target

    def choose_used_apps(self):
        if not self.apps:
            QMessageBox.information(self, "No apps yet", "Run a scan first, then choose your apps.")
            return
        current = {a.package for a in self.apps if a.protected}
        # App currently selected in the table (if any) opens pre-ticked+highlighted.
        preselect = None
        try:
            sel = self.table.selectionModel().selectedRows()
            if sel:
                src = self.proxy.mapToSource(sel[0])
                preselect = self.model.items[src.row()].package
        except Exception:  # noqa: BLE001
            preselect = None
        dlg = ProtectedDialog(self.apps, current, self, preselect=preselect)
        if dlg.exec() != QDialog.Accepted:
            return
        chosen = dlg.protected_packages()
        try:  # merge: replace only THIS device's packages, keep any others
            device_pkgs = {a.package for a in self.apps}
            merged = (self.store.protected_set() - device_pkgs) | chosen
            self.store.set_protected(merged)
            chosen = self.store.protected_set()
        except Exception:  # noqa: BLE001
            pass
        self.model.apply_protected(chosen)
        self.proxy.invalidateFilter()
        self._refresh_hero()
        self._update_selected_label()
        self.set_status(f"{len(chosen)} apps protected. They can never be removed.")

    def _on_scan_done(self, info, apps):
        self.device = info or self.device
        self.apps = apps
        self._apply_protection(apps)
        try:
            self.scan_id = self.store.save_scan(info or {}, apps)
        except Exception:  # noqa: BLE001
            self.scan_id = 0
        self.proxy.sort(3, Qt.DescendingOrder)
        self.table.horizontalHeader().setSortIndicator(3, Qt.DescendingOrder)
        self.btn_sort.setChecked(True)
        self._refresh_hero()
        self._show_page(self.results_page)
        self._animate_hero_gb()
        self.set_status(f"Scan complete: {len(apps)} apps.")
        self._set_results_busy(False)
        self._update_restore_btn()

    def _on_scan_failed(self, msg):
        self._set_results_busy(False)
        self._show_page(self.connect_page)
        self.lbl_warn.setText(msg)
        self.set_status("Scan stopped.")

    def go_home_from_scan(self):
        self._cancel_and_wait_workers()
        self._set_results_busy(False)
        self._show_page(self.connect_page)
        self.set_status("Back home. Connect your phone whenever you're ready.")

    def closeEvent(self, event):
        """Closing BloatOff stops EVERYTHING: workers cancelled, discovery
        stopped, ADB server killed — nothing keeps running in the background."""
        try:
            self._cancel_and_wait_workers()
        except Exception:  # noqa: BLE001
            pass
        try:
            eng = getattr(self, "engine", None)
            if eng is not None and hasattr(eng, "kill_server"):
                eng.kill_server()
            else:
                from adb_engine import find_adb
                from adb_engine import AdbEngine as _E
                _E(adb_path=find_adb()).kill_server()
        except Exception:  # noqa: BLE001 - adb may not exist/be running; closing anyway
            pass
        super().closeEvent(event)

    def cancel_worker(self):
        w = self.scan_worker or self.action_worker
        if w:
            w.requestInterruption()

    def set_filter(self, key):
        self.model.filter_category = key
        self.proxy.invalidateFilter()
        self._update_selected_label()

    def _on_search(self, text):
        self.model.search = text
        self.proxy.invalidateFilter()

    def _on_table_clicked(self, proxy_idx):
        """Guaranteed checkbox toggle on click (independent of delegate editor behavior)."""
        if proxy_idx.column() != 0:
            return
        src = self.proxy.mapToSource(proxy_idx)
        item = self.model.items[src.row()]
        if item.locked or item.status == "blocked":
            return  # protected / essential / do-not-remove / can't-remove: ticking does nothing
        if item.package in self.model.checked:
            self.model.checked.discard(item.package)
        else:
            self.model.checked.add(item.package)
        self.model.dataChanged.emit(src, src)
        self._update_selected_label()
        self._on_select(self.table.selectionModel().selection(), None)

    def _on_select(self, selected, _deselected):
        idxs = selected.indexes()
        if not idxs:
            return
        src = self.proxy.mapToSource(idxs[0])
        item = self.model.items[src.row()]
        size_txt = fmt_mb(item.size_kb) if item.size_kb else "tiny system app (size ~0)"
        kind_txt = "System app (came with phone)" if item.system else "Your app (you installed it)"
        if item.protected:
            tag_html = ("<font color='#38bdf8'><b>MY APP — protected</b></font> "
                        "(you use this. Locked: can never be removed.)")
        else:
            word, color, meaning = TAG_MEANINGS.get(item.category, (item.category.upper(), "#e2e8f0", ""))
            tag_html = f"<font color='{color}'><b>{word}</b></font> — {meaning}"
        lock_txt = ""
        if item.lock_reason:
            lock_txt = f"<br><b>Locked:</b> {item.lock_reason}"
        elif item.protected:
            lock_txt = "<br><b>Locked:</b> you marked this as an app you use."
        elif item.status == "blocked":
            lock_txt = ("<br><b>Can't remove on this phone:</b> Android refused to disable "
                        "or uninstall it (protected/persistent system app, e.g. Find My Mobile, "
                        "Knox, Google supervision services). Nothing is broken — this app simply "
                        "cannot be removed without root. Leave it as-is.")
        self.detail.setText(
            f"<b>{item.pretty_label()}</b><br>"
            f"<font color='#a3a3a3'>{item.package}</font><br><br>"
            f"Size: <b>{size_txt}</b> (APK only — data/cache excluded)<br>"
            f"Type: {kind_txt}<br>"
            f"Tag: {tag_html}{lock_txt}<br>"
            f"Status: {item.status}<br>"
            f"Installer: {clean_installer(item.installer)}<br>"
            f"First installed: {clean_date(item.first_install, item.system)}<br><br>"
            f"{item.reason}"
        )

    def _refresh_hero(self, freed_kb=0):
        # Honest numbers: only SAFE (and not protected) counts as freely removable.
        # CAREFUL is shown separately — it is NOT promised as freeable space.
        safe = [a for a in self.apps if a.category == "safe" and a.status == "active" and not a.protected]
        careful = [a for a in self.apps if a.category == "careful" and a.status == "active" and not a.protected]
        mine = [a for a in self.apps if a.protected]
        self.hero_big.setText(f"{len(safe)} safe bloat apps")
        self.hero_gb.setText(fmt_mb(sum(a.size_kb for a in safe)))
        self.hero_sub.setText(f"safe to remove · {len(careful)} need care first · "
                              f"{len(mine)} apps you use are protected")
        if freed_kb:
            self.hero_freed.setText(f"Freed {fmt_mb(freed_kb)}. Backup saved — Restore anytime.")
        self._update_selected_label()
        self._update_restore_btn()

    def _pulse_tick(self):
        self._pulse_on = not getattr(self, "_pulse_on", False)
        self.btn_remove.setStyleSheet(
            "QPushButton#danger { background:#dc2626; }" if self._pulse_on else "")

    def _update_selected_label(self):
        sel = self.model.checked_items()
        self.lbl_selected.setText(f"{len(sel)} selected · {fmt_mb(sum(a.size_kb for a in sel))}")
        if sel:
            if not hasattr(self, "_pulse_timer"):
                self._pulse_timer = QTimer(self)
                self._pulse_timer.setInterval(550)
                self._pulse_timer.timeout.connect(self._pulse_tick)
                self._pulse_on = False
            if not self._pulse_timer.isActive():
                self._pulse_on = False
                self._pulse_timer.start()
        else:
            if hasattr(self, "_pulse_timer"):
                self._pulse_timer.stop()
            self.btn_remove.setStyleSheet("")

    def _update_restore_btn(self):
        try:  # count DISTINCT apps (same app removed in two scans = one restore)
            n = len({b["package"] for b in self.store.pending_backups()})
        except Exception:  # noqa: BLE001
            n = 0
        self.btn_restore.setEnabled(n > 0)
        if n:
            self.btn_restore.setText(f"Restore All Removed ({n})")

    # checkbox changes update bottom label via model dataChanged
    def _connect_model_signals(self):
        self.model.dataChanged.connect(lambda *_: self._update_selected_label())

    def confirm_remove(self):
        # Belt and braces: protected/locked apps can never be processed, even if
        # somehow ticked (old state, bugs). They are filtered out here too.
        # Ticked Disabled/Removed apps are RESTORED (per-app restore);
        # ticked Active apps are removed with the chosen action.
        sel = [a for a in self.model.checked_items()
               if a.status in ("active", "disabled", "removed") and not a.locked]
        if not sel:
            QMessageBox.information(self, "Nothing selected", "Tick at least one app first.")
            return
        remove_sel = [a for a in sel if a.status == "active"]
        restore_sel = [a for a in sel if a.status in ("disabled", "removed")]
        self.restoring_packages = {a.package for a in restore_sel}
        if not self._opt_confirm:
            self._run_actions([(a, "restore") for a in restore_sel] +
                              [(a, "disable") for a in remove_sel])
            return
        user_apps = [a for a in remove_sel if a.category == "keep"]
        extra = ""
        if user_apps:
            extra = ("<br><br><b>Note:</b> " + ", ".join(a.pretty_label() for a in user_apps[:5]) +
                     " — you installed these yourself. Removing works, and reinstalling "
                     "from Play Store brings them back.")
        dlg = QDialog(self)
        dlg.setWindowTitle("Confirm removal")
        dlg.setWindowIcon(_app_icon())
        lay = QVBoxLayout(dlg)
        total = sum(a.size_kb for a in remove_sel)
        txt = ""
        if remove_sel:
            txt += "<b>These apps will be removed:</b><br>" + "<br>".join(
                f"• {a.pretty_label()} — {fmt_mb(a.size_kb)}" for a in remove_sel[:30])
            if len(remove_sel) > 30:
                txt += f"<br>… and {len(remove_sel) - 30} more"
            txt += f"<br><br>Total space: <b>{fmt_mb(total)}</b>{extra}"
        if restore_sel:
            txt += ("<br><br>" if remove_sel else "") + "<b>These apps will be restored:</b><br>" + "<br>".join(
                f"• {a.pretty_label()} — {fmt_mb(a.size_kb)}" for a in restore_sel[:30])
            if len(restore_sel) > 30:
                txt += f"<br>… and {len(restore_sel) - 30} more"
        lay.addWidget(QLabel(txt + "<br><br>"
                                   "A backup list is saved first — Restore brings them all back.<br>"
                                   "<font color='#a3a3a3'>If your phone refuses to Disable an app, "
                                   "BloatOff automatically tries Uninstall instead (app data kept, "
                                   "fully restorable) and shows you the phone's exact answer.</font>"))
        rb_disable = QRadioButton("Disable (recommended — fully reversible)")
        rb_uninstall = QRadioButton("Uninstall for this user (restore possible, apps data may reset)")
        rb_disable.setChecked(True)
        lay.addWidget(rb_disable)
        lay.addWidget(rb_uninstall)
        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.accepted.connect(dlg.accept)
        btns.rejected.connect(dlg.reject)
        lay.addWidget(btns)
        if dlg.exec() != QDialog.Accepted:
            self.restoring_packages = set()
            return
        action = "uninstall" if rb_uninstall.isChecked() else "disable"
        self._run_actions([(a, "restore") for a in restore_sel] +
                          [(a, action) for a in remove_sel])

    def restore_all(self):
        try:
            backups = self.store.pending_backups()
        except Exception:  # noqa: BLE001
            backups = []
        if not backups:
            QMessageBox.information(self, "Nothing to restore", "No removed apps are backed up.")
            return
        by_pkg = {a.package: a for a in self.apps}
        actions = []
        seen = set()
        for b in backups:
            pkg = b["package"]
            if pkg in seen:
                continue
            seen.add(pkg)
            item = by_pkg.get(pkg)
            if item is None:
                from models import AppItem
                item = AppItem(package=pkg, label=b.get("label", ""))
            actions.append((item, "restore"))
        self.restoring_packages = seen
        self._run_actions(actions)

    def _run_actions(self, actions):
        self._cancel_and_wait_workers()  # a scan/remove/restore never overlaps another
        self._job_started()
        self._show_page(self.scan_page)
        kinds = {a for _i, a in actions}
        if kinds == {"restore"}:
            banner, step = "Restoring your apps… keep the phone connected.", "Restoring…"
        elif "restore" in kinds:
            banner, step = "Working on your apps… keep the phone connected.", "Working…"
        else:
            banner, step = "Removing apps… keep the phone connected.", "Removing…"
        self.scan_banner.setText(banner)
        self.scan_step.setText(step)
        self.scan_count.setText(f"{len(actions)} apps")
        self.scan_log.clear()
        self.freed_kb = 0
        self._restored_ok = set()
        self.action_worker = ActionWorker(self.engine, actions, store=self.store, scan_id=self.scan_id)
        _w = self.action_worker  # identity guard against stale workers
        self.action_worker.log.connect(lambda m, w=_w: self._scan_log(m) if self.action_worker is w else None)
        self.action_worker.item_done.connect(lambda p, s, m, w=_w: self._on_item_done(p, s, m) if self.action_worker is w else None)
        self.action_worker.finished_all.connect(lambda ok, f, w=_w: self._on_actions_done(ok, f) if self.action_worker is w else None)
        self._set_results_busy(True)
        self.action_worker.start()

    def _on_item_done(self, package, success, msg):
        item = next((a for a in self.apps if a.package == package), None)
        is_restore = bool(getattr(self, "restoring_packages", None)) and package in self.restoring_packages
        if success:
            if item:
                if not is_restore:
                    self.freed_kb += item.size_kb  # restores don't "free" space
                self.model.update_status(package, item.status)
            if is_restore:
                self._restored_ok.add(package)
        elif item and not (getattr(self, "restoring_packages", None)
                           and package in self.restoring_packages):
            # Phone refused (protected/persistent app): mark it honestly so the
            # user sees "Can't remove" instead of a misleading "Active".
            item.status = "blocked"
            self.model.update_status(package, "blocked")

    def _animate_freed(self, total_kb):
        """Count-up the freed space (motion that answers the user's action)."""
        if total_kb <= 0:
            return
        self._anim_step = 0
        self._freed_timer = QTimer(self)
        self._freed_timer.setInterval(60)

        def tick():
            self._anim_step += 1
            cur = int(total_kb * self._anim_step / 8)
            self.hero_freed.setText(f"Freed {fmt_mb(cur)}. Backup saved — Restore anytime.")
            if self._anim_step >= 8:
                self._freed_timer.stop()

        self._freed_timer.timeout.connect(tick)
        self._freed_timer.start()

    def _on_actions_done(self, ok, fail):
        # STOP here on the log page — do NOT auto-jump away. The user reads or
        # copies the log first, then presses "Back to Results" themselves.
        restored_ok = len(getattr(self, "_restored_ok", set()))
        removed_ok = max(ok - restored_ok, 0)
        if getattr(self, "restoring_packages", None):
            try:  # only apps the phone actually restored stop showing as pending
                self.store.mark_restored(list(getattr(self, "_restored_ok", set())))
            except Exception:  # noqa: BLE001
                pass
            self.restoring_packages = set()
        parts = []
        if removed_ok:
            parts.append(f"{removed_ok} removed")
        if restored_ok:
            parts.append(f"{restored_ok} restored")
        if fail:
            parts.append(f"{fail} failed")
        headline = "Done ✓ — " + (", ".join(parts) if parts else "nothing changed")
        if removed_ok:
            headline += f" · freed {fmt_mb(self.freed_kb)}"
        summary = f"Done: {removed_ok} removed, {restored_ok} restored, {fail} failed. Freed {fmt_mb(self.freed_kb)}."
        self.set_status(summary)
        self._job_finished_on_page(headline)
        self._refresh_hero()
        if removed_ok:
            self._animate_freed(getattr(self, "freed_kb", 0))
        self._set_results_busy(False)
        self._update_restore_btn()

    def set_status(self, text):
        self.status_label.setText(text)

    def _show_page(self, page):
        """Switch page with a short fade (motion answering the user's action)."""
        self.stack.setCurrentWidget(page)
        effect = QGraphicsOpacityEffect(page)
        page.setGraphicsEffect(effect)
        anim = QPropertyAnimation(effect, b"opacity", self)
        anim.setDuration(180)
        anim.setStartValue(0.15)
        anim.setEndValue(1.0)
        anim.finished.connect(lambda: page.setGraphicsEffect(None))
        self._page_anim = anim
        anim.start()

    def _animate_hero_gb(self):
        """Count-up the reclaimable space in the hero when results arrive."""
        total = sum(a.size_kb for a in self.apps
                    if a.category in ("safe", "careful") and a.status == "active")
        if total <= 0:
            return
        self._gb_step = 0
        self._gb_timer = QTimer(self)
        self._gb_timer.setInterval(50)

        def tick():
            self._gb_step += 1
            self.hero_gb.setText(fmt_mb(int(total * self._gb_step / 10)))
            if self._gb_step >= 10:
                self._gb_timer.stop()
                self.hero_gb.setText(fmt_mb(total))

        self._gb_timer.timeout.connect(tick)
        self._gb_timer.start()
