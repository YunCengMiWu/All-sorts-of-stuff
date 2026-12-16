from pathlib import Path
import numpy as np,subprocess,shutil
from scipy import signal
for name in ('情动-水晶蝶.mp3','情动-YEHAIYAHAN.lrc'):
    if not Path(name).exists():shutil.copyfile(Path('C:/Users/my/Downloads')/name,name)
x=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i','情动-水晶蝶.mp3','-ac','1','-ar','22050','-f','f32le','-']),np.float32)
print('Duration',len(x)/22050)
freq=np.fft.rfftfreq(2048,1/22050)
frames=np.lib.stride_tricks.sliding_window_view(x,2048)[::110]
ft=np.vstack([np.abs(np.fft.rfft(a*np.hanning(2048).astype('f'))) for a in np.array_split(frames,100)])
ts=(np.arange(len(ft))*110+1024)/22050
bands=[(30,135),(170,1800),(4000,10000)]
onsets=[]
for a,b in bands:
    band=ft[:,(freq>a)&(freq<b)]
    d=np.log1p(band*4)
    s=np.maximum(0,d[4:]-d[:-4]).mean(axis=1)
    onsets.append(np.r_[0,0,0,0,s]/np.percentile(s,99))
onsets=np.array(onsets)
total=onsets[0]*.9+onsets[1]+onsets[2]*1.5
ps=signal.find_peaks(total,distance=25,prominence=.28)[0]
for v in (onsets[0],onsets[1],onsets[2],total):
    corr=signal.correlate(v-v.mean(),v-v.mean(),method='fft')[len(v)-1:]
    peaks=signal.find_peaks(corr[:1200],distance=20)[0]
    print('Periodicity',[(round(float(i*110/22050),4),round(float(corr[i]/corr[0]),2)) for i in sorted(peaks,key=lambda i:-corr[i])[:10]])
for t in np.arange(0,210.9,60/82*8):
    p=sorted(sorted([i for i in ps if t<=ts[i]<t+60/82*8],key=lambda i:-total[i])[:10])
    print(round(t,2),' '.join(f'{ts[i]:.2f}/{"ksH"[onsets[:,i].argmax()]}{total[i]:.1f}' for i in p))
np.savez('score.npz',ts=ts,onsets=onsets,ps=ps,duration=len(x)/22050)
