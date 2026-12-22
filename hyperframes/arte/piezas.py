"""Recorta la ilustración de referencia en piezas de marioneta: cuerpo, piernas, brazos rectos, manos y rasgos."""
import cv2, numpy as np, cairo, json, re, sys, vtracer, io
from PIL import Image
K=4; IM=cv2.cvtColor(cv2.imread('ref.png')[:,:,:3],cv2.COLOR_BGR2RGB)
_o=np.clip((95-IM.max(2).astype(float))/30,0,1)[...,None]; _v=IM.astype(float); IM=(_v*(1-_o)+np.interp(_v,[0,8,18,34,60,95],[4,7,27,43,68,95])*_o).astype(np.uint8)   # la ropa negra se aclara un poco para que se lean sus costuras
BIG=cv2.resize(IM,None,fx=K,fy=K,interpolation=cv2.INTER_CUBIC)
for _ in range(3): BIG=cv2.bilateralFilter(BIG,9,11,5)
a=cv2.GaussianBlur(BIG,(0,0),4).astype(int); mn=BIG.min(2)
fondo=((mn>226)|((a[...,2]-a[...,0]>4)&(mn>85)&(np.arange(a.shape[0])[:,None]>1095*K))).astype(np.uint8)
n,lab,st,_=cv2.connectedComponentsWithStats(fondo,connectivity=4)
FUERA=lab==lab[4,4]
for i in range(1,n):                                   # sombra del piso y huecos que tocan el fondo
    if st[i,1]>1090*K:
        q=BIG[lab==i].mean(0)
        if q[2]-q[0]>5: FUERA|=lab==i
for x,y in((1061,1010),(325,700),(325,950),(632,760),(636,800),(912,700),(930,900),(622,900),(165,960),(460,950)):
    if lab[y*K,x*K]: FUERA|=lab==lab[y*K,x*K]
FUERA=cv2.dilate(FUERA.astype(np.uint8),np.ones((5,5)))>0
TINTA=(15,11,14); PIEL=(253,174,117); PIEL_S=(228,138,90); NEG=tuple(int(v) for v in np.median(IM[350:380,200:235].reshape(-1,3),0)); NEG_S=(23,18,23); AMB=tuple(int(v) for v in np.median(IM[450:490,1080:1140].reshape(-1,3),0)); AMB_S=(211,125,5)
def curva(c,p,cerrado):
    p=[np.array(q,float) for q in p]; m=len(p); g=lambda i:p[i%m] if cerrado else p[max(0,min(m-1,i))]
    c.move_to(*p[0])
    for i in range(m if cerrado else m-1):
        a0,a1,a2,a3=g(i-1),g(i),g(i+1),g(i+2); c.curve_to(*(a1+(a2-a1)*0+(a2-a0)/6),*(a2-(a3-a1)/6),*a2)
    if cerrado: c.close_path()
