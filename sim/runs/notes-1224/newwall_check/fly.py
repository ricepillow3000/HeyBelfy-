import csv,ctypes,os,sys,time,tempfile
k=ctypes.windll.kernel32
print("idle",k.SetPriorityClass(ctypes.c_void_p(-1),0x40),flush=True)
os.environ["OPENBLAS_NUM_THREADS"]="1"
R="C:/Users/john4/Claude/Projects/HeyBelfy-newwall-check/sim/runs/sim_to_real"
sys.path.insert(0,R)
import cross_house as X
X.PRACTICE=range(45600,45900)
out,first,secs=sys.argv[1],int(sys.argv[2]),float(sys.argv[3])
new=not os.path.exists(out)
with tempfile.TemporaryDirectory() as d, open(out,"a",newline="",encoding="utf-8") as f:
    w=csv.writer(f)
    if new: w.writerow([*X.Trip._fields,"rooms"])
    t0=None
    for seed in range(first,45900):
        lv=7+seed%3; n=len(X.practice(seed,lv).rooms)
        for t in X.one_home((seed,lv,("still","random","forward","wall"),("today",),37,d)): w.writerow([*t,n])
        f.flush()
        t0=t0 or time.time()
        if time.time()-t0>secs: break
    print("last",seed,round(time.time()-t0),"s",flush=True)
