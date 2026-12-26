"""Export a standalone, offline 3D-coordinate skeleton preview (no packages)."""
import argparse
import json
from pathlib import Path

from composition import METHODS
from motion import read
from preview import ACTIVE_HALF_FRAMES, load_clips, make

HTML = """<!doctype html>
<html lang="tr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Koreografi önizleme</title>
<style>
*{box-sizing:border-box} body{font:15px system-ui;margin:0;background:#eef1f3;color:#172332}
main{max-width:980px;margin:28px auto;padding:0 18px} h1{font-size:25px;margin:0 0 8px}
p{color:#535f6c;margin:0 0 18px} .panel{background:white;padding:15px;border:1px solid #dbe1e8;border-radius:12px}
.controls{display:flex;flex-wrap:wrap;align-items:end;gap:12px;margin-bottom:12px} label{display:grid;gap:5px;font-size:12px;color:#526171}
select,button{font:inherit;padding:9px 12px;border:1px solid #bcc8d1;border-radius:7px;background:#fff;color:#172332}
button{background:#22645c;color:white;min-width:88px;border:0;cursor:pointer} canvas{display:block;width:100%;height:min(54vh,440px);background:#14222c;border-radius:8px}
.timeline{display:flex;gap:12px;align-items:center;margin:13px 0} .timeline input{flex:1}
.structure{display:flex;flex-wrap:wrap;gap:5px;margin:10px 0 12px}.segment{background:#e8eeef;color:#344852;border:1px solid #d6dfe2;min-width:0;font-size:11px;padding:6px 7px;border-radius:5px;cursor:pointer;line-height:1.25}.segment.active{background:#22645c;color:#fff;border-color:#22645c}.segment.chorus{border-bottom:3px solid #c28b35}.segment.break{border-bottom:3px solid #b46784} .info{display:flex;gap:14px;flex-wrap:wrap;font-size:13px;color:#526171}
</style>
<main><h1>Koreografi önizleme</h1><p>Pelvise göre normalize edilmiş AIST++ 3B iskelet verisi. Yumuşatma yalnızca görsel önizlemedir. Kaynak: Google LLC, AIST++ (CC BY 4.0).</p>
<div class="panel">
<div class="controls"><label>Tur<select id="round"><option value="1">1 · 90 sn</option><option value="2">2 · 120 sn</option><option value="3">3 · 150 sn</option><option value="4">4 · 180 sn</option></select></label>
<label>Yöntem<select id="method"><option value="composed">Geliştirilmiş</option><option value="reference">Mevcut referans</option><option value="random">Rastgele</option></select></label>
<label>Geçiş<select id="mode"><option value="raw">Ham</option><option value="smooth">Yumuşatılmış · 0,5 sn</option><option value="smooth_long">Yumuşatılmış · 0,7 sn</option><option value="active" selected>Hareketli geçiş · 0,6 sn</option></select></label>
<label>Kamera yönü<input id="angle" type="range" min="-180" max="180" value="0"></label>
<button id="play">Oynat</button></div>
<canvas id="canvas" aria-label="3B iskeletin kamera düzlemine izdüşümü"></canvas>
<div class="timeline"><span id="clock">0.0 / 90.0 sn</span><input id="seek" type="range" min="0" value="0"></div>
<div id="structure" class="structure" aria-label="Bölüm zaman çizelgesi"></div>
<div class="info"><span id="section"></span><span id="motion"></span><span id="energy"></span></div>
</div></main>
<script>
const data = __DATA__;
const $=id=>document.getElementById(id), canvas=$('canvas'), ctx=canvas.getContext('2d');
const bones=[[0,1],[0,2],[1,3],[2,4],[5,6],[5,7],[7,9],[6,8],[8,10],[5,11],[6,12],[11,12],[11,13],[13,15],[12,14],[14,16]];
const sections={intro:'Giriş',development:'Gelişme',climax:'Zirve',closing:'Kapanış',prechorus_1:'Nakarata hazırlık 1',chorus_1:'Nakarat 1',reset:'Tempo düşüşü',prechorus_2:'Nakarata hazırlık 2',chorus_2:'Nakarat 2',dance_break:'Dance break'};
let frame=0, running=false, start=0, variant, last=-1, sectionButtons=[];
function renderStructure(){
 const host=$('structure');host.replaceChildren();sectionButtons=[];
 for(let i=0;i<variant.plan.length;){
  const key=variant.plan[i].section;let j=i+1;while(j<variant.plan.length&&variant.plan[j].section===key)j++;
  const button=document.createElement('button');button.className='segment'+(key.startsWith('chorus')?' chorus':key==='dance_break'?' break':'');
  button.style.flex='1 1 '+Math.max(68,(j-i)*19)+'px';button.textContent=sections[key]+' · '+((j-i)*6)+' sn';
  const begin=i;button.onclick=()=>{frame=begin*360;start=0;draw();};
  button.title='Başlangıç: '+(i*6)+' sn';host.appendChild(button);sectionButtons.push({key,button});i=j;
 }
}

function reset(){
 running=false; $('play').textContent='Oynat'; frame=0;
 variant=data.variants[$('method').value][$('round').value];
 $('seek').max=variant.seq.length*180-1; renderStructure(); draw();
}
function draw(){
 const count=variant.seq.length*180; frame=Math.min(count-1,Math.max(0,frame));
 const step=Math.floor(frame/180), group=Math.floor(step/2), m=variant.seq[step];
 const patch=$('mode').value==='active'?variant.patch_active:$('mode').value==='smooth_long'?variant.patch_long:variant.patch;
 const p=$('mode').value!=='raw'&&patch[frame] ? patch[frame] : data.clips[m][frame%180];
 const dpr=window.devicePixelRatio||1, w=canvas.clientWidth, h=canvas.clientHeight;
 if(canvas.width!==Math.round(w*dpr)||canvas.height!==Math.round(h*dpr)){canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr);}
 ctx.setTransform(dpr,0,0,dpr,0,0); ctx.clearRect(0,0,w,h);
 const yaw=Number($('angle').value)*Math.PI/180, scale=Math.min(w,h)*0.24;
 const project=([x,y,z])=>[w/2+scale*(x*Math.cos(yaw)+z*Math.sin(yaw)),h*0.48-scale*y];
 const points=p.map(project);
 ctx.strokeStyle='#2e4453';ctx.lineWidth=1;ctx.beginPath();ctx.moveTo(w/2,0);ctx.lineTo(w/2,h);ctx.stroke();
 ctx.lineCap='round'; ctx.lineWidth=3; ctx.strokeStyle='#70d9c5';
 for(const [i,j] of bones){ctx.beginPath();ctx.moveTo(...points[i]);ctx.lineTo(...points[j]);ctx.stroke();}
 ctx.fillStyle='#e9ffff';for(const [x,y] of points){ctx.beginPath();ctx.arc(x,y,3.5,0,2*Math.PI);ctx.fill();}
 $('seek').value=frame; $('clock').textContent=(frame/60).toFixed(1)+' / '+(count/60).toFixed(1)+' sn';
 const info=variant.plan[group]; for(const item of sectionButtons)item.button.classList.toggle('active',item.key===info.section); $('section').textContent=sections[info.section]+' · grup '+(group+1)+' / '+variant.plan.length;
 $('motion').textContent='Hareket '+m+($('mode').value!=='raw'&&patch[frame]?' · geçiş payı':''); $('energy').textContent='Yoğunluk '+Number(info.normalized_energy).toFixed(2)+' / hedef '+Number(info.target_energy).toFixed(2);
}
function tick(t){
 if(running){ if(start===0) start=t-frame*1000/60; frame=Math.floor((t-start)*60/1000);
 if(frame>=variant.seq.length*180){frame=variant.seq.length*180-1;running=false;$('play').textContent='Oynat';}
 if(frame!==last){draw();last=frame;} }
 requestAnimationFrame(tick);
}
$('play').onclick=()=>{if(running){running=false;$('play').textContent='Oynat';}else{if(frame===Number($('seek').max))frame=0;start=0;running=true;$('play').textContent='Duraklat';}};
$('seek').oninput=()=>{frame=Number($('seek').value);start=0;draw();};
$('round').onchange=reset;$('method').onchange=reset;$('mode').onchange=draw;$('angle').oninput=draw;
window.addEventListener('resize',draw);reset();requestAnimationFrame(tick);
</script></html>"""


