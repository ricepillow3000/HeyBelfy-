import json, math, numpy as np
f=np.load("trip.npz"); L=f["log"]; a=json.loads(f["about"].item()); h=a["home"]; R=h["radius"]; W,H=h["size"]
def ray(x,y,t):
    dx,dy=math.cos(t),math.sin(t); best=min((W-x)/dx if dx>0 else -x/dx,(H-y)/dy if dy>0 else -y/dy)
    for b in h["boxes"]:
        t1,t2=sorted(((b[0]-x)/dx,(b[2]-x)/dx)); u1,u2=sorted(((b[1]-y)/dy,(b[3]-y)/dy)); lo,hi=max(t1,u1),min(t2,u2)
        if lo<=hi and hi>0: best=min(best,max(lo,0))
    return best
half=math.radians(a["half_deg"]); inside=near=0; seen=0
for t in range(1,len(L),4):
    x,y,w=L[t-1,:3]; see=L[t,5]
    if see>=a["max_m"]-1e-6: continue
    d=[ray(x,y,w+q)-R for q in np.linspace(-half,half,21)]; seen+=1
    near+= min(d)-0.08<=see<=max(d)+0.08
print("laser readings that fit the walls in her view, within 8 cm:",near,"of",seen)
print("minutes",(len(L)-1)*a["tick_s"]/60,"top speed",round(max(np.hypot(*np.diff(L[:,:2],axis=0).T))/a["tick_s"]*100,1),"hard hits",int(L[:,4].sum()))