class L:
    """Lienzo en coordenadas del dibujo original (o locales si se da base vacía)."""
    def __init__(s,caja,base=True):
        s.c=caja; x0,y0,x1,y1=caja; s.w,s.h=(x1-x0)*K,(y1-y0)*K
        s.im=np.zeros((s.h,s.w,4),np.uint8)
        if base: s.im[...,:3]=BIG[y0*K:y1*K,x0*K:x1*K]; s.im[...,3]=np.where(FUERA[y0*K:y1*K,x0*K:x1*K],0,255)
    def capa(s,f):
        z=cairo.ImageSurface(cairo.FORMAT_ARGB32,s.w,s.h); c=cairo.Context(z); c.scale(K,K); c.translate(-s.c[0],-s.c[1]); c.set_line_join(1); c.set_line_cap(1); f(c); z.flush()
        return np.ndarray((s.h,s.w,4),np.uint8,bytearray(z.get_data()))
    def masc(s,p,liso=True): 
        def f(c): (curva(c,p,True) if liso else [c.move_to(*p[0]),[c.line_to(*q) for q in p[1:]],c.close_path()]); c.set_source_rgb(1,1,1); c.fill()
        return s.capa(f)[...,3]/255.
    def pinta(s,m,col,sobre=False):
        m=m[...,None]; s.im[...,:3]=(s.im[...,:3]*(1-m)+np.array(col)*m).astype(np.uint8)
        if not sobre: s.im[...,3]=np.maximum(s.im[...,3],(m[...,0]*255).astype(np.uint8))
        return s
    def llena(s,p,col,liso=True): return s.pinta(s.masc(p,liso),col)
    def linea(s,p,g=5,col=TINTA,sobre=False):
        def f(c): curva(c,p,False); c.set_line_width(g); c.set_source_rgb(1,1,1); c.stroke()
        return s.pinta(s.capa(f)[...,3]/255.,col,sobre)
    def deja(s,p,liso=True): s.im[...,3]=(s.im[...,3]*s.masc(p,liso)).astype(np.uint8); return s
    def quita(s,p,liso=True): s.im[...,3]=(s.im[...,3]*(1-s.masc(p,liso))).astype(np.uint8); return s
    def pon(s,o,dx=0,dy=0):
        z=np.zeros_like(s.im); X=int((o.c[0]+dx-s.c[0])*K); Y=int((o.c[1]+dy-s.c[1])*K); x0,y0=max(0,X),max(0,Y); x1,y1=min(s.w,X+o.w),min(s.h,Y+o.h)
        z[y0:y1,x0:x1]=o.im[y0-Y:y1-Y,x0-X:x1-X]; m=z[...,3:]/255.; s.im[...,:3]=(s.im[...,:3]*(1-m)+z[...,:3]*m).astype(np.uint8); s.im[...,3]=np.maximum(s.im[...,3],z[...,3]); return s
    def espejo(s): x0,y0,x1,y1=s.c; s.c=(-x1,y0,-x0,y1); s.im=s.im[:,::-1].copy(); return s
def endereza(cadena,caja,ys,fino=1.):
    """Estira una extremidad del dibujo sobre una línea vertical: cadena = puntos del centro, ys = altura de cada uno en la pieza."""
    from scipy.interpolate import PchipInterpolator as I
    p=np.array(cadena,float); fx,fy=I(ys,p[:,0],extrapolate=True),I(ys,p[:,1],extrapolate=True); o=L(caja,False)
    Y=(np.arange(o.h)+.5)/K+caja[1]; X=((np.arange(o.w)+.5)/K+caja[0])/fino; Yc=np.clip(Y,ys[0],ys[-1]); tx,ty=fx.derivative()(Yc),fy.derivative()(Yc)
    q=cv2.GaussianBlur(np.stack([tx,ty],1).astype(np.float64),(1,0) if 0 else (1,161),0) ; q/=np.hypot(q[:,0],q[:,1])[:,None]; cx=fx(Yc)+(Y-Yc)*q[:,0]; cy=fy(Yc)+(Y-Yc)*q[:,1]
    mx=(cx[:,None]+q[:,1][:,None]*X[None]); my=(cy[:,None]-q[:,0][:,None]*X[None]); o.mapa=(mx,my)
    o.im[...,:3]=cv2.remap(BIG,(mx*K).astype(np.float32),(my*K).astype(np.float32),cv2.INTER_CUBIC); o.im[...,3]=255; return o
def recorta(o,p,cierra=True,g=5):
    """Máscara y contorno de una pieza enderezada, dados en coordenadas del dibujo original."""
    z=L((0,0,1254,1254),False); m=z.masc(p); mx,my=o.mapa; f=lambda q:cv2.remap(q.astype(np.float32),(mx*K).astype(np.float32),(my*K).astype(np.float32),cv2.INTER_LINEAR)
    o.im[...,3]=(f(m)*255).astype(np.uint8)
    def t(c): curva(c,p,cierra); c.set_line_width(g*2); c.set_source_rgb(1,1,1); c.stroke()
    o.pinta(f(z.capa(t)[...,3]/255.)*f(m),TINTA,True); return o
def tinta(o,poly,centro,ang,esc,a,piel=PIEL):
    """Pasa un tatuaje del dibujo a la pieza: multiplica la piel por lo oscuro del original."""
    x0,y0=np.min(poly,0)-6; x1,y1=np.max(poly,0)+6; z=L((int(x0),int(y0),int(x1),int(y1))); m=z.masc(poly); m=cv2.erode(m,np.ones((9,9))); m=cv2.GaussianBlur(m,(0,0),3)
    gr=z.im[...,:3].astype(np.float32).mean(2); r=np.clip(gr/np.mean(piel)*1.12,.12,1); r=np.where(r>.8,1,r); r=1-(1-r)*m; r=r.astype(np.float32)
    ex,ey=esc; M=np.array([[np.cos(ang)*ex,-np.sin(ang)*ex],[np.sin(ang)*ey,np.cos(ang)*ey]]); c0=(np.array(centro)-[z.c[0],z.c[1]])*K; c1=(np.array(a)-[o.c[0],o.c[1]])*K; T=np.hstack([M,(c1-M@c0)[:,None]])
    R=cv2.warpAffine(r,T,(o.w,o.h),borderValue=1.); o.im[...,:3]=(o.im[...,:3]*R[...,None]).astype(np.uint8); return o
