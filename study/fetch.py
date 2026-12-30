"""Fetch small public fixed-cohort dataset. Re-run with manifest to verify bytes."""
from pathlib import Path
from hashlib import sha256
import concurrent.futures,json,re,time,urllib.request
BASE=Path(__file__).resolve().parent
DATA=BASE/"data"
MANIFEST=BASE/"source-manifest.json"
PREV=BASE.parent/"checker"/"examples"/"data"
PIN="b06b87a95a0c02739f9b5effd955e513f745551d"
FOOD_PIN="92c77796322d32a61a5048a9a2511959f13c17a5"
def get(url):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"EEG-label-experiment/1.0"}),timeout=35) as r:
                data=r.read(15_000_001)
            if len(data)>15_000_000: raise ValueError("over size limit")
            return data
        except OSError:
            if attempt==2: raise
            time.sleep(1+attempt)
def fetch(spec):
    name,url,old,digest=spec
    path=DATA/name
    data=path.read_bytes() if path.exists() else old.read_bytes() if old and old.exists() else get(url)
    actual=sha256(data).hexdigest()
    if digest and actual!=digest: raise ValueError("Hash mismatch: "+name)
    if not path.exists(): path.write_bytes(data)
    return name,{"url":url,"sha256":actual,"size_bytes":len(data)}
def main():
    DATA.mkdir(exist_ok=True)
    known=json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
    specs=[]
    for n in range(1,11):
        for run in (1,2):
            s=f"{n:03}"; rec=f"S{s}R{run:02}"
            specs += [(rec+".edf",f"https://physionet.org/files/eegmmidb/1.0.0/S{s}/{rec}.edf",PREV/(rec+".edf"),None),
                      (rec+"-events.tsv",f"https://raw.githubusercontent.com/OpenNeuroDatasets/ds004362/{PIN}/sub-{s}/eeg/sub-{s}_task-motion_run-{run}_events.tsv",PREV/(rec+"-events.tsv"),None)]
    for n in (1,2):
        s=f"{n:02}"; rec=f"foodcat-sub-{s}"; rel=f"sub-{s}/eeg/sub-{s}_task-foodcat"
        ptr=f"https://raw.githubusercontent.com/OpenNeuroDatasets/ds008940/{FOOD_PIN}/{rel}_eeg.edf"
        if rec+".edf" in known:
            expected=known[rec+".edf"]["sha256"]
        else:
            expected=re.search(r"SHA256E-s\d+--([0-9a-f]{64})",get(ptr).decode())[1]
        specs += [(rec+".edf",f"https://s3.amazonaws.com/openneuro.org/ds008940/{rel}_eeg.edf",PREV/(rec+".edf"),expected),
                  (rec+"-events.tsv",f"https://raw.githubusercontent.com/OpenNeuroDatasets/ds008940/{FOOD_PIN}/{rel}_events.tsv",PREV/(rec+"-events.tsv"),None)]
    specs=[(name,url,old,known.get(name,{}).get("sha256",digest)) for name,url,old,digest in specs]
    result=dict(known); failures={}
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        jobs={pool.submit(fetch,s):s[0] for s in specs}
        for f in concurrent.futures.as_completed(jobs):
            try:
                name,info=f.result();result[name]=info; print(name,flush=True)
            except Exception as e:
                failures[jobs[f]]=str(e);print("FAILED",jobs[f],str(e),flush=True)
    MANIFEST.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    (BASE/"download-failures.json").write_text(json.dumps(failures,indent=2)+"\n")
    print("Completed",len(result),"files; failures",len(failures))
if __name__=="__main__":main()
