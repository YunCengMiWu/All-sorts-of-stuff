"""Make the standalone, local HTML player, contact sheet and lyric navigation from the encoded film."""
from cut import *
from html import escape
import json,base64,urllib.parse
from pathlib import Path
project=Path(__file__).resolve().parent
meta=json.loads(Path('验片记录.json').read_text('utf8'))
target=project if (project/meta['file']).is_file() else project.parent
gallery=json.loads(Path('gallery/index.json').read_text('utf8'))
def base64jpg(path):return 'data:image/jpeg;base64,'+base64.b64encode(Path(path).read_bytes()).decode()
def clock(t):
    return f'{int(t)//60:02d}:{int(t)%60:02d}'
def tc(t):
    k=round(t*30)
    return f'{k//1800:02d}:{k//30%60:02d}:{k%30:02d}'
def lyric0(t):
    for j,(a,text) in enumerate(lines):
        if a-.13<=t<=ends[j]+.08:return text
    return ''
sections=[(0,'序 · 月上'),(30,'初遇'),(46,'风起'),(78,'长夜'),(94,'离散'),(160,'灯会'),(190,'追寻'),(238,'重逢'),(256,'尾声')]
chapters=''.join(f'<button class="chapter" data-t="{snap(n):.3f}">{s}</button>' for n,s in sections)
cards=[]
listing=[]
for j,s in enumerate(shots):
    end=shots[j+1].time if j+1<len(shots) else duration
    text=lyric0((s.time+end)/2) or s.note or [q for n,q in sections if s.number>=n][-1]
    ids=[l.image for l in s.layers]
    links=[]
    for i in ids:
        p=gallery[str(i)]
        link=escape(p['page'],quote=True)
        if not link.startswith('https://'):continue
        links.append(f'<a href="{link}" title="{escape(p["label"],quote=True)}" target="_blank" rel="noopener noreferrer">图 {i:02} ↗</a>')
    listing.append(dict(number=j+1,start=tc(s.time),start_seconds=round(s.time,4),end=tc(end),caption=text,images=ids,transition=s.enter))
    pic=base64jpg(f'frames/{j:02}.jpg')
    cards.append(f'<article id="s{j}"><button class="shot" data-t="{s.time:.4f}"><img alt="{escape(text)}" loading="lazy" src="{pic}"><span><i>{j+1:02d}</i>{escape(text)}<time>{clock(s.time)}</time></span></button><footer>{"".join(links)}</footer></article>')
