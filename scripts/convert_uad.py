"""Convert Universal Android Debloater list (uad_lists.json) into bloatdb/uad.json.

Mapping (safety first):
  Recommended -> safe
  Advanced    -> careful
  Expert      -> careful   (never bulk-selectable as safe)
  Unsafe      -> keep      (locked in UI)
Packages listed as neededBy others are downgraded safe -> careful.
Source list is community-maintained (GPL-3.0): Universal-Debloater-Alliance.
Run download step first: see README / download via GitHub raw uad_lists.json.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(HERE, "uad_lists.json")
DST = os.path.join(ROOT, "bloatdb", "uad.json")

MAP = {"Recommended": "safe", "Advanced": "careful", "Expert": "careful", "Unsafe": "keep"}


def main():
    with open(SRC, encoding="utf-8") as fh:
        raw = json.load(fh)
    out = []
    for pkg, info in sorted(raw.items()):
        if not isinstance(info, dict):
            continue
        cat = MAP.get(info.get("removal", ""), "careful")
        desc = (info.get("description") or "").strip().splitlines()
        reason = " ".join(desc[0].split()) if desc else ""
        if len(reason) > 180:
            reason = reason[:177] + "..."
        needed_by = info.get("neededBy") or []
        if needed_by and cat == "safe":
            cat = "careful"
            reason = (reason + f" Needed by {', '.join(needed_by[:3])}.").strip()
        out.append({"package": pkg, "category": cat, "reason": reason})
    os.makedirs(os.path.dirname(DST), exist_ok=True)
    with open(DST, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=0)
    from collections import Counter
    print("wrote", len(out), "entries ->", DST)
    print(Counter(e["category"] for e in out))


if __name__ == "__main__":
    main()
