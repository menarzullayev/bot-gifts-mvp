"""
Barcha test_* papkalaridagi rasm/video'larni detektor orqali skanerlab,
bitta all_results.json yozadi (dashboard uchun manba). Rasm ko'rsatilmaydi.

Ishlatish:
    ./venv/bin/python mod_scan_all.py [base_dir] [out.json]
"""

import glob
import json
import os
from typing import Any

from gifts_mvp.modules.moderation.infrastructure import detector as det
from gifts_mvp.shared.settings import MEDIA_ROOT

# (base_papka, kalit_prefiksi) — age_college kalitlari prefikssiz (label'lar saqlanadi)
BASES = [
    (os.path.join(MEDIA_ROOT, "TEST/ALL_URLS/raw_data/age_college"), ""),
    (os.path.join(MEDIA_ROOT, "TEST/ALL_URLS/raw_data/age_mature"), "mature__"),
    (os.path.join(MEDIA_ROOT, "TEST/ALL_URLS/raw_data/age_milf"), "milf__"),
    (os.path.join(MEDIA_ROOT, "TEST/ALL_URLS/raw_data/SUGGESTIVE"), "sugg__"),
]
OUT = os.path.join(MEDIA_ROOT, "TEST/all_results.json")
IMG = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif"}
VID = {".mp4", ".webm", ".mkv", ".mov", ".avi", ".m4v"}
THR = det.NSFW_THRESHOLD


def scan_folder(d: Any) -> Any:
    files = [
        p
        for p in sorted(glob.glob(os.path.join(d, "*")))
        if os.path.splitext(p)[1].lower() in (IMG | VID)
    ]
    items = []
    for p in files:
        ext = os.path.splitext(p)[1].lower()
        isv = ext in VID
        try:
            r = det.nsfw_video(p) if isv else det.image_full(p)
        except Exception as e:
            r = {"raw_score": -1.0, "labels": [], "w": 0, "h": 0, "dets": []}
            print(f"   xato {os.path.basename(p)}: {type(e).__name__}")
        s = float(r.get("raw_score", 0.0))
        items.append(
            {
                "file": os.path.basename(p),
                "score": round(s, 3),
                "is_video": isv,
                "labels": ";".join(r.get("labels", [])),
                "model": "detected" if s >= THR else ("zero" if s == 0 else "low"),
                "w": r.get("w", 0),
                "h": r.get("h", 0),
                "dets": r.get("dets", []),
            }
        )
    return items


def count_files(d: Any) -> Any:
    return sum(
        1 for p in glob.glob(os.path.join(d, "*")) if os.path.splitext(p)[1].lower() in (IMG | VID)
    )


def main() -> None:
    existing = {}
    if os.path.exists(OUT):
        try:
            existing = json.load(open(OUT, encoding="utf-8")).get("folders", {})  # noqa: SIM115 - file closed by the caller or the script's end, as in the original
        except Exception:
            existing = {}
    folders = {}
    for base, prefix in BASES:
        dirs = sorted(d for d in glob.glob(os.path.join(base, "test_*")) if os.path.isdir(d))
        print(f"Base: {base} ({len(dirs)} papka)")
        for d in dirs:
            key = prefix + os.path.basename(d)
            nfiles = count_files(d)
            if nfiles == 0:
                continue
            old = existing.get(key)
            if (
                old
                and old.get("path") == d
                and len(old.get("items", [])) == nfiles
                and old["items"]
                and "dets" in old["items"][0]
            ):
                folders[key] = old
                print(f"  {key}: {nfiles} rasm (cached)")
                continue
            items = scan_folder(d)
            det_n = sum(1 for i in items if i["model"] == "detected")
            folders[key] = {"path": d, "items": items}
            print(f"  {key}: {len(items)} rasm | NSFW {det_n} ({100 * det_n // len(items)}%)")
    json.dump(
        {"thr": THR, "folders": folders},
        open(OUT, "w", encoding="utf-8"),  # noqa: SIM115 - file closed by the caller or the script's end, as in the original
        ensure_ascii=False,
        indent=1,
    )
    total = sum(len(f["items"]) for f in folders.values())
    print(f"\n✅ {len(folders)} papka, {total} rasm -> {OUT}")


if __name__ == "__main__":
    main()
