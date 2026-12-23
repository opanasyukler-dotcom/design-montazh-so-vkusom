# crop.py video out t0 step n x0 y0 x1 y1 cols  — full-res crops with a 50 px grid
import sys, cv2, numpy as np
v,out=sys.argv[1],sys.argv[2]; t0,st=float(sys.argv[3]),float(sys.argv[4]); n=int(sys.argv[5]); x0,y0,x1,y1=map(int,sys.argv[6:10]); cols=int(sys.argv[10])
cap=cv2.VideoCapture(v); fps=cap.get(5); tiles=[]
for i in range(n):
    t=t0+st*i; cap.set(1,int(round(t*fps))); ok,f=cap.read()
    if not ok: break
    c=f[y0:y1,x0:x1].copy(); h,w=c.shape[:2]
    for x in range((x0//50+1)*50,x1,50): cv2.line(c,(x-x0,0),(x-x0,h),(0,255,255),1)
    for y in range((y0//50+1)*50,y1,50): cv2.line(c,(0,y-y0),(w,y-y0),(0,255,255),1)
    for x in range((x0//100+1)*100,x1,100): cv2.putText(c,str(x),(x-x0+2,12),0,0.4,(0,0,255),1)
    for y in range((y0//100+1)*100,y1,100): cv2.putText(c,str(y),(2,y-y0-2),0,0.4,(0,0,255),1)
    cv2.putText(c,f"{t:.1f}",(4,h-8),0,0.7,(255,0,255),2); tiles.append(c)
while len(tiles)%cols: tiles.append(np.zeros_like(tiles[0]))
cv2.imwrite(out,np.vstack([np.hstack(tiles[i:i+cols]) for i in range(0,len(tiles),cols)]))
