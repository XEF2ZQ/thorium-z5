"""Local pages served by the training HTTP server (all content is generated or from the checkout)."""
from __future__ import annotations

import json
from pathlib import Path
import re

SKIP_IMG = re.compile(r"invalid|truncat|corrupt|missing|bad|wrong|broken|crbug|fuzz|zero|empty|"
                      r"malformed|overflow|huge|5000x5000|nonexistent", re.I)
IMG_EXT = (".jpg", ".jpeg", ".png", ".webp", ".avif", ".gif", ".bmp", ".ico", ".svg")


def image_urls(src_root: Path):
    base = src_root / "third_party" / "blink" / "web_tests" / "images" / "resources"
    urls = []
    for sub in (base, base / "avif"):
        if not sub.is_dir():
            continue
        for p in sorted(sub.iterdir()):
            if p.suffix.lower() in IMG_EXT and not SKIP_IMG.search(p.name) and p.stat().st_size > 2000:
                urls.append("/" + p.relative_to(src_root).as_posix())
    return urls


def gallery_page(urls, variant=0):
    """Long article-like page: text blocks, lazy images in several sizes, CSS backgrounds."""
    lorem = ("Zen 5 front-end efficiency depends on hot code density. " * 6).strip()
    parts = ["<!doctype html><meta charset=utf-8><title>z5 gallery</title>",
             "<style>body{font:16px/1.5 Georgia,serif;max-width:1200px;margin:auto;padding:0 16px;background:#fafafa}"
             ".g{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:10px}"
             ".g img{width:100%;height:220px;object-fit:cover;border-radius:6px;background:#ddd}"
             ".hero{width:100%;height:auto;max-height:640px;object-fit:contain}"
             ".bg{height:180px;background-size:cover;border-radius:8px;margin:8px 0}"
             "figure{margin:12px 0}figcaption{color:#555;font-size:13px}</style>"]
    for i in range(0, len(urls), 12):
        chunk = urls[i:i + 12]
        parts.append(f"<h2>Section {i // 12 + 1}</h2><p>{lorem}</p>")
        hero = chunk[0]
        parts.append(f"<figure><img class=hero loading=lazy decoding=async src='{hero}?v={variant}'>"
                     f"<figcaption>{hero.rsplit('/', 1)[-1]}</figcaption></figure>")
        parts.append("<div class=g>" + "".join(
            f"<img loading=lazy decoding=async alt='' src='{u}?v={variant}&i={i + j}'>" for j, u in enumerate(chunk))
                     + "</div>")
        parts.append(f"<div class=bg style=\"background-image:url('{chunk[-1]}?v={variant}&bg=1')\"></div>")
        parts.append(f"<p>{lorem}</p>")
    return "\n".join(parts)


