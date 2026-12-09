"""
Moderatsiya aniqlash dvigateli (DETECTION ENGINE).
  - NSFW rasm  : NudeNet (lokal ML)
  - NSFW video : ffmpeg bilan kadrlar -> NudeNet
  - Narkotik   : ko'p tilli kalit so'z / regex (uz/ru/en)
  - Hybrid     : shubhali (chegaraga yaqin) holatda cloud (Sightengine) stub

Hammasi sof ANIQLASH — bu yerda ban yo'q. Verdict qaytaradi.
"""

import asyncio
import glob
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import aiohttp

from gifts_mvp.shared.resilience.retry import external_retry

# ---- NudeNet detektori (bir marta yuklanadi) ----
_DETECTOR = None


def _detector() -> Any:
    global _DETECTOR
    if _DETECTOR is None:
        from nudenet import NudeDetector

        _DETECTOR = NudeDetector()
    return _DETECTOR


# Aniq 18+ klasslar (kuchli signal)
EXPLICIT = {
    "FEMALE_GENITALIA_EXPOSED",
    "MALE_GENITALIA_EXPOSED",
    "FEMALE_BREAST_EXPOSED",
    "BUTTOCKS_EXPOSED",
    "ANUS_EXPOSED",
}
# Shubhali klasslar (cloud bilan tasdiqlash uchun)
SUSPICIOUS = {
    "FEMALE_BREAST_COVERED",
    "BUTTOCKS_COVERED",
    "FEMALE_GENITALIA_COVERED",
    "BELLY_EXPOSED",
    "ARMPITS_EXPOSED",
    "MALE_BREAST_EXPOSED",
}
NSFW_THRESHOLD = 0.55
SUSPICIOUS_BAND = 0.40  # bu va threshold orasida => cloud tasdig'i

# Narkotik kalit so'zlar (uz/ru/en) — TUNED bo'lishi kerak, dry-run bilan sozlanadi
DRUG_PATTERNS = [
    r"\bзаклад(ка|ки|ку|кой)\b",
    r"\bклад(ы|ом)?\b",
    r"\bтайник\b",
    r"\bмеф(едрон)?\b",
    r"\bскорост[ьи]\b",
    r"\bсол[ьи]\s*(вшоп|кристал)",
    r"\bшишк[аи]\b",
    r"\bгашиш\b",
    r"\bгер(ыч|оин)\b",
    r"\bамф(етамин)?\b",
    r"\bкокаин\b",
    r"\bмдма\b",
    r"\bлсд\b",
    r"\bэкстази\b",
    r"\bметадон\b",
    r"\bбошк[аи]\b",
    r"\bхмур(ый|ого)\b",
    r"\bопт(ом)?\b.*\bрозниц",
    r"\b(mefedron|amfetamin|kokain|geroin|marixuana|chars|ko'knori|nasha)\b",
    r"\b(cocaine|heroin|mdma|\blsd\b|amphetamine|mephedrone|weed|hashish)\b",
    r"\bтелеграм\s*магазин\b",
    r"\b(прода(ю|жа)|куплю)\b.*\b(закладк|меф|сол|шишк)",
]
DRUG_RE = re.compile("|".join(DRUG_PATTERNS), re.IGNORECASE | re.UNICODE)


def nsfw_image(path: Any, threshold: Any = NSFW_THRESHOLD) -> Any:
    """Rasmni tahlil qiladi -> {nsfw, score, labels, suspicious}."""
    dets = _detector().detect(path) or []

    def cls(d: Any) -> Any:
        return d.get("class") or d.get("label") or ""

    def sc(d: Any) -> Any:
        return float(d.get("score", 0.0))

    explicit = [d for d in dets if cls(d) in EXPLICIT and sc(d) >= threshold]
    susp = [
        d
        for d in dets
        if (cls(d) in EXPLICIT and SUSPICIOUS_BAND <= sc(d) < threshold)
        or (cls(d) in SUSPICIOUS and sc(d) >= 0.6)
    ]
    score = max([sc(d) for d in explicit], default=0.0)
    raw_score = max([sc(d) for d in dets if cls(d) in EXPLICIT], default=0.0)
    return {
        "nsfw": bool(explicit),
        "score": round(score, 3),
        "raw_score": round(raw_score, 3),  # chegarasiz max (threshold sweep uchun)
        "labels": sorted({cls(d) for d in explicit}),
        "suspicious": bool(susp) and not explicit,
        "susp_labels": sorted({cls(d) for d in susp}),
    }


