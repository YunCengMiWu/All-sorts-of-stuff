from pathlib import Path
import re,html,base64,requests,io,json,concurrent.futures
from PIL import Image,ImageDraw,ImageFont
from urllib.parse import urlsplit

out=Path('gallery')
out.mkdir(exist_ok=True)
raw=Path('C:/Users/my/Downloads/MingYue_106.html').read_text(encoding='utf8')
manifest={}
for n,c in enumerate(re.findall('<article.*?</article>',raw,re.S),1):
    if re.search(r'id="dt(1|15|21|22|32)"',c): continue
    src=html.unescape(re.search(r'<img[^>]*?src="([^"]+)"',c)[1])
    link=html.unescape(re.search('class="source" href="([^"]+)"',c)[1])
    label=re.search('<b>(.*?)</b>',c)[1]
    if src.startswith('data:image/'):
        (out/f'{n}.img').write_bytes(base64.b64decode(src.split(',')[1]))
        src='embedded'
    manifest[n]=dict(label=label,page=link,src=src)

def retrieve(n):
    dest=out/f'{n}.img'
    url=manifest[n]['src']
    if url=='embedded' or dest.exists():return
    assert urlsplit(url).hostname in ['k.sinaimg.cn','pic.baike.soso.com','a-ho-img.dtstatic.com','wx2.sinaimg.cn','haowallpaper.com','inews.gtimg.com','gss0.baidu.com','i2.hdslb.com']
    urls=[url]
    if 'dtstatic.com/' in url:urls.insert(0,url.split('?')[0])
    if 'k.sinaimg.cn/' in url and '.jpg/' in url:urls.insert(0,url.split('.jpg/')[0]+'.jpg')
    if '/thumb180/' in url:urls.insert(0,url.replace('/thumb180/','/large/'))
    for u in dict.fromkeys(urls):
        try:
            res=requests.get(u,timeout=(6,15),headers={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/140.0.0.0 Safari/537.36'})
            res.raise_for_status()
            im=Image.open(io.BytesIO(res.content))
            im.load()
            if min(im.size)<110:raise ValueError('small')
            dest.write_bytes(res.content)
            manifest[n]['fetched']=u
            print(n,im.size,flush=True)
            return
        except Exception as e:reason=str(e)
    print('failed',n,reason[:110],flush=True)

if __name__=='__main__':
    with concurrent.futures.ThreadPoolExecutor(8) as pool:list(pool.map(retrieve,manifest))
    (out/'index.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
    for k in range(3):
        board=Image.new('RGB',(1320,6*185),(27,29,33))
        draw=ImageDraw.Draw(board)
        for i in range(36):
            n=1+i+k*36
            path=out/f'{n}.img'
            if not path.exists():continue
            im=Image.open(path).convert('RGB')
            w,h=im.size
            im.thumbnail((215,158))
            x=i%6*220;y=i//6*185
            board.paste(im,(x+(220-im.width)//2,y))
            draw.text((x+4,y+158),f'{n}    {w} x {h}',font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',17))
        board.save(f'index{k}.jpg',quality=92)
