// All shader coordinates are in the 1920 x 1080 projection plane, RGB in [0,1].
#define F __device__ __forceinline__
#define K extern "C" __global__ void
#define PIX int x=blockIdx.x*blockDim.x+threadIdx.x,y=blockIdx.y*blockDim.y+threadIdx.y; if(x>=1920||y>=1080)return;int i=y*1920+x;
#define V float3
#define C make_float3
#define Q make_float4
F float sat(float x){return __saturatef(x);}
F float sq(float t){return t*t;}
F float smooth(float a,float b,float x){float f=sat((x-a)/(b-a));return f*f*(3-2*f);}
F float mix(float a,float b,float g){return a+(b-a)*g;}
F V operator*(V a,float b){return C(a.x*b,a.y*b,a.z*b);}
F V operator+(V a,V b){return C(a.x+b.x,a.y+b.y,a.z+b.z);}
F V operator-(V a,V b){return C(a.x-b.x,a.y-b.y,a.z-b.z);}
F V operator*(V a,V b){return C(a.x*b.x,a.y*b.y,a.z*b.z);}
F V mix(V a,V b,float g){return a+(b-a)*g;}
F V rgb(float4 a){return C(a.x,a.y,a.z);}
F float4 rgba(V a){return Q(a.x,a.y,a.z,1.f);}
F float luma(V a){return .2126f*a.x+.7152f*a.y+.0722f*a.z;}
F unsigned hash(unsigned a){
 a^=a>>16;a*=0x7feb352du;a^=a>>15;a*=0x846ca68bu;a^=a>>16;return a;
}
F float rand(int x,int y){return float(hash(x*1664525u+y*1013904223u)>>8)*.000000059604645f;}
F float noise(float x,float y){
 int a=__float2int_rd(x),b=__float2int_rd(y);
 float u=x-a,v=y-b;u=u*u*(3-2*u);v=v*v*(3-2*v);
 return mix(mix(rand(a,b),rand(a+1,b),u),mix(rand(a,b+1),rand(a+1,b+1),u),v);
}
F float cloud(float x,float y){
 return .502f*noise(x,y)+.25f*noise(2.05f*x+5,2.05f*y-4)+.148f*noise(4.1f*x,4.1f*y)+.10f*noise(9.3f*x,9.3f*y);
}
F float4 unorm(uchar4 p){return Q(p.x/255.f,p.y/255.f,p.z/255.f,p.w/255.f);}
F float4 lerp4(float4 p,float4 q,float t){return Q(mix(p.x,q.x,t),mix(p.y,q.y,t),mix(p.z,q.z,t),mix(p.w,q.w,t));}
F float4 tex(const uchar4 *a,int w,int h,float u,float v){
 float x=fminf(w-1.002f,fmaxf(0.f,u*w-.5f)),y=fminf(h-1.002f,fmaxf(0.f,v*h-.5f));
 int ix=int(x),iy=int(y),j=iy*w+ix;
 return lerp4(lerp4(unorm(a[j]),unorm(a[j+1]),x-ix),lerp4(unorm(a[j+w]),unorm(a[j+w+1]),x-ix),y-iy);
}
F float4 samplef(const float4 *a,int w,int h,float x,float y){
 x=fminf(w-1.002f,fmaxf(.0f,x));y=fminf(h-1.002f,fmaxf(.0f,y));
 int ix=int(x),iy=int(y),j=iy*w+ix;
 return lerp4(lerp4(a[j],a[j+1],x-ix),lerp4(a[j+w],a[j+w+1],x-ix),y-iy);
}
F V film(V a,float heat){
 float l=luma(a);
 a=mix(C(l,l,l),a,.91f);
 V cool=C(.014f,.043f,.074f),gold=C(.064f,.032f,-.022f);
 a=a*1.03f +cool*sq(1-l)+gold*(l*l)+C(.072f,.009f,-.063f)*(heat*(.55f+1.75f*l*(1-l)))-C(.017f,.017f,.015f);
 return a;
}
// A camera tracks separate foreground and background plates. The layer boundary is defined in world space.
K plane(float4 *out,const uchar4 *src,const uchar4 *farplane,int w,int h,int id,int layout,int index,
 float center,float U,float V0,float du,float dv,float roll,float yaw,float dx,float dy,
 float lx,float ly,float time,float age,float warm,float energy,float fraction){
 PIX
 float u=(x+.5f)/1920.f,v=(y+.5f)/1080.f;
 float X=x+.5f-center,Y=y-539.5f;
 float seam=1.f,edge=0.f;
 if(layout==1||layout==3){
    float xp=x-960+(y-540)*(layout==1?.205f:.115f)+24*sinf(2.6f*fraction)-12;
    if(layout==1){
      seam=index?smooth(-2,2,xp):1;
      edge=index?(1-smooth(.3f,1.95f,fabsf(xp)))+.13f*expf(-.04f*fabsf(xp)):0;
      if((index&&xp< -2)||(!index&&xp>2))return;
    }else{
      float eta=xp+135*(cloud(x*.005f,y*.005f)-.5f);
      seam=index?smooth(-130,130,eta):1;
      if((index&&xp< -201)||(!index&&xp>201))return;
    }
 }else if(layout==2){
    float xp=x+(y-540)*.105f-640*index+(index==1?1:-1)*19*(fraction-.5f);
    if((index&&xp<-1.1f)||(index<2&&xp>662))return;
    seam=index?smooth(-1,1,xp):1;
    edge=index?(1-smooth(1,2.8f,fabsf(xp)))+.13f*expf(-.06f*fabsf(xp)):0;
 }
 float depth=1.f/(1.f+yaw*X*.00003f);
 float p=U+du*(X+Y*roll)*depth,q=V0+dv*(Y-X*roll)*depth;
 float ripple=0;
 if(id==66){
    ripple=smooth(.828f,.917f,q)*smooth(.164f,.24f,p)*smooth(.71f,.67f,p);
    p+=ripple*.013f*(noise(p*24+time*.456f,q*254-time*1.91f)-.5f);
    q+=ripple*.009f*(noise(p*10-time*.3f,q*103-time*1.63f)-.5f);
 }
 float4 col=tex(src,w,h,p,q);
 V color=rgb(col);
 if(farplane){
    V bg=rgb(tex(farplane,w,h,p+dx,q+dy));
    color=mix(bg,color,col.w);
 }
 if(id==66&&ripple>0){
    float glimmer=noise(22*u,290*v-time*2);
    color=color+C(.67f,.863f,1)*(.33f*smooth(.72f,1.f,glimmer)*ripple);
 }
 color=film(color,warm);
 if(lx>0){
   float ax=(p-lx)/du,ay=(q-ly)/dv;
   float d=ax*ax+ay*ay;
   color=color+C(1,.53f,.097f)*((.126f*expf(-d*.000009f)+.18f*expf(-d*.00008f))*(.88f+.09f*sinf(9*time)+.11f*sinf(5.15f*time)+.26f*energy));
 }
 if(id==25){
    float da=(p-(.789f-.76f*smooth(.036f,.85f,age)));
    float db=q-(.431f+p*.136f);
    float glow=expf(-sq(da*12)-sq(db*14))*.47f+expf(-sq(da*5)-sq(db*94))*.7f+expf(-sq((da+db*.21f)*191)-sq(db*4))*.6f;
    color=color+C(.68f,.904f,1)*(glow*smooth(0,.15f,age)*smooth(1.04f,.73f,age));
 }
 if(id==40){
    float d=sqrtf(sq((p-.19f)*1.78f)+sq(q-.669f));
    float wave=d-fmodf(time*.21f,.62f);
    color=color+C(.38f,.764f,1)*(.115f*expf(-sq(wave*260))*smooth(.075f,.17f,d)*smooth(.58f,.21f,d));
 }
 if(layout) {
    if(index&&seam<1)color=mix(rgb(out[i]),color,seam);
    color=mix(color,C(1,.833f,.55f),sat(.78f*edge));
 }
 out[i]=rgba(color);
}
K splice(float4 *out,const float4 *A,const float4 *B,int mode,float phase,float t){
 PIX
 V a=rgb(A[i]);if(!B){out[i]=rgba(a);return;}
 V b=rgb(B[i]);float u=x/1920.f,v=y/1080.f;
 float z=smooth(0,1,phase),alpha=z,flash=0;
 V tint=C(1,.795f,.539f);
 if(mode==1){ // thin drifting mist
    float w=cloud(3*u+phase*.36f,5*v+sin(u*4))-.5f;
    alpha=smooth(.25f,.75f,z+.42f*w);
    flash=.086f*4*alpha*(1-alpha);
 }else if(mode==2){
    float l=(luma(a)-.5f)*.45f;
    alpha=smooth(.09f,.91f,z+l);
    flash=.44f*expf(-sq((phase-.49f)*6.f))*(.5f+.5f*noise(1.7f*u,v*2));
 }else if(mode==3){
    float pos=1.52f*phase-.24f;
    float d=u+.28f*(v-.5f)-pos;
    alpha=smooth(.084f,-.084f,d);
    flash=1.02f*expf(-sq(d*160))+.195f*expf(-fabsf(d*13));
    tint=C(.78f,.934f,1);
 }else if(mode==4){
    float d=sqrtf(sq((u-.46f)*1.3f)+sq(v-.5f));
    float sw=cloud(u*4.1f,v*3.47f)*.67f+cloud(u*11,v*9)*.33f;
    float h=d*.595f+sw*.45f-z*1.12f+.04f;
    alpha=smooth(.086f,-.064f,h);
    flash=-.195f*expf(-sq(h*11.f));
    tint=C(.93f,1,1);
 }else if(mode==5){
    flash=-.18f*expf(-sq((phase-.5f)*4.f));
    tint=C(.954f,.87f,.76f);
 }else if(mode==6){
    float d=sqrtf(sq((u-.44f)*1.778f)+sq(v-.512f));
    float r=d-phase*1.57f+.23f;
    alpha=smooth(.213f,-.213f,r);
    flash=.21f*expf(-sq(r*24))+.17f*expf(-sq((r+.08f)*64))+.108f*expf(-sq(r*7));
    tint=C(.56f,.861f,1);
 }
 out[i]=rgba(mix(a,b,alpha)+tint*flash);
}
// Quarter-size prefiltered scattering pass, sampled as a separable Gaussian.
K scatter(float4 *dest,const float4 *src,int dir){
 int x=blockIdx.x*blockDim.x+threadIdx.x,y=blockIdx.y*blockDim.y+threadIdx.y;
 if(x>=480||y>=270)return;
 V sum=C(0,0,0);
 if(dir==0){
   for(int j=0;j<4;j++)for(int k=0;k<4;k++){
    V v=rgb(src[(y*4+j)*1920+x*4+k]);
    sum=sum+v*(.0625f*smooth(.43f,1.14f,luma(v)));
   }
 }else{
    float weights=0;
    for(int j=-11;j<=11;j++){
      float w=expf(-sq(j*.189f));
      int a=dir==1?min(479,max(x+j,0)):x,b=dir==2?min(269,max(y+j,0)):y;
      sum=sum+rgb(src[b*480+a])*w;
      weights+=w;
    }
    sum=sum*(1/weights);
 }
 dest[480*y+x]=rgba(sum);
}