def export(path):
    clips = load_clips()
    plans = read("composition_plan")
    aliases = {"composed": "", "random": "_random", "reference": "_reference"}
    variants = {}
    for method in METHODS:
        suffix = aliases[method]
        rows = read("choreography" + suffix)
        edges = read("transitions" + suffix)
        variants[method] = {}
        long_frames = dict(make(variant=method, clips=clips, blend_frames=21))
        active_frames = dict(make(variant=method, clips=clips, active=True))
        for r, frames in make(variant=method, clips=clips):
            changes, long_changes, active_changes = {}, {}, {}
            for edge in edges:
                if int(edge["round"]) == r and not int(edge["native"]):
                    boundary = int(edge["from_step"]) * 180
                    for i in range(boundary - 15, boundary + 15):
                        changes[i] = rounded_pose(frames[i])
                    for i in range(boundary - 21, boundary + 21):
                        long_changes[i] = rounded_pose(long_frames[r][i])
                    for i in range(boundary-ACTIVE_HALF_FRAMES, boundary+ACTIVE_HALF_FRAMES):
                        active_changes[i] = rounded_pose(active_frames[r][i])
            variants[method][r] = {
                "seq": [row["motion"] for row in rows if int(row["round"]) == r],
                "plan": [row for row in plans if row["method"] == method and int(row["round"]) == r],
                "patch": changes,
                "patch_long": long_changes,
                "patch_active": active_changes,
            }
    payload = {"clips": {m: [rounded_pose(p) for p in frames] for m, frames in clips.items()},
               "variants": variants}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(HTML.replace("__DATA__", json.dumps(payload, separators=(",", ":"))),
                    encoding="utf8")
    return path


def rounded_pose(pose):
    return [[round(value, 5) for value in joint] for joint in pose]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("results/choreography_viewer.html"))
    print(export(parser.parse_args().output))
