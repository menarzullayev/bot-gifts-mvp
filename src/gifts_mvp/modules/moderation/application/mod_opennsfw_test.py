"""
opennsfw2 (umumiy NSFW/erotik ehtimol) ni SUGGESTIVE to'plamga qo'llab,
NudeNet'ning kamchiligini (kiyimli/suggestive) qanchalik to'ldirishini o'lchaydi.
Har item'ga 'nsfw2' (0-1) qo'shadi va all_results.json ga yozadi.
"""

import json
import os
from typing import Any

import numpy as np
import opennsfw2 as n2
from PIL import Image

from gifts_mvp.shared.settings import MEDIA_ROOT

RESULTS = os.path.join(MEDIA_ROOT, "TEST/all_results.json")
KEY = "sugg__test_full"
CHUNK = 64

d = json.load(open(RESULTS, encoding="utf-8"))  # noqa: SIM115 - file closed by the caller or the script's end, as in the original
fol = d["folders"][KEY]
base = fol["path"]
items = fol["items"]
print(f"{KEY}: {len(items)} rasm | model yuklanmoqda...", flush=True)
model = n2.make_open_nsfw_model()


def prep(p: Any) -> Any:
    img = Image.open(p).convert("RGB")
    return n2.preprocess_image(img, n2.Preprocessing.YAHOO)


probs = [None] * len(items)
buf, idx, done = [], [], 0
for k, it in enumerate(items):
    try:
        buf.append(prep(os.path.join(base, it["file"])))
        idx.append(k)
    except Exception:
        probs[k] = -1.0  # type: ignore[call-overload]  # value set to a float in a list[Any] created by the original code
    if (len(buf) >= CHUNK or k == len(items) - 1) and buf:
        preds = model.predict(np.array(buf), verbose=0)
        for j, kk in enumerate(idx):
            probs[kk] = float(preds[j][1])  # type: ignore[call-overload]  # value set to a float in a list[Any] created by the original code
        done += len(buf)
        buf, idx = [], []
        print(f"  {done}/{len(items)}", flush=True)

for it, pr in zip(items, probs, strict=False):
    it["nsfw2"] = round(pr if pr is not None else -1.0, 3)
json.dump(d, open(RESULTS, "w", encoding="utf-8"), ensure_ascii=False, indent=1)  # noqa: SIM115 - file closed by the caller or the script's end, as in the original

# ---- HISOBOT ----
n = len(items)
nd_det = [i for i in items if i["model"] == "detected"]
nd_zero = [i for i in items if i["model"] == "zero"]
print("\n================= NATIJA (SUGGESTIVE 1436) =================")
print(f"NudeNet yolg'iz recall      : {len(nd_det)}/{n} = {100 * len(nd_det) // n}%")
print(f"NudeNet-0.00 (o'tkazilgan)  : {len(nd_zero)}")
print("opennsfw2 qo'shilганda:")  # noqa: RUF001 - text in the original language on purpose
for T in (0.50, 0.70, 0.85):
    of = sum(1 for i in items if (i.get("nsfw2") or 0) >= T)
    comb = sum(1 for i in items if i["model"] == "detected" or (i.get("nsfw2") or 0) >= T)
    rec = sum(1 for i in nd_zero if (i.get("nsfw2") or 0) >= T)
    print(
        f"  o2≥{T:.2f}: o2-flag {of} ({100 * of // n}%) | BIRLASHGAN recall {comb}"
        f"({100 * comb // n}%) | 0.00 dan qaytarildi {rec}/{len(nd_zero)} "
        f"({100 * rec // max(len(nd_zero), 1)}%)"
    )
print("✅ nsfw2 skorlari all_results.json ga yozildi")