TABLE_PAGE = r"""<!doctype html><meta charset=utf-8><title>z5 table app</title>
<style>body{font:14px system-ui;margin:0}header{display:flex;gap:8px;padding:8px;background:#234;color:#fff;align-items:center}
#vp{height:calc(100vh - 230px);overflow:auto;position:relative;border-top:1px solid #ccc}
#sp{position:relative}.row{position:absolute;left:0;right:0;height:28px;display:grid;grid-template-columns:80px 1fr 120px 120px 160px;
align-items:center;border-bottom:1px solid #eee;padding:0 6px}.row:nth-child(odd){background:#f6f8fa}
th,button{cursor:pointer}canvas{display:block;margin:6px}#cols span{display:inline-block;width:120px;font-weight:bold;cursor:pointer}</style>
<header><b>Inventory</b><input id=q placeholder="filter" style="width:260px"><span id=n></span>
<button id=add>add 500</button></header>
<div id=cols style="padding:4px 6px"><span data-k=id>id</span><span data-k=name>name</span><span data-k=price>price</span><span data-k=qty>qty</span><span data-k=trend>trend</span></div>
<div id=vp><div id=sp></div></div><canvas id=c width=1200 height=150></canvas>
<script>
const words="alpha beta gamma delta zen cache branch fetch decode rename retire vector scalar uop fusion prefetch".split(" ");
let rows=[];function mk(i){return {id:i,name:words[i%words.length]+" "+words[(i*7)%words.length]+" "+(i*2654435761%100000),
price:+(Math.abs(Math.sin(i))*999).toFixed(2),qty:(i*37)%1000,trend:Array.from({length:12},(_, k)=>Math.sin(i+k)*50+50)};}
for(let i=0;i<50000;i++)rows.push(mk(i));let view=rows,key="id",asc=true;const vp=document.getElementById("vp"),sp=document.getElementById("sp");
function apply(){const q=document.getElementById("q").value.toLowerCase();view=q?rows.filter(r=>r.name.includes(q)):rows.slice();
view.sort((a,b)=>{const x=a[key],y=b[key];const c=typeof x==="number"?x-y:String(x).localeCompare(String(y));return asc?c:-c;});
document.getElementById("n").textContent=view.length+" rows";sp.style.height=(view.length*28)+"px";render();chart();}
const pool=[];function render(){const top=vp.scrollTop,h=vp.clientHeight,first=Math.max(0,Math.floor(top/28)-10),last=Math.min(view.length,first+Math.ceil(h/28)+20);
let k=0;for(let i=first;i<last;i++,k++){let el=pool[k];if(!el){el=document.createElement("div");el.className="row";sp.appendChild(el);pool[k]=el;}
const r=view[i];el.style.top=(i*28)+"px";el.style.display="";el.innerHTML="<span>"+r.id+"</span><span>"+r.name+"</span><span>"+r.price+"</span><span>"+r.qty+"</span><span>"+
r.trend.map(v=>v>50?"▂":"▆").join("")+"</span>";}for(;k<pool.length;k++)pool[k].style.display="none";}
function chart(){const c=document.getElementById("c").getContext("2d");c.clearRect(0,0,1200,150);c.beginPath();
const n=Math.min(view.length,1200);for(let i=0;i<n;i++){const y=150-view[i].price/999*140;i?c.lineTo(i,y):c.moveTo(i,y);}c.strokeStyle="#c33";c.stroke();}
vp.addEventListener("scroll",()=>requestAnimationFrame(render));document.getElementById("q").addEventListener("input",apply);
document.querySelectorAll("#cols span").forEach(s=>s.onclick=()=>{asc=key===s.dataset.k?!asc:true;key=s.dataset.k;apply();});
document.getElementById("add").onclick=()=>{const b=rows.length;for(let i=0;i<500;i++)rows.push(mk(b+i));apply();};apply();
</script>"""


MEDIA_PAGE = r"""<!doctype html><meta charset=utf-8><title>z5 media</title>
<style>body{margin:0;background:#111;color:#eee;font:14px sans-serif}video{width:1280px;height:720px;display:block;background:#000}
#fs{position:fixed;right:10px;top:10px;padding:10px}</style>
<p id=s>media</p><button id=fs>fullscreen</button><video id=v muted playsinline controls></video><audio id=a></audio>
<div style="height:1600px"></div>
<script>
const clips=__CLIPS__;const audios=__AUDIOS__;const v=document.getElementById('v'),a=document.getElementById('a');
window.z5={clip:null,played:{},errors:[]};
function play(name){window.z5.clip=name;document.getElementById('s').textContent=name;v.loop=true;v.src='/media/test/data/'+name;
v.play().catch(e=>window.z5.errors.push(name+': '+e));}
function playAudio(name){a.loop=true;a.volume=0;a.src='/media/test/data/'+name;a.play().catch(e=>window.z5.errors.push(name+': '+e));}
v.addEventListener('error',()=>window.z5.errors.push((window.z5.clip||'')+': error '+(v.error&&v.error.code)));
document.getElementById('fs').onclick=()=>{document.fullscreenElement?document.exitFullscreen():v.requestFullscreen();};
window.z5.play=play;window.z5.playAudio=playAudio;
</script>"""


IDLE_PAGE = r"""<!doctype html><meta charset=utf-8><title>z5 idle</title>
<style>body{font:18px system-ui;margin:40px}</style><h1>Idle page</h1><p id=t></p><p><a href="#x" id=x>link</a></p>
<div style="height:3000px;background:linear-gradient(#fff,#ccd)"></div>
<script>setInterval(()=>{document.getElementById('t').textContent=new Date().toLocaleTimeString()},1000)</script>"""


def render(path, src_root: Path, clips, audios):
    if path.startswith("/z5/gallery"):
        variant = 0
        m = re.search(r"[?&]v=(\d+)", path)
        if m:
            variant = int(m[1])
        return gallery_page(image_urls(src_root), variant)
    if path.startswith("/z5/table"):
        return TABLE_PAGE
    if path.startswith("/z5/media"):
        return MEDIA_PAGE.replace("__CLIPS__", json.dumps(clips)).replace("__AUDIOS__", json.dumps(audios))
    if path.startswith("/z5/idle"):
        return IDLE_PAGE
    return None
