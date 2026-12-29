"""Build the offline return-speed comparison from the route CSV."""
import csv
import gzip
import json
from pathlib import Path
from return_speed import POLICIES, m

ROOT = Path(__file__).resolve().parent


def dataset():
    with gzip.open(ROOT/'output/return_speed.csv.gz', 'rt') as f:
        rows = list(csv.DictReader(f))
    def series(orientation, route, policy):
        cases = [r for r in rows if (r['orientation'], r['route'], r['policy'])
                 == (orientation, route, policy)]
        if len(cases) != m.TRIALS*len(m.core.DIFFICULTIES) or any(int(r['targets']) == 0 for r in cases):
            raise ValueError('Viewer expects the published 90 nonempty worlds')
        return [[float(r['final_min_mps']), float(r['any_abort_min_mps']), int(r['steps']),
                 int(r['correct'])/int(r['targets'])] for r in cases]
    return [[series(a, b, p) for p in POLICIES] for a in m.MAPS for b in m.ROUTES]


PAGE = r"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>CERBERUS · How slow can the return flight be?</title>
<style>
*{box-sizing:border-box}
:root{--ink:#1b2827;--rule:#c9cec7;--accent:#14615c;--soft:#e2e7e0;--warning:#a93a16}
body{font:16px/1.42 Arial,sans-serif;color:var(--ink);background:#faf9f4;margin:0;font-variant-numeric:tabular-nums}
main{margin:auto;max-width:980px;padding:30px 40px}
header,footer,.line{display:flex;align-items:center;justify-content:space-between;gap:10px}
header,footer,.meta,output,select{font:12px/1.4 "Courier New",monospace}
header{border-top:3px solid;padding:11px 0;text-transform:uppercase;letter-spacing:.09em}
header strong{color:var(--accent);font-size:15px}
h1{font:normal clamp(30px,4.4vw,45px)/1.08 Georgia,serif;letter-spacing:-.035em;margin:18px 0 10px}
p{margin:0 0 21px;max-width:775px;color:#42504c}
form,.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:26px}
form{padding:15px 0 18px;border-block:1px solid var(--rule);margin-bottom:26px}
label,.meta,dt{color:#45524c;font-size:13px}
select,input{width:100%;height:32px;margin:6px 0 0;accent-color:var(--accent);color:inherit}
select{background:#faf9f4;border:1px solid #939c94;border-radius:0;font-size:14px;padding:4px}
output{font-size:14px;color:var(--accent);font-weight:bold}
h2{font-size:17px;margin:0 0 4px}
.fig{font:normal 34px Georgia,serif;margin-top:10px}
.fig span{font:14px Arial,sans-serif;color:#52605b}
dl{margin:14px 0 0}
dl div{display:flex;justify-content:space-between;gap:4px;border-top:1px solid var(--rule);padding:6px 0;align-items:baseline}
dd{margin:0;font-size:14px;font-weight:bold}
.matrix{display:grid;gap:3px;grid-template-columns:repeat(15,1fr);margin:10px 0 0}
i{background:var(--soft);aspect-ratio:1}
i.on{background:var(--accent)}
i.bad{background:var(--warning)}
aside{border-left:3px solid var(--accent);padding-left:14px;margin:22px 0;font-size:15px;max-width:840px}
footer{color:#45524c;border-top:1px solid var(--rule);padding-top:11px;flex-wrap:wrap}
button{border:none;border-bottom:1px solid;background:none;color:var(--accent);font:inherit;padding:0;cursor:pointer}
@media(max-width:720px){main{padding:20px}form,.grid{grid-template-columns:1fr;gap:13px}header{font-size:10px}section+section{border-top:2px solid;padding-top:16px}header strong{font-size:12px}.matrix{max-width:380px}h1{margin-top:10px}}
</style>
<main>
<header><strong>CERBERUS</strong><span>Search flight   /   Return</span></header>
<h1>How slow can the return flight be?</h1>
<p>Each square represents one simulated search. Rust marks a route that returns with less than 3 Wh. The planner flies the search at 2 m/s. Adjust the speed of the last leg.</p>
<form>
<label><span class="line">Return speed <output id="value"></output></span><input type="range" min="1" max="2" step=".01" value="1.5" id="speed"></label>
<label>Map orientation<select id="map"><option>Aligned</option><option>Columns reversed</option></select></label>
<label>Search policy<select id="route"><option>Supplied map</option><option>Adaptive ranking</option></select></label>
</form>
<div class="grid" aria-live="polite" id="cards"></div>
<aside id="note"></aside>
<footer><span>90 paired worlds · 20 Wh allocation · 532.71 W in transit</span><button type="button" id="reset">Reset settings</button></footer>
</main>
<script>
const data = __DATA__;
const el = id => document.getElementById(id);
const labels = ['Cruise estimate','Fixed allowance','Distance allowance'];
const desc = ['Plan at 2 m/s','Add 0.663 Wh everywhere','Plan each return at 1.5 m/s'];
function render(){
  const v=Number(el('speed').value);
  el('value').textContent=v.toFixed(2)+' m/s';
  const groups=data[2*el('map').selectedIndex+el('route').selectedIndex];
  const counts=[];
  el('cards').innerHTML=groups.map((rows,i)=>{
    const low=rows.filter(r=>r[0]>v).length;
    counts.push(low);
    const abort=rows.filter(r=>r[1]>v).length;
    const avg=k=>rows.reduce((acc,r)=>acc+r[k],0)/rows.length;
    const tiles=rows.map(r=>'<i class="'+(r[0]>v?'bad':'on')+'"></i>').join('');
    return `<section><h2>${labels[i]}</h2><div class="meta">${desc[i]}</div>
    <div class="fig">${low}<span> / 90 below reserve</span></div>
    <div class="matrix" aria-hidden="true">${tiles}</div>
    <dl><div><dt>Any reserve breach¹</dt><dd>${abort} / 90</dd></div>
    <div><dt>Mean observations</dt><dd>${avg(2).toFixed(2)}</dd></div>
    <div><dt>Mean recall</dt><dd>${(100*avg(3)).toFixed(2)}%</dd></div></dl></section>`;
  }).join('');
  el('note').textContent='¹ Routes with at least one observation point from which returning immediately would breach the reserve. '+
    (v<1.5?'The return is slower than both allowances anticipate. Compare the fixed and distance rules.':
    'The two extra allowances cover this speed in the model. Try 1.25 m/s to test their limits.');
}
document.querySelector('form').addEventListener('input',render);
el('reset').onclick=()=>{document.querySelector('form').reset();render()};
render();
</script>
</html>
"""


if __name__ == '__main__':
    data = json.dumps(dataset(), separators=(',', ':'))
    (ROOT/'return_viewer.html').write_text(PAGE.replace('__DATA__', data), encoding='utf-8')
