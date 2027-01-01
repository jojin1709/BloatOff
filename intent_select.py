"""Smart Select: turn a plain-English removal request into ticked apps.

Deterministic intent matching over package name, label, brand and database
reason — offline, instant, and explainable (every pick can be justified).
Deliberately NOT an LLM: a bundled 0.6B model would add ~400 MB, guess
unreliably on package names, and still need these same hard safety rules
(never select locked/protected apps) around it.
"""
import re

# keyword -> package/label/reason tokens that indicate the category
CATEGORIES = {
    "games": ("game", "games", "gaming", "playtika", "ketchapp", "miniclip", "supercell", "roblox", "unity"),
    "social": ("facebook", "instagram", "snapchat", "tiktok", "twitter", "telegram", "whatsapp",
               "messenger", "katana", "orca", "social", "linkedin"),
    "shopping": ("shopping", "amazon", "ebay", "shop", "store", "market", "booking", "aliexpress", "mshop"),
    "ads": ("ads", "adservice", "adservices", "analytics", "metrics", "telemetry", "advertising", "msa."),
    "music": ("music", "spotify", "mp3", "audiofx", "soundrecorder", "fmradio"),
    "video": ("video", "youtube", "netflix", "primevideo", "tv.", "player"),
    "photos": ("photo", "gallery", "camera", "album"),
    "news": ("news", "browser", "chrome", "opera"),
    "bloat": ("bloat", "junk", "waste", "unnecessary", "useless", "preinstall", "trial", "demo"),
}

BRAND_WORDS = {
    "samsung": ("samsung", "com.sec.", "com.samsung."),
    "xiaomi": ("xiaomi", "miui", "com.mi."),
    "oppo": ("oppo", "coloros", "oplus", "heytap", "realme", "oneplus"),
    "vivo": ("vivo", "iqoo", "bbk"),
    "motorola": ("motorola", "lenovo"),
    "huawei": ("huawei", "hihonor", "honor"),
    "asus": ("asus",),
    "sony": ("sony",),
}

_SIZE_RE = re.compile(r"(?:over|above|bigger than|more than|greater than|at least|>)\s*(\d+(?:\.\d+)?)\s*(mb|gb)", re.I)
_EXCLUDE_RE = re.compile(r"\b(?:except|but not|excluding|keep|don't remove|dont remove|never remove|without)\b(.+)$", re.I)


def _haystack(app):
    return f"{app.package} {app.pretty_label()} {app.reason or ''}".lower()


def parse_intent(text):
    """{'categories': set, 'brands': set, 'min_kb': int|None, 'exclude': [tokens], 'all_safe': bool}"""
    raw = text or ""
    low = raw.lower()
    min_kb = None
    m = _SIZE_RE.search(low)
    if m:
        val = float(m.group(1))
        min_kb = int(val * 1024 * 1024) if m.group(2) == "gb" else int(val * 1024)

    exclude = []
    em = _EXCLUDE_RE.search(low)
    main_text = low
    if em:
        main_text = low[:em.start()]
        tail = em.group(1)
        # excluded tokens: words and dotted package-ish fragments
        exclude = [t.strip(" ,.!") for t in re.split(r"\band\b|,|\bor\b", tail) if t.strip(" ,.!")]

    cats = {name for name, tokens in CATEGORIES.items()
            if any(tok in main_text for tok in tokens)
            or (name == "games" and "game" in main_text)}
    if ("large" in main_text or "big" in main_text) and min_kb is None:
        min_kb = 100 * 1024  # "large/big" = over 100 MB by default
    brands = {name for name, tokens in BRAND_WORDS.items() if any(tok in main_text for tok in tokens)}
    all_safe = any(p in main_text for p in ("everything", "all waste", "all bloat", "all safe", "junk"))
    if "junk" in main_text or "bloat" in main_text:
        cats.discard("bloat")  # handled by all_safe below
        all_safe = True
    return {"categories": cats, "brands": brands, "min_kb": min_kb,
            "exclude": exclude, "all_safe": all_safe}


def select_by_intent(apps, text):
    """Return (selected_apps, summary_dict).

    Rules (mirrors the app's safety model):
    - only active, unlocked apps (never protected / essential / do-not-remove)
    - only SAFE/CAREFUL categories (user-installed KEEP apps are never auto-picked)
    - size threshold applies when the request mentions one
    - exclusions from 'except/keep/without ...' always win
    """
    intent = parse_intent(text)
    selected, skipped_protected = [], 0

    def excluded(app):
        hay = _haystack(app)
        return any(tok and tok in hay for tok in intent["exclude"])

    for app in apps:
        if app.status != "active":
            continue
        hay = _haystack(app)
        if _matches(app, hay, intent):
            if app.locked or app.category not in ("safe", "careful"):
                skipped_protected += 1
                continue
            if excluded(app):
                continue
            selected.append(app)
    summary = {
        "matched": len(selected),
        "skipped_protected": skipped_protected,
        "intent": intent,
    }
    return selected, summary


def _matches(app, hay, intent):
    if intent["all_safe"]:
        # "all junk/bloat" = every tickable waste app (SAFE and CAREFUL);
        # locked/protected filtering still happens in select_by_intent.
        return app.category in ("safe", "careful")
    size_ok = intent["min_kb"] is None or app.size_kb >= intent["min_kb"]
    if not size_ok:
        return False
    cat_ok = True
    if intent["categories"]:
        cat_ok = any(tok in hay for name in intent["categories"] for tok in CATEGORIES[name])
    brand_ok = True
    if intent["brands"]:
        brand_ok = any(tok in hay for name in intent["brands"] for tok in BRAND_WORDS[name])
    if intent["categories"] or intent["brands"]:
        return cat_ok and brand_ok
    # no category/brand words: a bare size request ("over 100 MB") matches by size
    return intent["min_kb"] is not None
