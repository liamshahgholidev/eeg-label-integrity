# EEG Label Integrity

A reproducible research-engineering example of why EEG recording–event pairing matters.
**An exploratory demonstration, not a discovered labeling error, clinical tool, or new alpha biomarker.**

## What happens if only the labels change?

![Group alpha contrast under deliberate label swaps](study/results/04_partial_swap.png)

For the first ten numbered EEGMMIDB participants (20 baseline recordings), occipital alpha power (8–13 Hz, O1/Oz/O2) was higher in the source-labeled eyes-closed condition in all ten pairs. Two additional participants in OpenNeuro ds008940 were examined separately, not pooled. Deliberate label swaps do not alter any input EEG bytes.

| Assignment scenario | Median paired closed/open contrast | Mean paired contrast |
| --- | ---: | ---: |
| Original labels | +8.75 dB | +7.70 dB |
| Five even-numbered IDs swapped | +0.51 dB | −0.85 dB |
| All ten swapped | −8.75 dB | −7.70 dB |

A complete swap reverses the ratio by construction; the partial swap illustrates how incompatible labels could obscure an otherwise clear group pattern. These are hypothetical errors, not measured prevalence. Raw-signal quality and post-hoc amplitude-gating choices affect eligible samples and magnitude; see the report for detailed limits.

## Inspect results

- [Final experiment: methods, results, limitations and sources](study/README.md)
- [Per-participant results (CSV)](study/results/alpha-pairs.csv)
- [All primary participants' spectra](study/results/02_all_spectra.png)
- [Individual label-swap comparison](study/results/01_label_swap.png)
- [Raw example](study/results/03_raw_excerpts.png)
- [Signal quality summary](study/results/qc.json) and [sensitivity checks](study/results/posthoc_sensitivity.csv)
- [Pinned source hashes](study/source-manifest.json)
- [Experiment code](study/analyze.py) and [pre-computation protocol](study/PROTOCOL.md)

## The companion audit prototype (v0.2)

The independent [EEG Integrity Checker](checker/README.md) compares declared metadata against EDF recordings, reports line-frequency evidence, and checks input file hashes against an explicitly selected trusted manifest. Without a known mapping it abstains from certifying pairing. The controlled benchmark used eight records from two studies and 40 expected scenarios (40 matching expectations). Seven of eight deliberately crossed event tables were not flagged as suspect by its basic timing check. That result is about this prototype, **not** a comparison with or a bug report against BIDS Validator or MNE-BIDS.

- [Validation method and limitations](checker/docs/VALIDATION.md)
- [Validation outcome matrix](checker/examples/validation-results.json)
- [Prior art and scope](checker/docs/PRIOR-ART.md)

## Reproduce

Python 3.12 used for this study. Install dependencies with the environment's Python.

```bash
cd study
python -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python fetch.py
.venv/bin/python analyze.py
.venv/bin/python sensitivity.py
```

On Windows PowerShell substitute `.\.venv\Scripts\python.exe` for `.venv/bin/python`.

The original v0.1 audit was tested on Windows and Linux; v0.2 and the final demonstration were tested on Linux. To reproduce the separate audit tests, see the [checker guide](checker/README.md).

## Attribution and scope

The raw recordings and event tables are **not** redistributed. Download scripts retrieve public data and verify pinned hashes. Source datasets and attribution are documented in the study and checker reports. The code and analysis were developed with AI assistance; the numerical results derive from executed analyses of the referenced data. Existing systems such as DataLad/git-annex already address content identity: this project shares a focused reproducible educational example and welcomes constructive feedback, not a novelty claim.
