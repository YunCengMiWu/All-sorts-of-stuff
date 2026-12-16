from cut import *
from motion import *
import plates, cv2,os,sys,subprocess,bisect,time
from gpu import Engine, Buffer,P
from PIL import Image, ImageDraw
from pathlib import Path
FPS=30
W,H=1920,1080
COUNT=ceil(duration*FPS-1e-5)
outfile='情动 - 水晶蝶（天明与月儿）1080p.mp4'
modes={'d':0,'c':0,'mist':1,'light':2,'blade':3,'ink':4,'night':5,'wave':6}
arrangements={'':0,'split':1,'scroll':2,'silk':3}
bounds=[s.time-s.dissolve*.5 for s in shots]
def active(t):
    m=max(0,bisect.bisect_right(bounds,t)-1)
    s=shots[m]
    if m and t<s.time+s.dissolve*.5:
        return [m-1,m],clamp(.5+(t-s.time)/s.dissolve)
    return [m],0.
def subtitle(t):
    for i,(start,txt) in enumerate(lines):
        end=ends[i]
        if start-.125<t<end+.09:
            mode=placement[i]
            v=mode!='B'
            progress=t-start+.125
            opacity=ss(progress/.225)*ss((end+.09-t)/.363)
            glint=np.interp(t-start,syllables[i]+[end-start],[(k+.5)/len(txt) for k in range(len(txt))]+[1.36])
            return mode,txt,opacity,1.2*ss(progress/(.69 if v else .48)),glint
    return '', '',0.,0.,0.
