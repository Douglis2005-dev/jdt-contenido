import numpy as np, cv2, vtracer, re, json
from PIL import Image
IM=cv2.imread('ref.png')[:,:,:3]
C={
 'leo':dict(caja=(85,50,310,262),piv=(176,240),quita=[[(146,212),(149,216),(153,224),(160,231),(172,239),(186,246),(200,252),(212,255),(222,257),(245,257),(245,330),(80,330),(80,245),(137,239),(141,228),(144,214)]],
  borra=[[(168,157),(176,150),(196,149),(209,157),(210,172),(196,178),(180,177),(169,166)],[(205,131),(223,138),(222,155),(205,151),(196,149),(199,135)],[(225,168),(232,162),(246,162),(255,174),(254,187),(243,192),(233,187),(230,186),(225,178)],[(230,162),(237,147),(251,148),(255,152),(256,167),(246,163)],[(183,196),(190,197),(236,211),(238,220),(225,224),(205,219),(187,208)]],blanco=[]),
 'dani':dict(caja=(395,60,600,280),piv=(474,258),quita=[[(441,224),(446,232),(451,243),(461,254),(474,264),(487,270),(500,273),(515,275),(545,272),(560,330),(395,330),(395,262),(432,251),(438,238),(440,228)]],
  borra=[[(465,170),(478,159),(498,161),(509,180),(506,187),(490,183),(469,183)],[(463,163),(470,150),(486,143),(505,144),(521,152),(519,166),(508,167),(490,161),(472,162)],[(525,186),(531,179),(543,179),(557,191),(557,202),(545,206),(537,202),(533,196),(526,196)],[(529,173),(536,159),(548,157),(558,164),(561,179),(550,174),(540,171)],[(482,208),(500,210),(518,216),(534,226),(531,232),(520,237),(500,232),(486,220)]],blanco=[]),
 'vale':dict(caja=(630,108,888,345),piv=(782,306),quita=[[(753,301),(759,302),(767,307),(781,311),(797,314),(808,316),(808,350),(700,350),(706,336),(722,326),(738,321),(750,324),(753,318)],[(857,350),(860,334),(872,328),(880,300),(886,288),(900,285),(900,350)]],
  borra=[[(752,240),(757,231),(775,221),(790,227),(798,243),(796,249),(775,250),(760,251),(752,247)],[(772,222),(769,216),(778,206),(792,204),(800,212),(797,223)],[(814,239),(817,228),(830,223),(841,227),(843,242),(834,243),(826,241),(821,243)],[(812,218),(816,203),(830,200),(842,210),(839,217),(828,214)],[(779,269),(790,267),(815,263),(834,265),(831,279),(827,291),(810,295),(794,287)]],blanco=[(698,132,826,234),(722,280,744,322)]),
 'nico':dict(caja=(945,70,1186,268),piv=(1064,250),quita=[[(1034,218),(1038,226),(1044,236),(1058,246),(1072,254),(1086,260),(1098,263),(1108,265),(1130,264),(1130,380),(940,380),(940,262),(1015,252),(1028,251),(1031,238),(1032,222)]],
  borra=[[(1052,167),(1062,156),(1078,152),(1092,159),(1097,176),(1088,182),(1070,181),(1058,174)],[(1055,156),(1062,143),(1075,137),(1095,139),(1108,151),(1113,163),(1098,159),(1085,153),(1068,153)],[(1112,183),(1114,173),(1121,168),(1131,167),(1142,177),(1143,191),(1133,197),(1124,193),(1119,188)],[(1066,200),(1075,201),(1100,206),(1125,216),(1121,225),(1106,231),(1088,225),(1073,214)]],blanco=[]),
}
K=4; sal={}
for n,q in C.items():
    x0,y0,x1,y1=q['caja']; a=IM[y0:y1,x0:x1].astype(np.float32); h,w=a.shape[:2]
    P=lambda pts:np.array([[(x-x0),(y-y0)] for x,y in pts],np.float32)
    hsv=cv2.cvtColor(a.astype(np.uint8),cv2.COLOR_BGR2HSV)
    b=np.zeros((h,w),np.uint8)
    for p in q['borra']: cv2.fillPoly(b,[np.round(P(p)).astype(int)],255)
    piel=(hsv[...,0]>5)&(hsv[...,0]<17)&(hsv[...,1]>85)&(hsv[...,1]<150)&(hsv[...,2]>228)&(b==0)
    yy,xx=np.mgrid[0:h,0:w]; X=lambda m:np.stack([np.ones(m.sum()),xx[m]/w,yy[m]/h,(xx[m]/w)**2,(yy[m]/h)**2,xx[m]*yy[m]/w/h],1)
    todo=np.ones((h,w),bool); rel=np.zeros_like(a)
    for ch in range(3): co,*_=np.linalg.lstsq(X(piel),a[...,ch][piel],rcond=None); rel[...,ch]=(X(todo)@co).reshape(h,w)
    med=np.median(a[piel],0); rel=np.clip(rel,med-10,med+8)
    A=cv2.resize(a,None,fx=K,fy=K,interpolation=cv2.INTER_CUBIC); R=cv2.resize(rel,None,fx=K,fy=K); B=np.zeros(A.shape[:2],np.uint8)
    for p in q['borra']: cv2.fillPoly(B,[np.round(P(p)*K).astype(int)],255,lineType=cv2.LINE_AA)
    B=cv2.GaussianBlur(B,(0,0),2)[...,None]/255.; A=A*(1-B)+R*B; A=np.clip(A,0,255).astype(np.uint8)
    # fondo blanco (por fuera y por los huecos del pelo)
    gris=A.min(2)>226; blanco=gris.astype(np.uint8)
    prot=np.zeros_like(blanco)
    for (bx0,by0,bx1,by1) in q['blanco']: prot[(by0-y0)*K:(by1-y0)*K,(bx0-x0)*K:(bx1-x0)*K]=1
    m,lab,st,_=cv2.connectedComponentsWithStats(blanco); al=np.full(A.shape[:2],255,np.uint8)
    for i in range(1,m):
        borde=st[i,0]==0 or st[i,1]==0 or st[i,0]+st[i,2]>=al.shape[1] or st[i,1]+st[i,3]>=al.shape[0]
        if st[i,4]>90 and (borde or not prot[lab==i].any()): al[lab==i]=0
    al[cv2.dilate((al==0).astype(np.uint8),np.ones((5,5)))>0]=0
    for p in q['quita']: cv2.fillPoly(al,[np.round(P(p)*K).astype(int)],0)
    # solo la pieza principal
    m,lab,st,_=cv2.connectedComponentsWithStats((al>0).astype(np.uint8)); g=1+np.argmax(st[1:,4]); al[lab!=g]=0
    A=cv2.bilateralFilter(A,9,28,5); al2=np.where(cv2.GaussianBlur(al,(0,0),1.6)>127,255,0).astype(np.uint8)
    out=np.dstack([cv2.cvtColor(A,cv2.COLOR_BGR2RGB),al2]); Image.fromarray(out).save(f'{n}.png')
    open(f'{n}.svg','w').write(vtracer.Config(filter_speckle=9,color_precision=7,layer_difference=9,path_precision=0,optimize=0).convert_bytes(open(f'{n}.png','rb').read()))
    s=open(f'{n}.svg').read(); px,py=q['piv']; ps=[]
    for t in re.findall(r'<path ([^>]*)/>',s):
        d=re.search(r' ?d="([^"]*)"',t).group(1).strip(); f=re.search(r'fill="([^"]*)"',t).group(1); tr=re.search(r'translate\(([-\d.]+),([-\d.]+)\)',t); ps.append([f,float(tr.group(1)) if tr else 0,float(tr.group(2)) if tr else 0,d])
    sal[n]=dict(k=K,x=x0-px,y=y0-py,p=ps); print(n,len(ps),len(json.dumps(ps))//1024,'KB')
json.dump(sal,open('cabezas.json','w'),separators=(',',':'))
