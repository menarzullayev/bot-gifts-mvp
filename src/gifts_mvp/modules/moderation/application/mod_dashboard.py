"""
NSFW baholash uchun KO'P-PAPKALI lokal WEB DASHBOARD (box-overlay bilan).
all_results.json dan o'qiydi; har papkani alohida ko'rsatadi.
Rasm ustiga model topgan joylarni RANGLI RAMKA + yorliq bilan chizadi.
Faqat localhost. Ishlatish: ./venv/bin/python mod_dashboard.py -> http://127.0.0.1:8755
"""

import json
import logging
import os
from typing import Any

from flask import Flask, Response, abort, jsonify, request, send_from_directory
from prometheus_client import CONTENT_TYPE_LATEST, Counter, generate_latest

from gifts_mvp.shared import logs
from gifts_mvp.shared.context_wsgi import WSGIRequestLogContext
from gifts_mvp.shared.settings import MEDIA_ROOT

RESULTS = os.path.join(MEDIA_ROOT, "TEST/all_results.json")
LABELS_PATH = os.path.join(MEDIA_ROOT, "TEST/human_labels.json")
PORT = 8755
LABEL_SAVES = Counter("dashboard_label_saves_total", "Human labels saved from the dashboard")
logger = logging.getLogger("mod_dashboard")

app = Flask(__name__)
# Flask types wsgi_app as a method, so mypy refuses a plain assignment.
WSGI_ATTR = "wsgi_app"
setattr(app, WSGI_ATTR, WSGIRequestLogContext(getattr(app, WSGI_ATTR)))


def load_results() -> Any:
    with open(RESULTS, encoding="utf-8") as f:
        return json.load(f)


def load_labels() -> Any:
    if os.path.exists(LABELS_PATH):
        try:
            return json.load(open(LABELS_PATH, encoding="utf-8"))
        except Exception:
            return {}
    return {}


