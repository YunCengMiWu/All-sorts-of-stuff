exec(open('restore.py',encoding='utf8').read().split('for i in dict.fromkeys')[0])
def write_gif(n,first,last):
    im=Image.open(f'gallery/{n}.img')
    for k in range(first,last+1):
        dst=folder/f'{n}_{k}.png'
        if dst.exists():continue
        im.seek(k)
        a=np.array(im.convert('RGB'))
        a=cv2.bilateralFilter(a,5,35,1.15)
        b=sr(a)
        target=(1600,900)
        small=cv2.addWeighted(cv2.resize(b,target,interpolation=cv2.INTER_AREA),.83,cv2.resize(a,target,interpolation=cv2.INTER_CUBIC),.17,0)
        Image.fromarray(small).save(dst,compress_level=1)
        print(n,k,flush=True)
for a,b,c in [(85,4,22),(84,0,36),(102,0,38),(100,0,30),(83,0,30)]:write_gif(a,b,c)

