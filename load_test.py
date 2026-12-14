"""20 concurrent simulated calls against /simulate (stdlib only).
Usage: python3 server.py &  python3 load_test.py [base_url] [concurrency]"""
import concurrent.futures, json, sys, time, urllib.request
BASE = sys.argv[1] if len(sys.argv)>1 else "http://localhost:8080"
N = int(sys.argv[2]) if len(sys.argv)>2 else 20
def call(i):
    lat=[]
    for text in ["hello","results","LAB123"]:
        t0=time.time()
        req=urllib.request.Request(BASE+"/simulate",data=json.dumps(
            {"session_id":f"load-{i}","text":text}).encode(),
            headers={"Content-Type":"application/json","X-Caller-Id":f"load-{i}"})
        with urllib.request.urlopen(req,timeout=10) as r: json.load(r)
        lat.append((time.time()-t0)*1000)
    return lat
if __name__=="__main__":
    t0=time.time()
    with concurrent.futures.ThreadPoolExecutor(N) as ex:
        all_lat=[ms for r in ex.map(call,range(N)) for ms in r]
    all_lat.sort()
    print(f"{N} concurrent calls, {len(all_lat)} turns, wall {time.time()-t0:.2f}s, "
          f"p50 {all_lat[len(all_lat)//2]:.1f}ms p95 {all_lat[int(.95*len(all_lat))]:.1f}ms")