// Luminous motes, paper lanterns and wind-borne petals. Each block draws one projected object.
K sprites(float4 *out,const float *dust){
 const float* obj=dust+10*blockIdx.x;
 float x0=obj[0],y0=obj[1],r=obj[2],theta=obj[3],amp=obj[4],lean=obj[5];
 int kind=int(obj[9]);
 int side=int(ceilf(2*r+4)),len=side*side;
 for(int k=threadIdx.x;k<len;k+=blockDim.x){
    V tint=C(obj[6],obj[7],obj[8]);
    int x=int(x0-r-2)+k%side,y=int(y0-r-2)+k/side;
    if(x<0||x>=1920||y<0||y>=1080)continue;
    float X=(x+.5f-x0)/r,Y=(y+.5f-y0)/r,d=X*X+Y*Y;
    if(d>1.f)continue;
    float c=cosf(theta),s=sinf(theta),u=X*c+Y*s,v=-X*s+Y*c;
    float val=0,opacity=0;
    if(kind==0){
       val=expf(-d*6)*.135f+expf(-d*63)*.38f+expf(-d*255)*.72f;
       if(r>19)val+=.13f*expf(-1130*sq(X)-sq(6*Y))+.096f*expf(-sq(4*X)-2230*sq(Y));
    }else if(kind==1){
       float dist=sqrtf(d);
       val=.44f*smooth(.94f,.43f,dist)+.14f*expf(-sq((dist-.69f)*10));
    }else if(kind==2){
       // A warm diffuse halo around a tapered silk lantern
       float xx=fabsf(u)*4.f,yy=v*3.1f;
       float e=fmaxf((xx-.72f+.14f*yy+.094f*yy*yy)*1.22f,fabsf(yy-.064f*xx*xx)-.86f);
       float f=smooth(.21f,-.19f,e);
       float hot=expf(-sq(yy*1.52f-.79f)-sq(1.11f*xx));
       val=.39f*expf(-d*7)+.34f*expf(-d*18)+f*(.79f+hot);
       tint=mix(C(1,.31f,.06f),C(1,.882f,.473f),hot*.98f+.094f);
    }else if(kind==3){
       float tx=u/.73f,ty=(v-.21f*u*u+.095f)/lean;
       float dist=tx*tx+(ty*ty)*(1.32f+.64f*tx);
       float a=fminf(.29f,2.f/r);
       opacity=amp*smooth(1+a,.96f-a,dist);
       tint=tint*(.95f+.35f*ty)+C(.168f,.124f,.092f)*expf(-sq((ty+.06f)*14));
    }else{
       val=expf(-sq(1.86f*u)-sq(25*v));
    }
    if(kind==3){
      int i=y*1920+x;out[i]=rgba(mix(rgb(out[i]),tint,sat(opacity)));
    }else{
      float4 *q=out+y*1920+x;
      atomicAdd(&q->x,tint.x*val*amp);atomicAdd(&q->y,tint.y*val*amp);atomicAdd(&q->z,tint.z*val*amp);
    }
 }
}
// A small translucent butterfly. Wings swing about their own longitudinal hinge, with independent foreshortening.
K butterfly(float4 *out,float X,float Y,float R,float t,float theta,float amp){
 int x=blockIdx.x*blockDim.x+threadIdx.x+int(X)-160;
 int y=blockIdx.y*blockDim.y+threadIdx.y+int(Y)-160;
 if(x<0||x>=1920||y<0||y>=1080)return;
 float cx=(x-X)/R,cy=(y-Y)/R,co=cosf(theta),si=sinf(theta);
 float a=cx*co+cy*si,b=cy*co-cx*si;
 float w=.91f+.706f*sinf(t*21.28f)+.068f*cosf(t*9.2f);
 float k=a>0?1:-1;
 float u=fabsf(a)/(.095f+.91f*sin(w+k*.108f)),v=b-.32f*u*cosf(w+k*.21f);
 float f=sq((u-.494f)*1.8f)+sq((v+.7f*u-.009f)/(.235f+.24f*u));
 float g=sq((u-.35f)*2.48f)+sq((v-.36f*u-.098f)/(.216f+.142f*u));
 float edge=fminf(f,g)+.025f*sinf(23*atan2f(v,u));
 float d=sq(a)+sq(b);
 float wing=smooth(1.06f,.87f,edge)*smooth(.012f,.076f,u);
 float ribs=powf(fabsf(sin(15*atan2f(v,u+.01f)+.8f*u)),21.f);
 float lines=.38f*ribs+.55f*expf(-sq((edge-.768f)*11))+.184f*sin(7*u+v*3);
 V paint=mix(C(.023f,.407f,.713f),C(.76f,1,1.15f),sat(.04f+lines+.58f*u));
 float body=expf(-sq(19*a)-sq(3.75f*b)),ant=expf(-sq((fabsf(a)+.52f*(b+.21f))*63)-sq((b+.35f)*6.8f));
 float4 *q=out+y*1920+x; V img=rgb(*q);
 img=mix(img,paint,amp*wing*.893f)+C(.22f,.79f,1)*(amp*(.46f*expf(-d*1.55f)+.76f*body+.83f*ant+.17f*wing));
 *q=rgba(img);
}
K lens(float4 *out,const float4 *bloom,float t,float energy,float heat,float fog,int side,float sub,float dark,float sun){
 PIX
 float u=(x+.5f)/1920.f,v=(y+.5f)/1080.f;
 V col=rgb(out[i]), glow=rgb(samplef(bloom,480,270,x*.25f,y*.25f));
 float r=sq(u-.5f)+.80f*sq(v-.478f);
 float rim=.98f-.485f*r-.176f*smooth(.18f,.50f,r);
 float w=cloud(2.5f*u+.067f*t,5.6f*v-1.8f*u+.093f*t);
 float beam=noise(u*8+v*3.9f-t*.3f,.03f*t)*.56f+.44f*noise(u*25+v*12.1f-.8f*t,1.f+t*.06f);
 float ray=smooth(.35f,1.4f,u-.24f*v+.38f*beam)*(.45f+.74f*beam);
 V mist=mix(C(.22f,.482f,.765f),C(.875f,.53f,.271f),sat(.51f+heat));
 float mask=1.f-.74f*smooth(.49f,.98f,luma(col));
 col=col*rim+(glow*(.118f+.023f*energy)+mist*(fog*(w*w)*(.31f+.69f*smooth(.55f,.97f,v))+.042f*ray)+C(1,.698f,.381f)*(sun*ray*.172f))*mask;
 col=col*(1+.012f*energy);
 if(side){
    float s=side==-1?u:side==1?1-u:1-v;
    float fall=side==2?smooth(.281f,.042f,s):smooth(.367f,.053f,s);
    col=col*(1-.60f*fall*sub)+C(.009f,.018f,.04f)*(sub*fall);
 }
 out[i]=rgba(col*dark);
}
// rgba art plate, ink/metal iris and a tracking glint on the lyric strokes
K typeplate(float4 *dest,const uchar4 *art,int width,int height,float left,float top,float zoom,float opacity,float write,float highlight,int kind){
 int x=blockIdx.x*blockDim.x+threadIdx.x+int(left),y=blockIdx.y*blockDim.y+threadIdx.y+int(top);
 if(x<0||x>=1920||y<0||y>=1080)return;
 float u=(x-left+.5f)/(width*zoom),v=(y-top+.5f)/(height*zoom);
 if(u>=1||v>=1)return;
 float4 a=tex(art,width,height,u,v);
 if(a.w<=.001f)return;
 V col=rgb(a);
 float z=kind==0?u*.86f+v*.12f:kind==1?v:u;
 float mask=smooth(-.038f,.068f,write-z+.04f*(noise(u*57,v*53)-.5f));
 float sheen=expf(-sq((z-highlight)*(kind==0?17:9)));
 if(kind==0)col=mix(col,C(.714f,.359f,.072f),.69f*sheen);
 else col=mix(col,C(1,.722f,.313f),sheen*.81f*smooth(.38f,.9f,luma(col)));
 int i=y*1920+x;
 dest[i]=rgba(mix(rgb(dest[i]),col,a.w*opacity*mask));
}
F float knee(float a){
   return a>.852f?.852f+.148f*(1.f-expf(-6.756757f*(a-.852f))):a;
}
F V finish(float4 a,int i,unsigned n,float opacity){
 V col=rgb(a);
 float grain=(rand(i,n)+rand(i+1597,n)-1)*.0136f;
 col=C(knee(col.x),knee(col.y),knee(col.z))+C(grain,grain,grain);
 return C(sat(col.x)*opacity,sat(col.y)*opacity,sat(col.z)*opacity);
}
K outputRGB(const float4 *img,uchar3 *out,int n,float opacity){
 PIX V c=finish(img[i],i,n,opacity);
 out[i]=make_uchar3(c.x*255+.5f,c.y*255+.5f,c.z*255+.5f);
}
K output420(const float4 *img,unsigned char *out,int n,float opacity){
 int x=(blockIdx.x*blockDim.x+threadIdx.x)*2,y=(blockIdx.y*blockDim.y+threadIdx.y)*2;
 if(x>=1920||y>=1080)return;
 V acc=C(0,0,0);
 for(int k=0;k<4;k++){
    int i=(y+k/2)*1920+x+k%2;
    V c=finish(img[i],i,n,opacity);
    out[i]=(unsigned char)(16.5f+219.f*luma(c));acc=acc+c*.25f;
 }
 int j=1920*1080+y/2*960+x/2;
 float l=luma(acc);
 out[j]=(unsigned char)(128.5f+120.71568f*(acc.z-l));
 out[j+960*540]=(unsigned char)(128.5f+142.24056f*(acc.x-l));
}
