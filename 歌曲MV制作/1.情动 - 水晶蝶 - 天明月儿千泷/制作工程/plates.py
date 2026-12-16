"""Foreground mattes, interleaved motion frames and type artwork for the compositing pass."""
from pathlib import Path
import numpy as np
from functools import lru_cache
import cv2,math
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from gpu import Buffer
cv2.setNumThreads(6)
# The paths follow the silhouettes in the source artwork. Separate camera tracks are used for the back plates.
paths={
36:(1555,972,[(0,838),(580,836),(589,813),(620,812),(715,764),(712,712),(917,618),(1009,619),(1026,600),(1006,593),(1007,543),(1023,512),(1057,487),(1082,483),(1080,444),(1093,421),(1114,415),(1126,422),(1146,409),(1201,418),(1245,408),(1228,437),(1275,466),(1237,478),(1273,546),(1238,532),(1263,584),(1313,623),(1295,706),(1335,700),(1383,738),(1380,800),(1410,835),(1555,811),(1555,972),(0,972)]),
35:(730,442,[(316,329),(323,291),(357,269),(379,218),(354,224),(356,206),(376,192),(387,145),(361,178),(393,107),(387,83),(399,77),(409,79),(423,72),(437,77),(443,88),(451,92),(447,114),(464,112),(476,129),(491,129),(507,164),(495,174),(512,182),(521,203),(470,216),(455,208),(463,240),(515,283),(598,333),(602,365),(347,398)]),
39:(730,510,[(113,510),(197,440),(314,358),(376,273),(385,220),(400,174),(423,135),(470,134),(499,162),(508,210),(491,255),(483,321),(503,375),(512,390),(689,510)]),
40:(730,409,[(0,409),(0,265),(62,228),(95,157),(130,112),(123,75),(135,45),(175,39),(214,51),(220,110),(236,142),(300,190),(277,237),(306,260),(407,239),(473,292),(556,283),(671,409)]),
77:(730,410,[(0,166),(103,194),(180,209),(290,244),(348,173),(298,158),(412,118),(504,103),(513,45),(520,24),(542,31),(581,25),(611,44),(616,83),(601,125),(627,180),(626,216),(688,209),(697,232),(660,255),(622,306),(587,316),(564,299),(529,357),(551,410),(0,410)]),
27:(640,360,[(243,360),(261,300),(297,278),(349,220),(369,197),(341,151),(333,111),(364,61),(352,22),(390,40),(451,10),(421,44),(470,48),(432,65),(484,108),(443,119),(455,155),(464,202),(531,171),(572,184),(563,229),(640,224),(640,360)]),
25:(640,292,[(43,123),(339,127),(349,107),(342,80),(350,0),(487,0),(470,78),(502,89),(503,114),(536,133),(581,130),(632,154),(598,185),(536,183),(640,292),(314,292),(347,232),(350,166),(44,145)]),
3:(405,304,[(37,304),(66,219),(133,163),(146,149),(128,139),(140,52),(165,23),(157,10),(209,5),(246,22),(278,110),(249,96),(246,161),(322,180),(334,211),(380,281),(372,304)]),
4:(405,304,[(22,304),(60,243),(106,157),(129,116),(123,45),(102,0),(286,0),(281,148),(334,156),(370,164),(393,209),(392,252),(346,304)]),
6:(405,304,[(118,125),(128,97),(155,116),(168,103),(159,77),(172,54),(204,55),(220,51),(226,72),(211,95),(217,126),(211,172),(281,220),(254,250),(198,277),(226,304),(195,304),(188,272),(159,252),(153,209),(154,165),(143,143)]),
14:(299,510,[(0,219),(19,175),(48,168),(31,114),(49,89),(96,89),(120,97),(136,137),(105,185),(134,215),(114,258),(162,250),(175,223),(216,194),(270,196),(299,175),(299,510),(0,510)]),
18:(405,200,[(106,200),(125,71),(116,0),(285,0),(288,49),(267,108),(252,135),(283,185),(275,200)]),
95:(405,228,[(212,228),(223,189),(246,149),(245,106),(254,87),(268,78),(301,108),(313,174),(343,228)]),
68:(405,228,[(206,228),(214,177),(239,118),(257,85),(234,62),(252,23),(314,0),(365,6),(376,45),(405,82),(405,228)]),
99:(405,228,[(0,228),(23,185),(74,167),(119,111),(125,62),(130,39),(147,33),(159,53),(159,100),(187,136),(175,166),(226,228)]),
}
def gpu(a):return Buffer(a.nbytes).put(a)
def alpha(a):
    return cv2.cvtColor(a,cv2.COLOR_BGR2RGBA)
