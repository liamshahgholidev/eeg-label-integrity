"""Post-hoc robustness check, not validated artifact rejection or a primary analysis."""
import json,csv
import numpy as np
from scipy.signal import butter,sosfiltfilt,periodogram
from analyze import BASE,OUT,read,events,measure,band,db
from scipy.integrate import trapezoid
def paired(runs,windows,channels):
    data=[]
    for r,(lo,hi) in zip(runs,windows):
        fs=r.info["sfreq"];x=r.get_data(picks=channels,start=round(lo*fs),stop=round(hi*fs))*1e6
        # A common broad bandpass for an exploratory transient amplitude check.
        x=sosfiltfilt(butter(4,[1,40],btype="bandpass",fs=fs,output="sos"),x,axis=-1)
        seg=np.stack(np.split(x,x.shape[-1]//int(2*fs),axis=-1))
        f,p=periodogram(seg,fs=fs,window="hann",detrend="constant",scaling="density",axis=-1)
        data.append((seg,f,p))
    rows=[]
    num=len(data[0][0])
    for threshold in [150,300]:
        # Same time-index windows in both conditions; joint exclusion.
        sel=np.logical_and(*[np.max(np.ptp(s,axis=-1),axis=-1)<=threshold for s,f,p in data])
        kept=int(sel.sum())
        sufficient=kept>=num//2
        power=[band(f,p[sel].mean(axis=0)) for s,f,p in data] if sufficient else None
        rows.append({"threshold_uv":threshold,"retained_pairs":kept,"available_pairs":num,
                     "contrast_db":db(*power) if sufficient else None,"status":"evaluated" if sufficient else "insufficient retained windows"})
    return rows
def main():
    out=[]
    for n in range(1,11):
        s=f"S{n:03}";r=[read(s+f"R{i:02}.edf",True) for i in (1,2)]
        for row in paired(r,[(5,55),(5,55)],["O1","Oz","O2"]):out.append({"dataset":"EEGMMIDB","subject":s,**row})
    for i in (1,2):
        s=f"foodcat-sub-{i:02}";r=read(s+".edf")
        for row in paired([r,r],[(5,25),(35,55)],["O1","O2"]):out.append({"dataset":"ds008940","subject":s,**row})
    with (OUT/"posthoc_sensitivity.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
    for ds in ("EEGMMIDB","ds008940"):
        for t in (150,300):
            q=[r for r in out if r["dataset"]==ds and r["threshold_uv"]==t and r["contrast_db"] is not None]
            print(ds,t,"evaluable",len(q),"positive",sum(r["contrast_db"]>0 for r in q),"median",np.median([r["contrast_db"] for r in q]) if q else None)
if __name__=="__main__":main()
