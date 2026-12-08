"""
NSFW detektor BAHOLASH harness'i (labeled test-set bo'yicha metrikalar).
testset/0_neutral, 1_mild, 2_medium, 3_extreme papkalaridagi fayllarni
detektor orqali o'tkazib, Recall / FPR / Precision / F1 va threshold-sweep beradi.
Faqat raqamli metrikalar (rasm ko'rsatilmaydi).

Ishlatish: ./venv/bin/python mod_eval.py
"""

import csv
import glob
import os
from typing import Any

from gifts_mvp.modules.moderation.infrastructure import detector as det
from gifts_mvp.shared.settings import MEDIA_ROOT

TESTSET = os.path.join(MEDIA_ROOT, "NSFW/testset")
SEV = {"0_neutral": 0, "1_mild": 1, "2_medium": 2, "3_extreme": 3}
IMG = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif"}
VID = {".mp4", ".webm", ".mkv", ".mov", ".avi", ".m4v"}
THR = det.NSFW_THRESHOLD


def main() -> Any:
    items = []  # (severity, path, is_video, raw_score, result)
    for folder, sev in SEV.items():
        for p in sorted(glob.glob(os.path.join(TESTSET, folder, "*"))):
            ext = os.path.splitext(p)[1].lower()
            if ext in VID:
                r = det.nsfw_video(p)
            elif ext in IMG:
                r = det.nsfw_image(p)
            else:
                continue
            items.append((sev, p, ext in VID, float(r.get("raw_score", 0.0)), r))

    if not items:
        print("⚠️ testset bo'sh. Fayllarni papkalarga joylang:")
        for f in SEV:
            print("   ", os.path.join(TESTSET, f))
        return

    pos = [it for it in items if it[0] >= 1]
    neg = [it for it in items if it[0] == 0]

    def hit(it: Any, t: Any = THR) -> Any:
        return it[3] >= t

    TP = sum(hit(it) for it in pos)  # noqa: N806 - name kept from the original report script
    FN = len(pos) - TP  # noqa: F841, N806 - name kept from the original report script; value kept from the original report script
    FP = sum(hit(it) for it in neg)  # noqa: N806 - name kept from the original report script
    TN = len(neg) - FP  # noqa: F841, N806 - name kept from the original report script; value kept from the original report script
    recall = TP / len(pos) if pos else 0.0
    prec = TP / (TP + FP) if (TP + FP) else 0.0
    fpr = FP / len(neg) if neg else 0.0
    f1 = 2 * prec * recall / (prec + recall) if (prec + recall) else 0.0

    print(f"\n=========== BAHOLASH (threshold={THR}) ===========")
    print(f"  Jami: {len(items)}  (porno={len(pos)}, neutral={len(neg)})")
    print(f"  Recall  (porno ushlash) : {TP}/{len(pos)} = {recall:.0%}")
    print(f"  FPR     (noto'g'ri flag): {FP}/{len(neg)} = {fpr:.0%}")
    print(f"  Precision={prec:.0%}   F1={f1:.0%}")
    print("  --- darajalar bo'yicha recall ---")
    for sev, name in [(3, "o'ta (extreme)"), (2, "o'rtacha (medium)"), (1, "mayda (mild)")]:
        s = [it for it in items if it[0] == sev]
        if s:
            d = sum(hit(it) for it in s)
            print(f"    {name:18s}: {d}/{len(s)} = {d / len(s):.0%}")

    med = [it for it in items if it[0] >= 2]
    mild = [it for it in items if it[0] >= 1]
    print("\n  THRESHOLD SWEEP (eng yaxshi chegarani tanlash uchun):")
    print(f"  {'thr':>5} {'recall≥medium':>14} {'recall≥mild':>12} {'neutral FPR':>13}")
    for ti in range(30, 75, 5):
        t = ti / 100
        rm = sum(it[3] >= t for it in med) / len(med) if med else 0
        rl = sum(it[3] >= t for it in mild) / len(mild) if mild else 0
        fp = sum(it[3] >= t for it in neg) / len(neg) if neg else 0
        print(f"  {t:>5.2f} {rm:>13.0%} {rl:>11.0%} {fp:>12.0%}")

    csv_path = os.path.join(TESTSET, "eval_results.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as f:  # type: ignore[assignment]
        w = csv.writer(f)  # type: ignore[arg-type]
        w.writerow(["severity", "file", "is_video", "raw_score", "nsfw@thr", "labels"])
        for sev, p, is_v, rs, r in items:
            w.writerow([sev, os.path.basename(p), is_v, rs, r["nsfw"], ";".join(r["labels"])])
    print(f"\n  CSV: {csv_path}")
    print("  ⚠️ Sinov tugagach papkani tozalang. CSAM bo'lsa -> Telegram report, saqlamang.")


if __name__ == "__main__":
    main()