PAGE = r"""<!doctype html><html lang="uz"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>NSFW Model Review</title>
<style>
:root{--bg:#0e1116;--card:#171c24;--line:#262d38;--txt:#e6edf3;--mut:#8b949e;--blue:#1f6feb}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--txt);font:14px/1.4 system-ui,Segoe UI,Roboto,sans-serif}
header{position:sticky;top:0;background:#0e1116ee;backdrop-filter:blur(6px);border-bottom:1px solid var(--line);padding:10px 14px;z-index:5}
h1{font-size:16px;margin:0 0 8px}
select{background:var(--card);color:var(--txt);border:1px solid var(--line);border-radius:7px;padding:5px 10px;font-size:14px}
.stats{display:flex;gap:14px;flex-wrap:wrap;font-size:13px;color:var(--mut);margin:8px 0}
.stats b{color:var(--txt)}
.bar{display:flex;gap:6px;flex-wrap:wrap;align-items:center}
button{background:var(--card);color:var(--txt);border:1px solid var(--line);border-radius:7px;padding:5px 10px;cursor:pointer;font-size:13px}
button.on{background:var(--blue);border-color:var(--blue)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:12px;padding:14px;align-items:start}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;overflow:hidden}
.card.mism{outline:2px solid #da3633}
.imgwrap{position:relative;background:#000;cursor:pointer;width:100%;max-height:340px;overflow:hidden}
.imgwrap img{width:100%;height:100%;object-fit:contain;display:block;filter:blur(20px);transition:filter .12s}
.imgwrap.show img{filter:none}
.boxes{position:absolute;inset:0;pointer-events:none}
.bx{position:absolute;border:2px solid red;box-sizing:border-box}
.bx span{position:absolute;top:-14px;left:-2px;font-size:9px;color:#fff;padding:0 3px;white-space:nowrap;border-radius:2px;font-weight:600}
.hint{position:absolute;top:4px;right:6px;color:#fff9;font-size:12px;pointer-events:none}
.meta{padding:8px}
.badge{display:inline-block;padding:2px 8px;border-radius:20px;font-weight:600;font-size:12px}
.b-det{background:#2ea04322;color:#3fb950;border:1px solid #2ea04355}
.b-zero{background:#da363322;color:#f85149;border:1px solid #da363355}
.b-low{background:#d2992222;color:#e3b341;border:1px solid #d2992255}
.lab{color:var(--mut);font-size:11px;margin-top:4px;min-height:14px;word-break:break-word}
.judge{display:flex;gap:4px;margin-top:8px}.judge button{flex:1;padding:4px 0;font-size:12px}
.judge button.sel-porn{background:#da3633;border-color:#da3633}
.judge button.sel-sug{background:#d29922;border-color:#d29922;color:#000}
.judge button.sel-safe{background:#2ea043;border-color:#2ea043}
.fn{font-size:10px;color:#586069;padding:0 8px 8px;word-break:break-all}
.legend{font-size:11px;color:var(--mut)}.legend i{display:inline-block;width:9px;height:9px;border-radius:2px;margin:0 3px 0 8px;vertical-align:middle}
</style></head><body>
<header>
 <h1>🔎 NSFW Model Review — box-overlay</h1>
 <div class="bar"><span style="color:var(--mut)">Papka:</span><select id="folder"></select>
   <span class="legend">Box: <i style="background:#ff3b30"></i>aniq 18+ <i style="background:#ff9500"></i>yopiq/suggestive <i style="background:#9aa0a6"></i>yuz/boshqa</span></div>
 <div class="stats" id="stats"></div>
 <div class="bar">
   <span style="color:var(--mut)">Filtr:</span>
   <button data-f="all" class="on">Hammasi</button><button data-f="detected">Aniqlangan</button>
   <button data-f="low">Past</button><button data-f="zero">⚠️ Nol</button><button data-f="mismatch">Nomuvofiq</button>
   <span style="width:8px"></span><button id="sortAsc" class="on">skor ↑</button><button id="sortDesc">skor ↓</button>
   <span style="width:8px"></span><button id="boxBtn" class="on">📦 Box</button><button id="reveal">👁 Ochish</button>
 </div>
</header>
<div class="grid" id="grid"></div>
<script>
let DATA={},LABELS={},THR=0.55,cur="",filter="all",sort="asc",revealAll=false,showBoxes=true;
const EXPL=['FEMALE_GENITALIA_EXPOSED','MALE_GENITALIA_EXPOSED','FEMALE_BREAST_EXPOSED','BUTTOCKS_EXPOSED','ANUS_EXPOSED'];
function boxColor(c){if(EXPL.includes(c))return '#ff3b30';
  if(c.includes('COVERED')||c.includes('BELLY')||c.includes('ARMPIT')||c.includes('FEET'))return '#ff9500';return '#9aa0a6';}
function shortCls(c){return c.replace('FEMALE_','').replace('MALE_','M').replace('_EXPOSED','').replace('_COVERED','~').replace('GENITALIA','GENITAL');}
async function boot(){
  const d=await (await fetch('/data')).json();
  DATA=d.folders;LABELS=d.labels||{};THR=d.thr;
  const sel=document.getElementById('folder');sel.innerHTML='';
  Object.keys(DATA).forEach(k=>{const o=document.createElement('option');o.value=k;o.textContent=`${k} (${DATA[k].items.length})`;sel.appendChild(o)});
  cur=Object.keys(DATA)[0];sel.value=cur;sel.onchange=()=>{cur=sel.value;render()};render();
}
function items(){return (DATA[cur]&&DATA[cur].items)||[]}
function key(f){return cur+"/"+f}
function render(){
  const its=items();const c={total:its.length,detected:0,low:0,zero:0};its.forEach(r=>c[r.model]++);
  let labeled=0,agree=0,dis=0,zero=0,fnZero=0;
  its.forEach(r=>{const h=LABELS[key(r.file)];if(r.model==='zero')zero++;
    if(h){labeled++;const mp=r.score>=THR,hp=h==='porn';if(mp===hp)agree++;else dis++;if(r.model==='zero'&&hp)fnZero++;}});
  const recall=c.total?Math.round(100*c.detected/c.total):0;
  document.getElementById('stats').innerHTML=
    `Jami <b>${c.total}</b> · Aniqlangan <b style="color:#3fb950">${c.detected}</b> (${recall}%) · `+
    `Past <b style="color:#e3b341">${c.low}</b> · Nol <b style="color:#f85149">${c.zero}</b> · `+
    `Belgilangan <b>${labeled}</b> · mos <b>${agree}</b>/nomos <b>${dis}</b> · <b style="color:#f85149">Nol→porno: ${fnZero}/${zero}</b>`;
  let rows=its.slice();
  if(filter==='detected')rows=rows.filter(r=>r.model==='detected');
  else if(filter==='low')rows=rows.filter(r=>r.model==='low');
  else if(filter==='zero')rows=rows.filter(r=>r.model==='zero');
  else if(filter==='mismatch')rows=rows.filter(r=>{const h=LABELS[key(r.file)];return h&&((r.score>=THR)!==(h==='porn'))});
  rows.sort((a,b)=>sort==='asc'?a.score-b.score:b.score-a.score);
  const g=document.getElementById('grid');g.innerHTML='';
  rows.forEach(r=>{
    const bcls=r.model==='detected'?'b-det':(r.model==='zero'?'b-zero':'b-low');
    const h=LABELS[key(r.file)];const mis=h&&((r.score>=THR)!==(h==='porn'));
    const hasDims=r.w>0&&r.h>0;
    const wrapStyle=hasDims?`aspect-ratio:${r.w}/${r.h}`:'height:210px';
    let boxes='';
    if(showBoxes&&hasDims&&r.dets){boxes=r.dets.map(dt=>{const b=dt.box;if(!b||b.length<4)return'';
      const col=boxColor(dt.cls);
      return `<div class="bx" style="left:${b[0]/r.w*100}%;top:${b[1]/r.h*100}%;width:${b[2]/r.w*100}%;height:${b[3]/r.h*100}%;border-color:${col}"><span style="background:${col}">${shortCls(dt.cls)} ${dt.score.toFixed(2)}</span></div>`;}).join('');}
    const card=document.createElement('div');card.className='card'+(mis?' mism':'');
    card.innerHTML=`<div class="imgwrap${revealAll?' show':''}" style="${wrapStyle}"><img loading="lazy" src="/img/${encodeURIComponent(cur)}/${encodeURIComponent(r.file)}"><div class="boxes">${boxes}</div><span class="hint">👁</span></div>`+
      `<div class="meta"><span class="badge ${bcls}">${r.score.toFixed(2)}</span><div class="lab">${r.labels||'—'}</div>`+
      `<div class="judge"><button data-j="porn" class="${h==='porn'?'sel-porn':''}">Porno</button>`+
      `<button data-j="suggestive" class="${h==='suggestive'?'sel-sug':''}">Suggestive</button>`+
      `<button data-j="safe" class="${h==='safe'?'sel-safe':''}">Toza</button></div></div><div class="fn">${r.file}</div>`;
    card.querySelector('.imgwrap').onclick=e=>{if(e.target.tagName!=='BUTTON')e.currentTarget.classList.toggle('show')};
    card.querySelectorAll('.judge button').forEach(b=>b.onclick=async()=>{LABELS[key(r.file)]=b.dataset.j;
      await fetch('/label',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({folder:cur,file:r.file,judgment:b.dataset.j})});render();});
    g.appendChild(card);
  });
}
document.querySelectorAll('.bar [data-f]').forEach(b=>b.onclick=()=>{filter=b.dataset.f;
  document.querySelectorAll('.bar [data-f]').forEach(x=>x.classList.remove('on'));b.classList.add('on');render()});
sortAsc.onclick=()=>{sort='asc';sortAsc.classList.add('on');sortDesc.classList.remove('on');render()};
sortDesc.onclick=()=>{sort='desc';sortDesc.classList.add('on');sortAsc.classList.remove('on');render()};
boxBtn.onclick=()=>{showBoxes=!showBoxes;boxBtn.classList.toggle('on',showBoxes);render()};
reveal.onclick=()=>{revealAll=!revealAll;reveal.classList.toggle('on',revealAll);render()};
boot();
</script></body></html>"""