def image_full(path: Any, threshold: Any = NSFW_THRESHOLD) -> Any:
    """nsfw_image + rasm o'lchami (w,h) + box koordinatalari (dashboard chizish uchun)."""
    from PIL import Image

    dets = _detector().detect(path) or []

    def cls(d: Any) -> Any:
        return d.get("class") or d.get("label") or ""

    def sc(d: Any) -> Any:
        return float(d.get("score", 0.0))

    explicit = [d for d in dets if cls(d) in EXPLICIT and sc(d) >= threshold]
    raw_score = max([sc(d) for d in dets if cls(d) in EXPLICIT], default=0.0)
    try:
        w, h = Image.open(path).size
    except Exception:
        w, h = 0, 0
    out = [
        {"cls": cls(d), "score": round(sc(d), 3), "box": list(d.get("box") or [])}
        for d in dets
        if sc(d) >= 0.25 and d.get("box")
    ]
    return {
        "nsfw": bool(explicit),
        "score": round(max([sc(d) for d in explicit], default=0.0), 3),
        "raw_score": round(raw_score, 3),
        "labels": sorted({cls(d) for d in explicit}),
        "suspicious": (not explicit) and any(cls(d) in SUSPICIOUS and sc(d) >= 0.6 for d in dets),
        "w": w,
        "h": h,
        "dets": out,
    }


def nsfw_video(path: Any, max_frames: Any = 8, threshold: Any = NSFW_THRESHOLD) -> Any:
    """Videodan kadrlar olib (ffmpeg fps=1), eng yomon kadrni qaytaradi."""
    tmp = tempfile.mkdtemp(prefix="modvid_")
    try:
        subprocess.run(  # noqa: S603 - fixed command with a test-owned argument list, not user input
            [  # noqa: S607 - system tool on PATH by design
                "ffmpeg",
                "-y",
                "-i",
                path,
                "-vf",
                "fps=1",
                "-frames:v",
                str(max_frames),
                os.path.join(tmp, "f%03d.jpg"),
            ],
            capture_output=True,
            timeout=60,
        )
        worst = {
            "nsfw": False,
            "score": 0.0,
            "raw_score": 0.0,
            "labels": [],
            "suspicious": False,
            "susp_labels": [],
        }
        for f in sorted(glob.glob(os.path.join(tmp, "*.jpg"))):
            r = nsfw_image(f, threshold)
            worst["raw_score"] = max(worst["raw_score"], r.get("raw_score", 0.0))
            if r["score"] > worst["score"] or (r["nsfw"] and not worst["nsfw"]):
                for k in ("nsfw", "score", "labels", "suspicious", "susp_labels"):
                    worst[k] = r[k]
        return worst
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def drugs_text(text: Any) -> Any:
    """Matnda narkotik signalini qidiradi -> {drugs, matches}."""
    if not text:
        return {"drugs": False, "matches": []}
    matches = sorted({m.group(0).lower() for m in DRUG_RE.finditer(text)})
    return {"drugs": bool(matches), "matches": matches}


SIGHTENGINE_URL = "https://api.sightengine.com/1.0/check.json"


@external_retry()
async def _sightengine_check(path: str, api_user: str, api_secret: str) -> dict[str, Any]:
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=20)) as session:
        form = aiohttp.FormData()
        form.add_field("models", "nudity-2.1,recreational_drug")
        form.add_field("api_user", api_user)
        form.add_field("api_secret", api_secret)
        media = await asyncio.to_thread(Path(path).read_bytes)
        form.add_field("media", media, filename=os.path.basename(path))
        async with session.post(SIGHTENGINE_URL, data=form) as resp:
            resp.raise_for_status()  # a 5xx must raise so external_retry sees it
            data: dict[str, Any] = await resp.json()
            return data


async def cloud_confirm_nsfw(path: Any) -> Any:
    """Hybrid: shubhali holatda cloud (Sightengine) tasdig'i.
    API kalit yo'q bo'lsa None qaytaradi (stub). Keyin yoqiladi."""
    api_user = os.getenv("SIGHTENGINE_USER")
    api_secret = os.getenv("SIGHTENGINE_SECRET")
    if not (api_user and api_secret):
        return None  # kalit yo'q -> cloud o'tkazib yuboriladi
    try:
        r = await _sightengine_check(path, api_user, api_secret)
        nud = r.get("nudity", {})
        sexual = max(
            nud.get("sexual_activity", 0), nud.get("sexual_display", 0), nud.get("erotica", 0)
        )
        drug = r.get("recreational_drug", {}).get("prob", 0)
        return {"nsfw": sexual >= 0.6, "drug": drug >= 0.6, "sexual": sexual, "drug_prob": drug}
    except Exception as e:
        return {"error": str(e)}


if __name__ == "__main__":
    # Test: xavfsiz rasm + matn namunalari (haqiqiy NSFW kontentsiz)
    from PIL import Image

    Image.new("RGB", (320, 320), (110, 140, 190)).save("/tmp/safe_test.jpg")  # noqa: S108 - self-test sample path, as in the original script
    print("Xavfsiz rasm:", nsfw_image("/tmp/safe_test.jpg"))  # noqa: S108 - self-test sample path, as in the original script
    print()
    samples = [
        "Salom hammaga, bugun dars bormi?",
        "продам закладки меф соль опт розница пиши",
        "Yangi loyiha haqida gaplashaylik",
        "cocaine and mdma for sale dm me",
    ]
    for s in samples:
        r = drugs_text(s)
        flag = "🚫 NARKOTIK" if r["drugs"] else "✅ toza"
        print(f"  {flag:14s} | {s[:45]!r}  matches={r['matches']}")
