"""Generate docs/data/packages.json + packages.txt for the GitHub Pages site.

Runs the REAL classifier (same code the app uses, including protected /
hardware hard-locks) over every package in bloatdb/, so the website list
always matches what BloatOff does on a phone.

Usage:  py scripts/build_site_data.py   (from repo root)
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from classifier import BloatDB, classify, default_db_dir  # noqa: E402
from models import AppItem  # noqa: E402

BRAND_PREFIXES = [
    ("Samsung", ("com.samsung.", "com.sec.", "android.autoinstalls.config.samsung")),
    ("Xiaomi", ("com.miui.", "com.xiaomi.", "com.mi.")),
    ("OPPO / Realme", ("com.oppo.", "com.coloros.", "com.oplus.", "com.heytap.",
                       "com.nearme.", "com.realme")),
    ("Vivo / iQOO", ("com.vivo.", "com.iqoo.")),
    ("Motorola / Lenovo", ("com.motorola.", "com.lenovo.")),
    ("Huawei / Honor", ("com.huawei.", "com.hihonor.")),
    ("ASUS", ("com.asus.",)),
    ("Sony", ("com.sony",)),
    ("TCL / ZTE / Nubia", ("com.tcl.", "com.tct.", "com.zte.", "com.nubia.")),
    ("Google / AOSP", ("com.google.", "com.android.")),
    ("Amazon", ("com.amazon.",)),
]
BRAND_KEYS = {"Xiaomi": "xiaomi", "Samsung": "samsung", "OPPO / Realme": "oppo",
              "Vivo / iQOO": "vivo"}


def brand_of(pkg: str) -> str:
    p = pkg.lower()
    for name, prefixes in BRAND_PREFIXES:
        if p.startswith(prefixes):
            return name
    return "Other brands"


def winning_source(db: BloatDB, pkg: str, brand_key: str) -> str:
    """Which db layer wins for this package (mirrors BloatDB.lookup order)."""
    layers = [("brand", db.brands.get(brand_key, [])), ("generic", db.generic),
              ("uad", db.uad), ("user_list", db.user)]
    for layer_name, entries in layers:
        for e in entries:
            if e.get("package", "").lower() == pkg.lower():
                return layer_name
    return "classifier-default"


def main():
    db = BloatDB(default_db_dir())
    packages = set()
    for entries in (db.uad, db.user, db.generic, *db.brands.values()):
        for e in entries:
            if e.get("package"):
                packages.add(e["package"])

    out = []
    for pkg in sorted(packages, key=lambda s: s.lower()):
        brand = brand_of(pkg)
        bkey = BRAND_KEYS.get(brand, "generic")
        app = AppItem(package=pkg, system=True)
        classify(app, db, bkey)
        out.append({
            "package": pkg,
            "category": app.category,
            "brand": brand,
            "source": winning_source(db, pkg, bkey),
            "reason": (app.reason or "")[:160],
        })

    data_dir = os.path.join(ROOT, "docs", "data")
    os.makedirs(data_dir, exist_ok=True)
    with open(os.path.join(data_dir, "packages.json"), "w", encoding="utf-8") as fh:
        # indent=1: readable when opened directly in a browser, still compact
        json.dump({"total": len(out), "packages": out}, fh, ensure_ascii=False, indent=1)

    lines = []
    current = None
    for e in sorted(out, key=lambda x: (x["brand"], x["package"].lower())):
        if e["brand"] != current:
            current = e["brand"]
            lines.append(f"\n# {current}")
        lines.append(f'{e["package"]} [{e["category"].upper()}]')
    with open(os.path.join(data_dir, "packages.txt"), "w", encoding="utf-8") as fh:
        fh.write("BloatOff bloatware package list — generated from bloatdb using the app classifier.\n")
        fh.write("Format: package [TAG]   Tags: SAFE / CAREFUL / KEEP (same meanings as the app)\n")
        fh.write("\n".join(lines) + "\n")

    from collections import Counter
    print("total:", len(out))
    print("by brand:", dict(Counter(e["brand"] for e in out).most_common()))
    print("by category:", dict(Counter(e["category"] for e in out)))


if __name__ == "__main__":
    main()
