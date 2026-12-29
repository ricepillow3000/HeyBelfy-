import csv,math,re,sys
from collections import defaultdict
def score(r,m):
    ev=[(float(a),h,int(k)) for a,h,k in re.findall(r"([\d.]+)([~>=])(\d+)",r["path"])]
    seen={ev[0][2]}; n=0
    for a,h,k in ev[1:]:
        if a>m: break
        if k not in seen:
            seen.add(k); n+=h==">"
    return n,sum(float(h)<=m for h in r["hits"].split())
def ms(v):
    n=len(v);a=sum(v)/n;s=math.sqrt(sum((x-a)**2 for x in v)/(n-1));return a,1.96*s/math.sqrt(n)
rows=[r for p in sys.argv[1:] for r in csv.DictReader(open(p,encoding="utf-8"))]
rooms=lambda r:{"level 7":2,"level 8":3,"level 9":4}.get(r["home"],r["home"])
g=defaultdict(dict)
for r in rows: g[r["home"],r["seed"]][r["player"]]=r
prac={k:v for k,v in g.items() if k[0].startswith("level")}
print("homes",len(g),"practice",len(prac),"seeds",min(int(k[1]) for k in prac),max(int(k[1]) for k in prac),"whole",all(len({(r["start"],r["met"]) for r in v.values()})==1 for v in g.values()),"players",{len(v) for v in g.values()})
print("bodies",len({r["start"].split(" ",3)[3] for r in rows}))
for m in (10,37):
    for p in dict.fromkeys(r["player"] for r in rows):
        s=[score(v[p],m) for v in prac.values()]
        print(m,p,*("%.3f+-%.3f"%ms([x[i] for x in s]) for i in (0,1)),"none:%d"%sum(x[0]==0 for x in s))
    for name,ok in [("all",lambda k:1),*[(l,lambda k,l=l:k[0]==l) for l in dict.fromkeys(k[0] for k in g)]]:
        use=prac if name=="all" else {k:v for k,v in g.items() if ok(k)}
        d=[[a-b for a,b in zip(score(v["wall"],m),score(v["forward"],m))] for v in use.values()]
        a,e=ms([x[0] for x in d]);h,he=ms([x[1] for x in d])
        print(m,"gap",name,len(d),"%.3f (%.3f to %.3f)"%(a,a-e,a+e),"hits %.2f (%.2f to %.2f)"%(h,h-he,h+he))
