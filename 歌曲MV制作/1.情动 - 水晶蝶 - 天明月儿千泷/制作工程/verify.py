"""Decode the entire master, verify audio alignment and build a frame index for review."""
from cut import *
import cv2,subprocess,json,hashlib,sys,os
from scipy import signal
from pathlib import Path
project=Path(__file__).resolve().parent
target=project if list(project.glob('情动*1080p*.mp4')) else project.parent
fn=next(target.glob('情动*1080p*.mp4'))
def probe(*opts):
    arr=['ffprobe','-v','error',*opts,'-of','json',str(fn)]
    return json.loads(subprocess.check_output(arr).decode('utf-8'))
meta=probe('-show_streams','-show_format')
video,audio=meta['streams'][:2]
assert video['width']==1920 and video['height']==1080 and video['avg_frame_rate']=='30/1'
assert video['codec_name']=='h264' and audio['codec_name']=='aac'
def read(f):
    return np.frombuffer(subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(f),'-map','0:a:0','-ac','1','-ar','44100','-f','f32le','-']),np.float32)
A=read('情动-水晶蝶.mp3')
D=read(fn)
av={}
for t in [2,29,74,112,149,180,205]:
    u=44100*t
    a=A[u:u+132300]
    b=D[u:u+132300]
    v=signal.correlate(b,a,method='fft')
    j=np.argmax(v)
    av[t]={'lag_samples':int(j-len(a)+1),'correlation':round(float(v[j]/np.linalg.norm(a)/np.linalg.norm(b)),6)}
print('sync',av,flush=True)
fr=Path('frames')
fr.mkdir(exist_ok=True)
marks={}
for i,s in enumerate(shots):
    stop=shots[i+1].time if i+1<len(shots) else duration
    marks[round((stop+s.time)*15)]=i
assert len(marks)==len(shots)
cap=cv2.VideoCapture(str(fn))
assert cap.isOpened()
cv2.setNumThreads(3)
count=0
prev=None
deltas=[]
levels=[]
while True:
    ok,im=cap.read()
    if not ok:break
    small=cv2.resize(im,(128,72),interpolation=cv2.INTER_AREA)
    levels.append(small.mean())
    if prev is not None:deltas.append(float(cv2.absdiff(small,prev).mean()))
    if count in marks:
        cv2.imwrite(str(fr/f'{marks[count]:02}.jpg'),cv2.resize(im,(480,270),interpolation=cv2.INTER_AREA),[cv2.IMWRITE_JPEG_QUALITY,90])
    if count==287:(target/'情动 · 封面.png').write_bytes(cv2.imencode('.png',im)[1].tobytes())
    if count%1500==0:print('decoded',count,flush=True)
    prev=small
    count+=1
cap.release()
duration_v=float(video['duration'])
duration_a=float(audio['duration'])
print('Frames, audio, video',count,duration_a,duration_v)
bad=[i for i,v in enumerate(levels) if v<3 and 36<i<count-102]
held=[i+1 for i,d in enumerate(deltas) if d<.035 and 36<i<count-102]
diff=sorted([(round((i+1)/30,3),round(d,2)) for i,d in enumerate(deltas) if d>20],key=lambda z:-z[1])
print('Black frames',bad[:20],'held frames',len(held),'biggest interframe differences',diff[:20])
used={c.image for s in shots for c in s.layers}
assert not used & {41,55,61,62,106}
assert count==int(video['nb_frames'])==ceil(len(A)/44100*30-1e-5)
assert not bad and abs(duration_a-duration_v)<.04 and abs(duration_a-len(A)/44100)<.04
assert all(abs(a['lag_samples'])<700 and a['correlation']>.95 for a in av.values())
stats=dict(file=fn.name,width=1920,height=1080,fps=30,decoded=count,seconds_audio=duration_a,seconds_video=duration_v,seconds_source=len(A)/44100,
           size=fn.stat().st_size,video_bps=video['bit_rate'],audio_bps=audio['bit_rate'],audio_alignment=av,black_frames=bad,held_frames=held,
           shot_count=len(shots),source_count=len(used),lyric_count=len(lines),sha256=hashlib.file_digest(fn.open('rb'),'sha256').hexdigest())
Path('验片记录.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),'utf8')
print('QC PASS')

