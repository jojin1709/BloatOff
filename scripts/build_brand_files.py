"""Split user_list.json entries into per-brand files (bloatdb/<brand>.json).

The app auto-detects the phone brand at scan time and prioritizes that
brand's file (brand > generic > UAD > user_list). Entries are COPIED, not
moved — they stay in user_list.json too as a safety net for devices whose
brand isn't detected. Run from repo root:  py scripts/build_brand_files.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

BRAND_PREFIXES = {
    "motorola": ("com.motorola.", "com.lenovo."),
    "huawei": ("com.huawei.", "com.hihonor."),
    "asus": ("com.asus.",),
    "sony": ("com.sony",),
    "tcl": ("com.tcl.", "com.tct.", "com.zte.", "com.nubia."),
    "amazon": ("com.amazon.", "com.fireos."),
}


def main():
    with open(os.path.join(ROOT, "bloatdb", "user_list.json"), encoding="utf-8") as fh:
        user_list = json.load(fh)
    os.makedirs(os.path.join(ROOT, "bloatdb"), exist_ok=True)
    for brand, prefixes in BRAND_PREFIXES.items():
        entries = [e for e in user_list
                   if e.get("package", "").lower().startswith(prefixes)]
        path = os.path.join(ROOT, "bloatdb", f"{brand}.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(entries, fh, indent=1, ensure_ascii=False)
        print(f"{brand}.json: {len(entries)} entries")


if __name__ == "__main__":
    main()
