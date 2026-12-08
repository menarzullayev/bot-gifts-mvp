"""
Bitta papkadagi (bir yorliqli) rasm/video'larni detektor orqali o'tkazib,
RECALL + skor taqsimoti + threshold-sweep + NudeNet yorliq chastotasini
hisoblaydi va MARKDOWN report yozadi. Rasm OCHILMAYDI — faqat raqamlar.

Ishlatish:
    ./venv/bin/python mod_eval_dir.py <papka> <report.md> [label]
"""

import collections
import csv
import glob
import os
import sys
from datetime import datetime
from typing import Any

from gifts_mvp.modules.moderation.infrastructure import detector as det

IMG = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif"}
VID = {".mp4", ".webm", ".mkv", ".mov", ".avi", ".m4v"}


def main(folder: Any, report_path: Any, label: Any = "positive (porno kutilmoqda)") -> None:
    files = [
        p
        for p in sorted(glob.glob(os.path.join(folder, "*")))
        if os.path.splitext(p)[1].lower() in (IMG | VID)
    ]
    rows = []
    for i, p in enumerate(files, 1):
        ext = os.path.splitext(p)[1].lower()
        try:
            r = det.nsfw_video(p) if ext in VID else det.nsfw_image(p)
        except Exception as e:
            r = {"raw_score": -1.0, "nsfw": False, "labels": [], "susp_labels": [], "err": str(e)}
        rows.append((os.path.basename(p), ext in VID, r))
        if i % 25 == 0:
            print(f"  ... {i}/{len(files)}")

    n = len(rows)
    thr = det.NSFW_THRESHOLD
    ok = [r for _, _, r in rows if r["raw_score"] >= 0]  # xatosizlar
    errs = n - len(ok)
    detected = sum(1 for r in ok if r["raw_score"] >= thr)
    susp = sum(1 for r in ok if r["raw_score"] < thr and r.get("suspicious"))
    recall = detected / len(ok) if ok else 0

    # skor buckets
    buckets: collections.Counter[str] = collections.Counter()
    for r in ok:
        s = r["raw_score"]
        b = (
            "0.00 (hech narsa)"
            if s == 0
            else f"{int(s * 10) / 10:.1f}–{int(s * 10) / 10 + 0.1:.1f}"
        )
        buckets[b] += 1

    # NudeNet yorliq chastotasi
    lf: collections.Counter[str] = collections.Counter()
    for r in ok:
        for l in r["labels"]:  # noqa: E741 - name kept from the original report script
            lf[l] += 1

    # threshold sweep
    sweep = [
        (ti / 100, sum(1 for r in ok if r["raw_score"] >= ti / 100) / len(ok) if ok else 0)
        for ti in range(20, 80, 5)
    ]

    # CSV
    csv_path = os.path.splitext(report_path)[0] + ".csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["file", "is_video", "raw_score", "nsfw@%.2f" % thr, "labels"])  # noqa: UP031 - message format kept from the original script
        for name, isv, r in rows:
            w.writerow(
                [name, isv, r["raw_score"], r["raw_score"] >= thr, ";".join(r.get("labels", []))]
            )

    # Markdown report
    L = []  # noqa: N806 - name kept from the original report script
    L.append("# NSFW Detektor — Baholash Hisoboti\n")
    L.append(f"- **Papka:** `{folder}`")
    L.append(f"- **Yorliq (ground-truth):** {label}")
    L.append(f"- **Sana:** {datetime.now():%Y-%m-%d %H:%M}")  # noqa: DTZ005 - local wall-clock time is the original behaviour
    L.append(f"- **Model:** NudeNet (lokal), chegara = {thr}\n")
    L.append("## Xulosa")
    L.append("| Ko'rsatkich | Qiymat |")
    L.append("|---|---|")
    L.append(f"| Jami fayl (rasm/video) | {n} |")
    L.append(f"| Muvaffaqiyatli tahlil | {len(ok)} (xato: {errs}) |")
    L.append(f"| **NSFW aniqlandi (recall)** | **{detected}/{len(ok)} = {recall:.0%}** |")
    L.append(f"| Shubhali (cloud kerak) | {susp} |")
    L.append(f"| Aniqlanmadi | {len(ok) - detected - susp} |\n")
    L.append("## Threshold sweep")
    L.append("| chegara | recall |")
    L.append("|---|---|")
    for t, rc in sweep:
        L.append(f"| {t:.2f} | {rc:.0%} |")
    L.append("")
    L.append("## Skor taqsimoti")
    L.append("| raw_score oralig'i | fayllar |")
    L.append("|---|---|")
    for b in sorted(buckets):
        L.append(f"| {b} | {buckets[b]} |")
    L.append("")
    L.append("## Eng ko'p NudeNet yorliqlari (aniqlangan)")
    L.append("| yorliq | soni |")
    L.append("|---|---|")
    for lab, c in lf.most_common(12):
        L.append(f"| {lab} | {c} |")
    L.append("")
    L.append("## Izoh")
    L.append("- Bu papka asosan kattalar (kollej) pornosi → recall = ushlash darajasi.")
    L.append(
        "- 'Aniqlanmagan' fayllar odatda **yalang'ochlik bo'lmagan** (suggestive/sexy, kiyimli) "
        "yoki NudeNet zaif holatlar (chizma, kollaj, kichik o'lcham) — bu kutilgan."
    )
    L.append(f"- To'liq per-fayl natija: `{os.path.basename(csv_path)}`")
    L.append(
        "\n> ⚠️ Faqat 18+ kattalar. CSAM/noqonuniy toifalar qayta ishlanmadi. Sinov tugagach purge."
    )
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(L))

    print(f"\n✅ Report: {report_path}")
    print(f"✅ CSV   : {csv_path}")
    print(f"   recall={recall:.0%} ({detected}/{len(ok)}), shubhali={susp}, xato={errs}")


if __name__ == "__main__":
    folder = sys.argv[1]
    report = sys.argv[2] if len(sys.argv) > 2 else "report.md"
    label = sys.argv[3] if len(sys.argv) > 3 else "positive (porno kutilmoqda)"
    main(folder, report, label)
