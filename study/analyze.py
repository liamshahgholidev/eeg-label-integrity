"""Read-only label-swap experiment; derived outputs only."""
from pathlib import Path
from hashlib import sha256
import csv,json,math
import mne,numpy as np,scipy
from scipy.signal import welch,periodogram
from scipy.integrate import trapezoid
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
BASE=Path(__file__).resolve().parent
DATA=BASE/"data"
OUT=BASE/"results"
OUT.mkdir(exist_ok=True)
MANIFEST=json.loads((BASE/"source-manifest.json").read_text())
mne.set_log_level("ERROR")
COLORS=["#007C91","#DA7854"]
def verify(name):
    p=DATA/name
    assert name in MANIFEST and sha256(p.read_bytes()).hexdigest()==MANIFEST[name]["sha256"],name
    return p
def events(name):
    with verify(name).open(newline="",encoding="utf-8-sig") as f:return list(csv.DictReader(f,delimiter="\t"))
def read(name,standardize=False):
    r=mne.io.read_raw_edf(verify(name),preload=False,verbose=False)
    if standardize:mne.datasets.eegbci.standardize(r)
    return r
def band(f,p):
    m=(f>=8)&(f<=13)
    return float(np.mean(trapezoid(p[:,m],f[m],axis=-1)))
def measure(raw,channels,start,stop,average="mean"):
    fs=float(raw.info["sfreq"]);i,j=round(start*fs),round(stop*fs)
    if len(set(channels))!=len(channels) or any(ch not in raw.ch_names for ch in channels) or j>raw.n_times:
        raise ValueError("missing channel or short recording")
    if any(ch in raw.info["bads"] for ch in channels):raise ValueError("marked bad channel in ROI")
    x=raw.get_data(picks=channels,start=i,stop=j)*1e6
    if not np.all(np.isfinite(x)) or np.any(np.ptp(x,axis=1)==0):raise ValueError("nonfinite/flat signal")
    f,p=welch(x,fs=fs,window="hann",nperseg=int(2*fs),noverlap=int(fs),detrend="constant",scaling="density",average=average,axis=-1)
    b=band(f,p)
    if not math.isfinite(b) or b<=0:raise ValueError("invalid band power")
    # Independent construction of mean Welch using periodograms of each segment.
    if average=="mean":
        n=int(2*fs); step=int(fs)
        seg=np.stack([x[:,k:k+n] for k in range(0,x.shape[1]-n+1,step)])
        f2,p2=periodogram(seg,fs=fs,window="hann",detrend="constant",scaling="density",axis=-1)
        np.testing.assert_allclose(f,f2);np.testing.assert_allclose(p,p2.mean(axis=0),rtol=1e-11,atol=1e-12)
        np.testing.assert_allclose(b,band(f2,p2.mean(axis=0)),rtol=1e-11)
    blocks=x[:,:int(fs)*(x.shape[1]//int(fs))].reshape(len(channels),-1,int(fs))
    qc={"max_abs_uv":float(np.max(np.abs(x))),"max_channel_peak_to_peak_uv":float(np.max(np.ptp(x,axis=-1))),
        "fraction_channel_seconds_p2p_gt_150uv":float((np.ptp(blocks,axis=-1)>150).mean()),
        "max_fraction_at_observed_min_or_max":float(max(np.max(np.mean(x==np.min(x,axis=-1,keepdims=True),axis=-1)),np.max(np.mean(x==np.max(x,axis=-1,keepdims=True),axis=-1)))),
        "finite":True,"duration_s":(j-i)/fs,"sampling_hz":fs,"channels":channels,
        "annotation_descriptions":sorted(set(raw.annotations.description.tolist()))}
    return b,f,p.mean(axis=0),qc,x
rows=[];spectra={};qc=[];failures=[];primary_rows=[]
def db(open_,closed):return float(10*np.log10(closed/open_))
def make_row(dataset,subject,open_,closed,alt,median):
    c=db(open_,closed); n=int(subject[-3:] if dataset=="EEGMMIDB" else subject[-2:])
    return {"dataset":dataset,"subject":subject,"open_alpha_uv2":open_,"closed_alpha_uv2":closed,
            "closed_open_ratio":closed/open_,"correct_db":c,"all_swapped_db":-c,
            "even_ids_swapped_db":-c if n%2==0 else c,
            "first60_db":alt,"median_welch_db":median}
def collect_qc(dataset,sub,condition,m):
    qc.append({"dataset":dataset,"subject":sub,"condition":condition,**m[3]})
def main():
    fixed=["O1","Oz","O2"]
    for n in range(1,11):
        sub=f"S{n:03}"
        try:
            r=[]
            for run in (1,2):
                rec=sub+f"R{run:02}"
                ev=events(rec+"-events.tsv")
                assert len(ev)==1 and ev[0]["value"]==f"BASE{run}T0" and float(ev[0]["onset"])==0, "source events mapping"
                raw=read(rec+".edf",True)
                assert "T0" in raw.annotations.description and raw.info["sfreq"]==160
                r.append(raw)
            o,c=[measure(x,fixed,5,55) for x in r]
            alt=[measure(x,fixed,0,60)[0] for x in r]
            med=[measure(x,fixed,5,55,average="median")[0] for x in r]
            row=make_row("EEGMMIDB",sub,o[0],c[0],db(*alt),db(*med));rows.append(row);primary_rows.append(row)
            spectra[sub]=(o,c)
            collect_qc("EEGMMIDB",sub,"open",o);collect_qc("EEGMMIDB",sub,"closed",c)
        except (ValueError,AssertionError,OSError,KeyError) as e:failures.append({"dataset":"EEGMMIDB","subject":sub,"reason":str(e)})
    for n in (1,2):
        sub=f"foodcat-sub-{n:02}"
        try:
            ev=events(sub+"-events.tsv"); raw=read(sub+".edf")
            ms=[]
            for cond in ("rest_eyesopen","rest_eyesclosed"):
                er=[r for r in ev if r["trial_type"]==cond]
                assert len(er)==1 and float(er[0]["duration"])==30
                a=float(er[0]["onset"])
                # Validate additive source EDF annotations where labels are available.
                match=[(float(t),float(d),str(label)) for t,d,label in zip(raw.annotations.onset,raw.annotations.duration,raw.annotations.description)
                       if str(label).replace("_","/").replace(" ","").lower() in (cond.replace("_","/"),)]
                assert len(match)==1 and abs(match[0][0]-a)<1/raw.info["sfreq"] and abs(match[0][1]-30)<1/raw.info["sfreq"], "annotation/event boundary mismatch"
                ms.append(measure(raw,["O1","O2"],a+5,a+25))
            o,c=ms;rows.append(make_row("ds008940",sub,o[0],c[0],None,None));spectra[sub]=(o,c)
            collect_qc("ds008940",sub,"open",o);collect_qc("ds008940",sub,"closed",c)
        except (ValueError,AssertionError,OSError,KeyError) as e:failures.append({"dataset":"ds008940","subject":sub,"reason":str(e)})
    if not primary_rows:raise RuntimeError("no primary recordings")
    with (OUT/"alpha-pairs.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    (OUT/"qc.json").write_text(json.dumps(qc,indent=2)+"\n")
    (OUT/"excluded.json").write_text(json.dumps(failures,indent=2)+"\n")
    def stats(rs):
        c=np.array([r["correct_db"] for r in rs]);a=np.array([r["all_swapped_db"] for r in rs]);h=np.array([r["even_ids_swapped_db"] for r in rs])
        assert np.array_equal(c,-a)
        return {"n":len(rs),"closed_higher":int(sum(c>0)),"open_higher":int(sum(c<0)),"equal":int(sum(c==0)),
                "median_correct_db":float(np.median(c)),"median_correct_ratio_geometric_median":float(10**(np.median(c)/10)),
                "median_all_swapped_db":float(np.median(a)),"median_swapped_ratio":float(10**(np.median(a)/10)),
                "median_even_swapped_db":float(np.median(h)),"mean_correct_db":float(c.mean()),"mean_even_swapped_db":float(h.mean()),
                "first60_sign_agreement":int(sum(np.sign(r["correct_db"])==np.sign(r["first60_db"]) for r in rs if r["first60_db"] is not None)) if all(r["first60_db"] is not None for r in rs) else None,
                "median_welch_sign_agreement":int(sum(np.sign(r["correct_db"])==np.sign(r["median_welch_db"]) for r in rs if r["median_welch_db"] is not None)) if all(r["median_welch_db"] is not None for r in rs) else None}
    summary={"primary":stats(primary_rows),"secondary":stats([r for r in rows if r["dataset"]=="ds008940"]) if any(r["dataset"]=="ds008940" for r in rows) else None,
             "versions":{"mne":mne.__version__,"numpy":np.__version__,"scipy":scipy.__version__},
             "exclusions":failures,"max_abs_uv":max(q["max_abs_uv"] for q in qc),"max_fraction_gt150uv":max(q["fraction_channel_seconds_p2p_gt_150uv"] for q in qc)}
    (OUT/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    # Figure 1: actual contrast and deliberately swapped contrast.
    plt.rcParams.update({"font.size":11,"axes.spines.top":False,"axes.spines.right":False,"font.family":"DejaVu Sans"})
    fig,ax=plt.subplots(figsize=(10,6.3),layout="constrained")
    ids=[r["subject"] for r in primary_rows]; x=np.arange(len(ids))
    c=np.array([r["correct_db"] for r in primary_rows])
    ax.bar(x-.19,c,.36,label="Original labels",color=COLORS[0]);ax.bar(x+.19,-c,.36,label="Deliberate swap",color=COLORS[1])
    ax.axhline(0,color="#233044",lw=1)
    ax.set_xticks(x,ids);ax.set_ylabel("Closed / open alpha power (dB)")
    ax.set_title("Same signals, opposite scientific contrast",loc="left",weight="bold",fontsize=16)
    ax.legend(frameon=False,loc="upper right");ax.grid(axis="y",alpha=.2);ax.set_axisbelow(True)
    ax.set_xlabel("EEGMMIDB • O1/Oz/O2 • 8–13 Hz • 5–55 s\nPositive = higher power with eyes closed",fontsize=10,labelpad=10)
    fig.savefig(OUT/"01_label_swap.png",dpi=170,bbox_inches="tight");plt.close(fig)
    fig,axes=plt.subplots(2,5,figsize=(15,7.4),layout="constrained",sharex=True)
    for ax,sub in zip(axes.ravel(),[f"S{n:03}" for n in range(1,11)]):
        ax.set_title(sub,loc="left",weight="bold")
        if sub not in spectra:ax.text(.5,.5,"Unavailable",ha="center",transform=ax.transAxes);continue
        for k,m in enumerate(spectra[sub]):ax.semilogy(m[1],m[2],color=COLORS[k],label=["Eyes open","Eyes closed"][k],lw=1.5)
        ax.axvspan(8,13,color="#F0C85B",alpha=.24);ax.set_xlim(2,30);ax.grid(alpha=.18)
    fig.suptitle("Occipital spectra • every selected participant",fontsize=18,weight="bold")
    fig.supxlabel("Frequency (Hz)");fig.supylabel("Mean PSD (µV²/Hz) · individual vertical scales")
    handles,labels=axes.ravel()[0].get_legend_handles_labels();fig.legend(handles,labels,loc="outside upper right",frameon=False)
    fig.savefig(OUT/"02_all_spectra.png",dpi=150,bbox_inches="tight");plt.close(fig)
    fig,axs=plt.subplots(2,1,figsize=(11,6),sharex=True,layout="constrained")
    if "S001" in spectra:
        for i,m in enumerate(spectra["S001"]):
            fs=m[3]["sampling_hz"]; n=int(3*fs);x=m[4][0,:n]
            axs[i].plot(np.arange(n)/fs+5,x,color=COLORS[i],lw=.9);axs[i].set_title(["Source: eyes open (R01)","Source: eyes closed (R02)"][i],loc="left",weight="bold")
            axs[i].set_ylabel("O1 (µV)");axs[i].grid(alpha=.2)
        a=max(abs(ax.get_ylim()[0]) for ax in axs);a=max(a,*[abs(ax.get_ylim()[1]) for ax in axs])
        for ax in axs:ax.set_ylim(-a,a)
        axs[1].set_xlabel("Time in recording (s)");fig.suptitle("S001: unchanged raw signal excerpts",fontsize=16,weight="bold")
        fig.savefig(OUT/"03_raw_excerpts.png",dpi=150,bbox_inches="tight")
    plt.close(fig)
    # Explicit scenario comparison. All summaries are descriptive.
    fig,ax=plt.subplots(figsize=(10,5),layout="constrained")
    ps=summary["primary"]
    labels=["Original labels","5 of 10 swapped\n(even IDs)","All 10 swapped"]
    med=[ps["median_correct_db"],ps["median_even_swapped_db"],ps["median_all_swapped_db"]]
    mean=[ps["mean_correct_db"],ps["mean_even_swapped_db"],-ps["mean_correct_db"]]
    x=np.arange(3)
    b1=ax.bar(x-.18,med,.36,color=COLORS[0],label="Median dB")
    b2=ax.bar(x+.18,mean,.36,color=COLORS[1],label="Mean dB")
    ax.bar_label(b1,fmt="%.2f",padding=3);ax.bar_label(b2,fmt="%.2f",padding=3)
    ax.axhline(0,color="#243044",lw=1);ax.set_xticks(x,labels)
    ax.set_ylim(-11,11);ax.set_ylabel("Closed / open alpha power contrast (dB)")
    ax.set_title("A partial label swap can obscure the group pattern",loc="left",weight="bold",fontsize=15)
    ax.set_xlabel("Deliberate scenarios only • n=10 paired recordings • not measured error prevalence")
    ax.legend(frameon=False);ax.grid(axis="y",alpha=.18);ax.set_axisbelow(True)
    fig.savefig(OUT/"04_partial_swap.png",dpi=170,bbox_inches="tight");plt.close(fig)
    # Verify every source byte remains identical after measurement.
    for n in MANIFEST:verify(n)
    print(json.dumps(summary,indent=2))
    for r in rows: print(r["subject"],round(r["closed_open_ratio"],3),round(r["correct_db"],3),r["first60_db"],r["median_welch_db"])
if __name__=="__main__":main()