def matte(a,n):
    w,h,p=paths[n]
    H,W=a.shape[:2]
    sW=min(1250,W)
    sH=round(sW*H/W)
    mask=np.zeros((sH,sW),np.uint8)
    pp=np.int32(np.array(p)*[sW/w,sH/h])
    cv2.fillPoly(mask,[pp],255,lineType=cv2.LINE_AA)
    fall=3.7 if n in [36,25,27,3,4,6] else 7.0
    lo=cv2.resize(a[:,:,:3],(sW,sH),interpolation=cv2.INTER_AREA)
    soft=cv2.GaussianBlur(mask,(0,0),fall)
    # Extrapolate just the narrow background margin hidden by the foreground.
    matte=cv2.dilate(mask,np.ones((9,9),np.uint8))
    weights=(1-matte/255.).astype('f')
    small=cv2.resize(lo,(sW//4,sH//4),interpolation=cv2.INTER_AREA)
    mw=cv2.resize(weights,(sW//4,sH//4),interpolation=cv2.INTER_AREA)
    col=cv2.GaussianBlur(small*mw[:,:,None],(0,0),6.)
    den=cv2.GaussianBlur(mw,(0,0),6.)
    far=np.clip(col/np.maximum(.0001,den[:,:,None]),0,255).astype('uint8')
    far=cv2.resize(far,(sW,sH),interpolation=cv2.INTER_CUBIC)
    k=(cv2.GaussianBlur(matte,(0,0),2.7)/255.).astype('f')[:,:,None]
    back=(k*far+(1-k)*lo).astype(np.uint8)
    a[:,:,3]=cv2.resize(soft,(W,H),interpolation=cv2.INTER_LINEAR)
    return a,cv2.cvtColor(cv2.resize(back,(W,H),interpolation=cv2.INTER_LINEAR),cv2.COLOR_RGB2RGBA)
@lru_cache(10)
def plate(n):
    a=alpha(cv2.imread(f'master/{n}.png'))
    if n in paths:a,b=matte(a,n)
    else:b=None
    h,w=a.shape[:2]
    return gpu(a),gpu(b) if b is not None else None,w,h
@lru_cache(5)
def still(n,j):
    a=cv2.imread(f'master/{n}_{j}.png')
    if a is None:raise ValueError((n,j))
    return a
@lru_cache(3)
def flow(n,k):
    imgs=[cv2.resize(cv2.cvtColor(still(n,j),cv2.COLOR_BGR2GRAY),(640,360),interpolation=cv2.INTER_AREA) for j in (k,k+1)]
    dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST)
    return [cv2.resize(dis.calc(a,b,None),(1600,900))*2.5 for a,b in [imgs,imgs[::-1]]]
grid=np.stack(np.meshgrid(np.arange(1600,dtype='f'),np.arange(900,dtype='f')),axis=-1)
def movie(n,p):
    j=math.floor(p);f=p-j
    if f<.005:a=still(n,j)
    elif f>.995:a=still(n,j+1)
    else:
        X,Y=flow(n,j)
        left=cv2.remap(still(n,j),grid-f*X,None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        right=cv2.remap(still(n,j+1),grid-(1-f)*Y,None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        a=cv2.addWeighted(left,1-f,right,f,0)
    return gpu(alpha(a)),None,1600,900
pen='ZhiMangXing-Regular.ttf'
serif='C:/Windows/Fonts/NotoSerifSC-VF.ttf'
def font(path,size,w=500):
    f=ImageFont.truetype(path,size)
    if path==serif:f.set_variation_by_axes([w])
    return f
def glyph(txt,f):
    box=f.getbbox(txt)
    tile=Image.new('L',(box[2]-box[0]+8,box[3]-box[1]+8))
    ImageDraw.Draw(tile).text((4-box[0],4-box[1]),txt,font=f,fill=255)
    return tile.crop(tile.getbbox())
def stamp(im,p,t,ft,color):
    g=glyph(t,ft)
    im.paste(color,(round(p[0]-g.width/2),round(p[1]-g.height/2),round(p[0]-g.width/2)+g.width,round(p[1]-g.height/2)+g.height),g)
def seal(im,x,y,s):
    red=(168,41,25,248)
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((x-s//2,y-s,x+s//2,y+s),radius=s//9,fill=red)
    d.rounded_rectangle((x-s//2+3,y-s+3,x+s//2-3,y+s-3),radius=s//11,width=1,outline=(255,217,167,255))
    for j,c in enumerate('明月'):
        stamp(im,(x,y+s*(j-.51)*.86),c,font('C:/Windows/Fonts/STLITI.TTF',round(s*.81)),(255,238,205,255))
def title():
    a=Image.new('RGBA',(820,546))
    dark=(12,26,48,255)
    stamp(a,(249,230),'情',font(pen,392),dark)
    stamp(a,(540,234),'动',font(pen,373),dark)
    seal(a,711,314,49)
    for j,ch in enumerate('水晶蝶'):
        stamp(a,(337+j*74,467),ch,font(serif,45,640),dark)
    d=ImageDraw.Draw(a)
    for g in [-1,1]:
        d.line((412+g*124,467,412+g*193,467),fill=(34,45,61,210),width=2)
        xx=412+g*133
        d.polygon([(xx-5,467),(xx,462),(xx+5,467),(xx,472)],fill=dark)
    # tiny gaps in the ink give the larger brush strokes a printed grain
    ar=np.array(a)
    rnd=np.random.default_rng(416)
    tex=cv2.resize(rnd.standard_normal((196,410)).astype('f'),a.size,interpolation=cv2.INTER_CUBIC)
    ar[:410,:,3]=(ar[:410,:,3]*np.clip(.98+.066*tex[:410]+.063*rnd.normal(size=(410,820)),.48,1)).astype('uint8')
    return Image.fromarray(ar)
def lyrics(text,mode):
    vertical=mode!='B'
    w,h=(220,len(text)*128+126) if vertical else (len(text)*85+254,178)
    a=Image.new('RGBA',(w*2,h*2))
    for i,t in enumerate(text):
        if vertical:
            pos=(w+[-5,8,-4,6][i],169+i*256)
            ft=font(pen,[266,237,258,249][i])
            stamp(a,pos,t,ft,(255,242,207,255))
        else:
            stamp(a,(w+(i-(len(text)-1)/2)*170,h),t,font(serif,124,590),(255,247,228,255))
    d=ImageDraw.Draw(a)
    if vertical:
        y=h*2-106
        d.line((w,y,w,y+79),fill=(250,202,124,202),width=2)
        d.polygon([(w-8,y+20),(w,y+7),(w+8,y+20),(w,y+33)],fill=(255,207,133,255))
    else:
        for sign in [-1,1]:
            x=w+sign*(len(text)*85+20)
            d.polygon([(x-7,h),(x,h-7),(x+7,h),(x,h+7)],fill=(251,197,125,244))
            for j in range(106):
                xx=x+sign*(j+19)
                d.line((xx,h,xx+sign,h),width=2,fill=(244,199,138,round(215*(1-j/106))))
    a=a.resize((w,h),Image.Resampling.LANCZOS)
    # contact shadow and broader falloff keep fine serifs readable on day exteriors
    sh=Image.new('RGBA',a.size)
    for blur,opacity in [(12.,.97),(3.,.88)]:
        sh2=Image.new('RGBA',a.size,(5,8,24,255))
        sh2.putalpha(a.getchannel(3).filter(ImageFilter.GaussianBlur(blur)).point(lambda x:min(228,round(x*opacity*2.13))))
        sh.alpha_composite(sh2,(0,3))
    sh.alpha_composite(a)
    return sh
@lru_cache(32)
def words(txt,mode):
    a=title() if mode=='T' else lyrics(txt,mode)
    return gpu(np.array(a)),*a.size

