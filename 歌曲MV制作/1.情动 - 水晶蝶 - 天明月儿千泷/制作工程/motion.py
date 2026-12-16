"""World-space particle positions. The lens projects the drifting particles at different distances."""
from cut import *
keys={'dust':(.08,.21,.2),'sky':(-.21,.14,.03),'lake':(-.24,.23,.0),
      'lantern':(.22,.16,.32),'sun':(.29,.153,1.),'night':(-.24,.25,0),
      'leaf':(.17,.16,.95),'steel':(-.23,.23,.1),'ember':(.31,.106,.21),
      'glass':(-.16,.14,.048),'petal':(.16,.20,.26),'red':(.25,.12,.6),
      'lotus':(-.153,.12,.45),'firefly':(.12,.2,.44)}
def clamp(x):return max(0.,min(1.,x))
def ss(x):
    x=clamp(x)
    return x*x*(3-2*x)
bins=data['onsets']
energy=np.maximum(.7*bins[0]+.3*bins[1],.62*bins[2])
pulses=energy[data['ps']]
def envelope(t):
    # Explicit low- and high-band transients, decaying over the next few frames.
    j=np.searchsorted(hits,t+.01)
    k=max(0,j-6)
    return float(np.max(np.r_[.0,np.exp((hits[k:j]-t)*9.5)*np.minimum(1.6,pulses[k:j])]))
rng=np.random.default_rng(19780802)
a,b,depth,s,d1,d2,rate,osc=rng.random((8,306)).astype('f')
plans=[(1.2,4.83,[(184,733),(542,585),(937,621),(1225,487),(1530,192)],41),
 (49.83,53.0,[(1637,471),(1486,376),(1584,290),(1709,301),(2031,28)],50),
 (117.19,122.72,[(2012,289),(1494,421),(1354,307),(1021,572),(397,697)],44),
 (122.72,127.99,[(397,697),(529,541),(674,623),(1022,493),(1979,-53)],38),
 (162.47,166.71,[(452,922),(351,709),(575,632),(745,465),(1649,147)],49),
 (190.87,196.85,[(282,720),(687,801),(964,758),(1517,755),(2023,523)],44),
 (201.23,209.34,[(1990,455),(1460,279),(1096,541),(906,806),(-115,895)],39)]
def butterfly(t):
    for t0,t1,pts,R in plans:
        if t0<t<t1:
            u=(t-t0)/(t1-t0)
            def point(u):
                p=u*(len(pts)-1)
                j=min(len(pts)-2,int(p))
                v=p-j
                A,B,C,D=np.array([pts[min(len(pts)-1,max(0,k))] for k in range(j-1,j+3)],float)
                return .5*(2*B+(C-A)*v+(2*A-5*B+4*C-D)*v*v+(3*(B-C)+D-A)*v**3)
            x,y=point(u)
            dx,dy=point(u+.003)-point(u-.003)
            return x+5*sin(6*t),y+12*cos(7*t),R*(.88+.18*cos(t*2.88)),t,atan2(dx,-dy)*.71+.11*sin(t*5),ss((t-t0)*2.5)*ss((t1-t)*2.5)
def population(t,pulse,ambi):
    items=[]
    # The far field keeps moving across the cuts, while foreground layers respond to the edit.
    z=.14+depth*.92
    tx=(a*2280+60*np.sin(osc*52+t*1.09)+t*(31-62*rate)/z)%2280-180
    ty=(b*1380-t*(12+18*d1)/z+41*np.sin(t*.74+d2*42))%1380-150
    bright=(.56+.4*np.sin(5*d2+t*(.76+d1*2))**2+.15*pulse)*(.18+.68*s)
    base=np.zeros((306,10),'f')
    base[:,0]=tx;base[:,1]=ty;base[:,2]=(3.2+5*s)/z**.66
    base[:,4]=bright*.7
    base[:,6:9]=[1,.788,.393]
    base[::4,6:9]=[.49,.788,1]
    base[72:90,2]*=3.1;base[72:90,4]*=.33;base[72:90,9]=1
    items.append(base[:90].copy())
    for mood,amt in ambi:
        if amt<.001:continue
        q=base.copy();q[:,4]*=amt
        if mood in ('lantern','sky','lake'):
            q[:,0]=(a*2280-180+66*np.sin(osc*18+t*.48)+21*t)%2280-150
            q[:,1]=(b*1480-27*t/(.22+z))%1480-240
            q[:,2]=5+s*17/z**.8
            q[:,3]=.09*np.sin(t+d1*11)-.06
            q[:,4]=amt*(.56+.27*np.sin(t*1.1+a*24)**2+.12*pulse)*np.clip(np.abs(q[:,0]-940)/520+.22,0,1)
            q[:,9]=2
            ct=33 if mood=='lantern' else 13
            if mood=='sky':q[:,4]*=.56
            if mood=='lake':
                q[:,4]*=np.clip((789-q[:,1])/114,0,1)
                q[:,2]*=.61
            items.append(q[93:93+ct])
        if mood in ('red','leaf','petal','steel','ember'):
            # Petals tumble as the wind displaces them. Depth determines scale and speed.
            q=base.copy()
            v=(161 if mood=='red' else 83) if mood!='steel' else 384
            q[:,0]=((a*2450+t*(v+37*s)/z+65*np.sin(osc*12+t*1.21))%2450)-255
            q[:,1]=(b*1460+(1 if mood not in ('ember','steel') else -1)*t*(57+48*d1)/z+95*np.sin(.79*t+s*24))%1460-168
            q[:,2]=(4+13*s)/z**.85
            q[:,3]=a*10+t*(.42+1.52*d1)+.49*np.sin(t+osc*6)
            q[:,4]=amt*(.52+.36*rate)*np.minimum(1,.52+depth)
            q[:,5]=.089+.387*np.abs(np.sin(d2*15+t*1.7))
            q[:,6:9]={'leaf':[.95,.732,.212],'petal':[1,.626,.597],'red':[.86,.072,.037],'ember':[1,.404,.08],'steel':[.56,.862,1]}[mood]
            q[:,9]=3
            if mood in ('steel','ember'):
                q[:,9]=4;q[:,3]=-.39-.46*rate;q[:,2]*=.92
            n={'leaf':44,'petal':53,'red':93,'ember':87,'steel':43}[mood]
            items.append(q[95:95+n])
        if mood in ('lotus','firefly','glass','sun','night'):
            q=base.copy()
            q[93:,4]*=amt*(1.18 if mood=='firefly' else .73)
            q[93:,2]*=1.51
            if mood in ('lotus','glass','night'):q[93:,6:9]=[.448,.827,1.]
            if mood=='firefly':
                q[93:,1]=.49*q[93:,1]+361;q[93:,6:9]=[1,.909,.393]
            items.append(q[93:290 if mood=='firefly' else 172])
    fly=butterfly(t)
    if fly:
        tail=[]
        for i in range(1,31):
            p=butterfly(t-i*.024)
            if p:
                x,y,r,_,_,m=p
                tail.append([x+sin(13.29*i)*i,y+cos(i*3.45)*i,12*(1-i/39),0,m*(1-i/31)*.78,0,.397,.817,1,0])
        if tail:items.append(np.array(tail,'f'))
    return np.concatenate(items),fly