class Renderer:
 def __init__(self):
    self.pipeline=Engine('cinema.cu')
    self.run=self.pipeline.run
    self.plates=[Buffer(W*H*16) for i in range(2)]
    self.img=Buffer(W*H*16)
    self.glow=Buffer(W*H)
    self.blur=Buffer(W*H)
    self.objects=Buffer(1024*10*4)
    self.output=Buffer(W*H*3)
    self.frame=np.empty(W*H*3//2,np.uint8)
    self.position=None
 def render_shot(self,idx,frame,t,pulse):
    s=shots[idx]
    end=shots[idx+1].time if idx+1<len(shots) else duration
    right=shots[idx+1].dissolve*.5 if idx+1<len(shots) else 0
    pct=clamp((t-bounds[idx])/(end+right-bounds[idx]))
    speed=.39*pct+.61*ss(pct)
    if s.enter in ['blade','c'] and idx>0:speed=.63*pct+.37*(1-(1-pct)**4)
    layout=arrangements[s.layout]
    for j,l in enumerate(s.layers):
        n=l.image
        if l.movie:
            phase=l.movie[0]+pct*(l.movie[1]-l.movie[0])
            src,far,w,h=plates.movie(n,phase)
        else:src,far,w,h=plates.plate(n)
        center,width=[(960,1920),(480+960*j,1260),(320+640*j,805),(480+960*j,1590)][layout]
        if layout==3:center=542+j*836
        if layout==2:center=337+j*623
        z,u,v=[a+speed*(b-a) for a,b in zip(l.p,l.q)]
        a=(l.roll*(speed-.5)+.183*sin(idx*5.23+speed*3.14))*pi/180.
        yaw=sin(idx*6.09+j*3.4)*(.56-speed)*.384
        if n==36 and s.number==5.5:a=yaw=0.
        z+=.0028*pulse if s.ambience=='steel' else .00026*pulse
        if n==66:width=1920
        height=1080
        sc=max(width/w,height/h)*z
        du=1/(sc*w);dv=1/(sc*h)
        def cap(x,m):
            return max(m,min(1-m,x)) if m<.5 else .5
        u=cap(u,(width/2+abs(a)*540+4)*du)
        v=cap(v,(height/2+abs(a)*960+4)*dv)
        # Only the background shifts during a dolly. No face mesh deformation.
        dx=(speed-.5)*(-1 if idx%2 else 1)*(32 if n not in [39,40,35] else 15)*du
        dy=(speed-.5)*9*dv
        lx,ly=s.light or (-1.,-1.)
        self.run('plane',frame,src,far or P(),w,h,n,layout,j,
              *map(float,(center,u,v,du,dv,a,yaw,dx,dy,lx,ly,t,t-s.time,keys[s.ambience][0],pulse,pct)))
        if n==36:self.position=(960+(.3012-u-dx)/du,540+(.375-v-dy)/dv,.795/(1920*du))
 def drawart(self,txt,mode,cx,cy,z,a,write,glint):
    art,w,h=plates.words(txt,mode)
    kind=0 if mode=='T' else 2 if mode=='B' else 1
    self.run('typeplate',self.img,art,w,h,float(cx-w*.5*z),float(cy-h*.5*z),float(z),float(a),float(write),float(glint),kind,
             grid=(ceil(w*z/16),ceil(h*z/16)))
 def render(self,t,rgb=True):
    t=float(t)
    pulse=envelope(t)
    ids,phase=active(t)
    for j,k in enumerate(ids):self.render_shot(k,self.plates[j],t,pulse)
    self.run('splice',self.img,self.plates[0],self.plates[1] if len(ids)>1 else P(),modes[shots[ids[-1]].enter],float(phase),t)
    ambi=[(shots[k].ambience,ss(phase) if j else 1-ss(phase)) for j,k in enumerate(ids)]
    heat,fog,sun=[float(sum(keys[n][k]*a for n,a in ambi)) for k in range(3)]
    objs,fly=population(t,pulse,ambi)
    self.objects.put(objs)
    self.run('sprites',self.img,self.objects,grid=(len(objs),1),block=(256,1))
    if fly:self.run('butterfly',self.img,*map(float,fly),grid=(20,20))
    for j in range(3):
        self.run('scatter',self.blur if j==1 else self.glow,self.img if not j else self.glow if j==1 else self.blur,j,grid=(30,17))
    mode,txt,opacity,write,glint=subtitle(t)
    side={'L':-1,'R':1,'B':2,'':0}[mode]
    self.run('lens',self.img,self.glow,t,pulse,heat,fog,side,float(opacity),1.,sun)
    if mode:
        z=1. if mode=='B' else 1+.025*(1-write/1.2)
        cx={'L':222,'B':960,'R':1698}[mode]
        cy=(946 if mode=='B' else 536)+(1-opacity)*8
        self.drawart(txt,mode,cx,cy,z,opacity,write,glint)
    if (4.37<t<11.5 or 200.63<t<205.55) and self.position:
        h,k=(4.37,11.5) if t<15 else (200.63,205.55)
        intro=t-h
        x,y,z=self.position
        self.drawart('情动','T',x,y+4,z,ss(intro/.51)*ss((k-t)/.83),1.17*ss(intro/1.62),(intro-1.3)/3.)
    opacity=ss(t/1.14)*ss((duration-t-.114)/3.14)
    if rgb:
        self.run('outputRGB',self.img,self.output,int(t*FPS),float(opacity))
        return self.output.get(np.empty((H,W,3),np.uint8))
    self.run('output420',self.img,self.output,int(t*FPS),float(opacity),grid=(60,34))
    return self.output.get(self.frame)
def encode(r,out,start=0,end=COUNT,rate=FPS,quality=16):
    total=end-start
    secs=total/rate
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','yuv420p','-s','1920x1080','-r',str(rate),'-i','-',
         '-ss',str(start/rate),'-i','情动-水晶蝶.mp3','-map','0:v:0','-map','1:a:0','-t',str(secs),
         '-c:v','libx264','-preset','medium','-crf',str(quality),'-profile:v','high','-level:v','4.1','-pix_fmt','yuv420p',
         '-threads','14','-maxrate','34M','-bufsize','42M','-g',str(rate*3),'-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv',
         '-c:a','aac','-b:a','320k','-ar','44100','-metadata','title=情动 · 天明与月儿','-metadata','artist=水晶蝶','-movflags','+faststart',str(out)]
    t0=time.monotonic()
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for j in range(start,end):
            proc.stdin.write(r.render(j/rate,False))
            if (j-start)%150==0 or j==end-1:
                dt=time.monotonic()-t0
                print(f'{j-start+1:5} / {total}   {j/rate:7.2f}s   elapsed {dt:.1f}s   {(j-start+1)/dt:.2f} fps',flush=True)
    finally:
        proc.stdin.close()
        ret=proc.wait()
    if ret:raise RuntimeError('Encoding failed',ret)
def contact(r):
    for k in range(0,len(shots),20):
        a=Image.new('RGB',(1600,1250))
        d=ImageDraw.Draw(a)
        for j in range(k,min(k+20,len(shots))):
            x=(j-k)%4*400;y=(j-k)//4*250
            t=(shots[j].time+(shots[j+1].time if j+1<len(shots) else duration))*.5
            fr=Image.fromarray(r.render(t))
            a.paste(fr.resize((400,225),Image.Resampling.LANCZOS),(x,y))
            d.text((x+3,y+226),f'{j:02}   {t:6.2f} s     {shots[j].number}    {[l.image for l in shots[j].layers]}',fill='#dddddd',font=plates.font('C:/Windows/Fonts/arial.ttf',16))
        a.save(f'preview/contact{k//20}.jpg',quality=94)
        print(k,flush=True)
if __name__=='__main__':
    Path('preview').mkdir(exist_ok=True)
    r=Renderer()
    if 'all' in sys.argv:encode(r,outfile)
    elif 'sheet' in sys.argv:contact(r)
    elif 'sample' in sys.argv:encode(r,'preview/sample.mp4',int(float(sys.argv[2])*FPS),int(float(sys.argv[3])*FPS))
    else:
        for u in sys.argv[1:]:
            im=Image.fromarray(r.render(float(u)))
            im.save(f'preview/t{u}.jpg',quality=95,subsampling=0)