def perfil(ys,ws,cx=0): return [(cx-w,y) for y,w in zip(ys,ws)],[(cx+w,y) for y,w in zip(ys,ws)]
def piel(o,ys,ws,tapa=False):
    i,d=perfil(ys,ws); ini=[(-30,ys[0]-14),(-18,ys[0]-28),(0,ys[0]-32),(18,ys[0]-28),(30,ys[0]-14)] if tapa else []; p=i[::-1]+ini+d
    o.llena(p,PIEL); m=o.masc(p); som=np.clip(m-np.roll(m,-int(9*K),1),0,1)*0; s=o.masc([(x-11 if x>0 else x-60,y) for x,y in p]); o.pinta(np.clip(m-s,0,1),PIEL_S)
    return o,p
def traza(o,p,g=5): return o.linea(p,g)
def reloj(o,y,w,tipo):
    if tipo=='reloj': o.llena([(-w-3,y-8),(w+3,y-8),(w+3,y+8),(-w-3,y+8)],TINTA,False); o.llena([(-w,y-5),(w,y-5),(w,y+5),(-w,y+5)],(50,44,54),False); o.llena([(-13,y-15),(10,y-15),(13,y-12),(13,y+12),(10,y+15),(-13,y+15),(-16,y+12),(-16,y-12)],TINTA,False); o.llena([(-10,y-12),(8,y-12),(10,y-10),(10,y+10),(8,y+12),(-10,y+12),(-13,y+10),(-13,y-10)],(120,116,126),False); o.llena([(-9,y-10),(6,y-10),(8,y+9),(-10,y+9)],(12,10,14),False)
    else:
        o.llena([(-w-3,y-9),(w+3,y-9),(w+3,y+9),(-w-3,y+9)],TINTA,False); o.linea([(-w+1,y-3),(w-1,y-3)],3,(74,66,80),True)
        if tipo=='pulsera':
            for x in(-10,0,10): o.llena([(x-2,y+1),(x+3,y+1),(x+3,y+6),(x-2,y+6)],(250,190,40),False)
    return o
def guarda(o,nombre,sal,ox=0,oy=0,capas=10,mota=24):
    if nombre[:4] in('leo_','vale','nico') and nombre[-2:] in('pI','pD','_c'): capas,mota=5,30
    al=np.where(cv2.GaussianBlur(o.im[...,3],(0,0),1.3)>127,255,0).astype(np.uint8); m,lab,st,_=cv2.connectedComponentsWithStats(al)
    for i in range(1,m):
        if st[i,4]<(4000 if '_p' in nombre else 260): al[lab==i]=0
    ys,xs=np.where(al>0); x0,y0,x1,y1=xs.min(),ys.min(),xs.max()+1,ys.max()+1; im=np.dstack([o.im[...,:3],al])[y0:y1,x0:x1]; Image.fromarray(im).save(f'pz_{nombre}.png'); b=open(f'pz_{nombre}.png','rb').read()
    s=vtracer.Config(filter_speckle=mota,color_precision=7,layer_difference=capas,path_precision=0,optimize=0).convert_bytes(b); s=s if isinstance(s,str) else s.decode(); ps=[]
    for t in re.findall(r'<path ([^>]*)/>',s): ps.append([re.search(r'fill="([^"]*)"',t).group(1),re.search(r' ?d="([^"]*)"',t).group(1).strip()])
    sal[nombre]=dict(k=K,x=round(x0/K+o.c[0]-ox,2),y=round(y0/K+o.c[1]-oy,2),w=round((x1-x0)/K,2),h=round((y1-y0)/K,2),p=ps); print(nombre,sal[nombre]['w'],sal[nombre]['h'],len(ps),len(json.dumps(ps))//1024,'KB')