lyriclist=''.join(f'<button data-t="{t:.2f}" class="line" data-end="{ends[i]}"><time>{clock(t)}</time>{escape(txt)}</button>' for i,(t,txt) in enumerate(lines))
file=urllib.parse.quote(meta['file'])
html="""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>情动 · 天明与月儿 | 水晶蝶</title>
<style>
*{box-sizing:border-box}body{background:#091220;color:#f9edd4;margin:0 auto;max-width:1576px;padding:0 4vw 6rem;font:16px/1.6 "Noto Serif SC","STZhongsong","SimSun",serif}
header,.head,nav,.shot span,footer,.tools{display:flex;align-items:center}header{justify-content:space-between;padding:2.7rem 0 1.7rem;border-bottom:1px solid #374252}
h1,h2{margin:0;font-weight:500;letter-spacing:.13em}h1{font-size:clamp(28px,4vw,54px);line-height:1.4}h2{font-size:25px}
small,time,i,footer,header a,.tools{font:13px/1.55 "Microsoft YaHei",sans-serif;color:#91a8b9;letter-spacing:.06em}small{display:block}
button,a{cursor:pointer;color:inherit;text-decoration:none;background:none;border:0;font:inherit;padding:0}button:hover,a:hover,.active,button:focus-visible{color:#ffd896}
.tools{gap:1.6em}nav{gap:1.65em;white-space:nowrap;overflow:auto;padding:1.35em 0;color:#cfdddf}
main{display:grid;grid-template-columns:1fr 26%;gap:2em;margin:0 0 3em}video{display:block;width:100%;aspect-ratio:16/9;background:#030810}
aside{position:relative}aside div{position:absolute;inset:0;overflow:auto;scrollbar-width:thin;scrollbar-color:#4e5c66 transparent}
.line{display:block;text-align:left;letter-spacing:.14em;width:100%;padding:12px 0;color:#beced4;border-bottom:1px solid #253448;font-size:17px}
.line time{padding-right:1.5em}.line.active{color:#ffda96}.line.active time,.chapter.active{color:#ebbc7e}
.grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:1.75em 1.3em}article{border-bottom:1px solid #263646;padding-bottom:.87em}
.head{gap:1.75em;margin-bottom:1.4em}.shot{display:block;width:100%}.shot img{display:block;width:100%;aspect-ratio:16/9;outline:1px solid #243041}
.shot.active img{outline:2px solid #d5b473}.shot span{padding:13px 0 6px;letter-spacing:.05em}.shot time{margin-left:auto}
i{margin-right:1em;color:#d5b473}footer{gap:.9em;font-size:12px;color:#8dabc0}p{margin-top:2.5em;color:#9aafbc}
@media(max-width:1060px){.grid{grid-template-columns:repeat(3,1fr)}main{grid-template-columns:1fr 30%;gap:1em}.line{font-size:15px}}
@media(max-width:760px){main{display:block}aside{height:180px;margin-top:15px}.grid{grid-template-columns:repeat(2,1fr);gap:1em .68em}.tools small,.shot time,.head small{display:none}body{font-size:14px}header{padding-top:1.5rem}.shot span{font-size:14px}footer{gap:.4em;font-size:10px}i{margin-right:.5em}}
</style></head><body>
<header><div><h1>情动</h1><small>水 晶 蝶　 /　 秦时明月 · 天明与月儿</small></div><div class="tools"><small>03:31　 1080p　 30 FPS</small><a href="@file">打开成片 ↗</a></div></header>
<nav>@chapters</nav><main id="mv"><video controls playsinline preload="metadata" poster="@poster" src="@file"></video><aside><div>@lyrics</div></aside></main>
<div class="head"><h2>分镜手记</h2><small>83 个镜头　/　72 份素材　 ·　 点击画面跳转，点击图号查看收录页</small></div>
<section class="grid">@cards</section>
<p><small>音乐取自所提供的水晶蝶《情动》录音，歌词沿用随附的 LRC。图号按原始 HTML 的收录顺序排列，链接指向收录页，部分为转载。画作、动画与音乐归各自权利人所有。</small></p>
<script>
const v=document.querySelector('video'), box=document.querySelector('aside div');
document.querySelectorAll('[data-t]').forEach(b=>b.addEventListener('click',()=>{v.currentTime=Number(b.dataset.t);v.play().catch(()=>{});if(b.classList.contains('shot'))document.querySelector('main').scrollIntoView({behavior:'smooth',block:'center'})}));
const groups=['chapter','line','shot'].map(tag=>Array.from(document.querySelectorAll('.'+tag)));
v.ontimeupdate=()=>{for(let items of groups){let sel=items.filter(el=>+el.dataset.t<=v.currentTime+.02).pop();if(sel && +sel.dataset.end<v.currentTime)sel=null;
for(let el of items){if(sel===el && el.classList.contains('line') && !el.classList.contains('active'))box.scrollTo({top:el.offsetTop-box.clientHeight*.37,behavior:'smooth'});el.classList.toggle('active',el===sel);}}}
</script></body></html>"""
for a,b in [('@file',file),('@poster',base64jpg('frames/01.jpg')),('@chapters',chapters),('@lyrics',lyriclist),('@cards',''.join(cards))]:html=html.replace(a,b)
(target/'情动 · 分镜与歌词.html').write_text(html,'utf8')
Path('分镜时间表.json').write_text(json.dumps(listing,indent=2,ensure_ascii=False),'utf8')
print(len(cards),len(lines),len({c.image for s in shots for c in s.layers}))