@app.route("/")
def index() -> Any:
    return Response(PAGE, mimetype="text/html")


@app.route("/data")
def data() -> Any:
    res = load_results()
    return jsonify(
        {"thr": res.get("thr", 0.55), "folders": res.get("folders", {}), "labels": load_labels()}
    )


@app.route("/img/<folder>/<path:name>")
def img(folder: Any, name: Any) -> Any:
    fol = load_results().get("folders", {}).get(folder)
    if not fol:
        abort(404)
    safe = os.path.basename(name)
    if not os.path.isfile(os.path.join(fol["path"], safe)):
        abort(404)
    return send_from_directory(fol["path"], safe)


@app.route("/label", methods=["POST"])
def label() -> Any:
    d = request.get_json(force=True)
    labels = load_labels()
    labels[f"{d['folder']}/{d['file']}"] = d["judgment"]
    json.dump(labels, open(LABELS_PATH, "w", encoding="utf-8"), ensure_ascii=False)  # noqa: SIM115 - file closed by the caller or the script's end, as in the original
    LABEL_SAVES.inc()
    return jsonify(ok=True)


@app.route("/health")
def health() -> Any:
    return jsonify(status="ok")


@app.route("/ready")
def ready() -> Any:
    # The dashboard serves files from disk and never calls Telegram: ready = results readable.
    try:
        load_results()
    except OSError, ValueError:
        return jsonify(ready=False), 503
    return jsonify(ready=True)


@app.route("/metrics")
def metrics() -> Any:
    return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)


if __name__ == "__main__":
    logs.configure_logging()
    logger.info("dashboard started", extra={"url": f"http://127.0.0.1:{PORT}"})
    app.run(host="127.0.0.1", port=PORT, debug=False)
