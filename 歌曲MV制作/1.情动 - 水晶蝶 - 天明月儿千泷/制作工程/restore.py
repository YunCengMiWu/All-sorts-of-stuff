from pathlib import Path
import torch,torch.nn as nn
import numpy as np,cv2,time
from PIL import Image, ImageOps
torch.set_num_threads(8)
cv2.setNumThreads(3)
folder=Path('master')
folder.mkdir(exist_ok=True)
layers=[]
for i in range(17):
    layers+=[nn.Conv2d(64 if i else 3,64,3,1,1),nn.PReLU(64)]
layers+=[nn.Conv2d(64,48,3,1,1),nn.PixelShuffle(4)]
model=nn.Module()
model.body=nn.Sequential(*layers)
model.load_state_dict(torch.load('realesr-animevideov3.pth',weights_only=True,map_location='cpu')['params'])
model.eval().to(memory_format=torch.channels_last)
@torch.inference_mode()
def sr(img):
    h,w=img.shape[:2]
    ret=np.empty((h*4,w*4,3),np.uint8)
    t=288
    for y in range(0,h,t):
        for x in range(0,w,t):
            x0=max(x-18,0);y0=max(y-18,0)
            im=img[y0:y+t+18,x0:x+t+18]
            it=torch.from_numpy(im.copy()).float().permute(2,0,1)[None]/255.
            pred=model.body(it)+nn.functional.interpolate(it,scale_factor=4,mode='nearest')
            piece=pred.squeeze(0).permute(1,2,0).mul_(255).round_().clamp_(0,255).byte().numpy()
            ret[4*y:4*(y+t),4*x:4*(x+t)]=piece[4*(y-y0):4*(y+t-y0),4*(x-x0):4*(x+t-x0)]
    return ret
for i in dict.fromkeys([13,25,3,4,10,18,1,6,7,8,2,5,9,19,31,30,27,12,11,21,33,34,14,16,17,15,44,77,42,46,24,91,68,52,101,*range(1,106)]):
    src=Path(f'gallery/{i}.img')
    dst=folder/f'{i}.png'
    if not src.is_file() or dst.is_file() or i in [22,37,45,49,53,56,60,65,70,73,78,83,85,94,100,102,103,104,105]:continue
    tic=time.time()
    im=ImageOps.exif_transpose(Image.open(src)).convert('RGB')
    if i==71:im=im.transpose(Image.Transpose.ROTATE_90)
    if i==66:im=im.crop((248,0,1934,950))
    if i==67:im=im.crop((249,0,1720,922))
    if i==43:im=im.crop((53,0,531,209))
    a=np.array(im)
    h,w=a.shape[:2]
    if max(w,h)<=1320 and (w*h<855000 or i in [75,77,80,81,99,34]):
        b=sr(a)
        scale=min(4,2640/max(w,h))
        size=(round(w*scale),round(h*scale))
        b=cv2.resize(b,size,interpolation=cv2.INTER_AREA)
        orig=cv2.resize(a,size,interpolation=cv2.INTER_CUBIC)
        weight=.70 if max(w,h)<800 else .58
        result=cv2.addWeighted(b,weight,orig,1-weight,0)
    else:
        s=min(1,3760/max(w,h))
        result=cv2.resize(a,None,fx=s,fy=s,interpolation=cv2.INTER_AREA)
    Image.fromarray(result).save(dst,compress_level=1)
    print(i,result.shape,round(time.time()-tic,2),flush=True)

