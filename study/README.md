# EEG condition-label integrity: a reproducible demonstration
30 December 2026 — exploratory research-engineering study, not a clinical tool or formal scientific publication.

**Question.** How does a deliberately wrong EEG eyes-open/eyes-closed label change the interpretation of a real alpha-power comparison? This follows the earlier, separately tested file-pairing audit. We do not infer natural error prevalence or claim a new alpha biomarker.

## Result
The fixed primary cohort (first 10 subjects of EEGMMIDB; 20 EDF runs) had higher occipital 8–13 Hz power during the source-labeled closed condition in all 10 pairs. On the dB scale, the median paired contrast was +8.75 dB (7.50× as the back-transformed median log ratio). The mean contrast was +7.70 dB.

| Deliberate analysis-side scenario | Median contrast (dB) | Mean contrast (dB) |
| -- | --: | --: |
| Original labels | +8.75 | +7.70 |
| Swap even IDs (5 of 10) | +0.51 | −0.85 |
| Swap every pair | −8.75 | −7.70 |

A full swap reverses the log-ratio algebraically, not by discovering a new effect. The partial swap illustrates how a mixed assignment could obscure the group result; five swapped labels is an invented demonstration, **not observed prevalence**. The source signal files remain unchanged.

The two existing ds008940 participants form a separate illustration with a different EEG system and time window. Closed/open ratios were 11.36 and 1.74 (10.56 and 2.40 dB). Both source-labeled contrasts were positive. Do not pool these with the primary cohort. In total we downloaded or reused 22 EDF files and 22 event tables; no exclusions in the fixed primary and secondary descriptive analyses.

## Method
See PROTOCOL.md (selection and main method fixed before computation). EEGMMIDB: O1, Oz, O2; 5–55 s per run; Welch 2 s Hann windows with 50% overlap, constant detrend, mean segments; integrate PSD 8–13 Hz using trapezoidal integration, average across ROI channels. 10 log10(closed/open) is the paired contrast. Medians computed on the log scale, then transformed. An independently constructed mean of individual periodograms matched the Welch estimate (all mean windows checked). The source SHA-256 manifest was checked before reading and after analysis. Event labels agree with the pinned BIDS companions (generic T0 in EDF for the first dataset); in ds008940 the source EDF annotations also agree with the rest event onset and duration.

Both pre-specified sensitivity checks (0–60 s and median Welch over 5–55 s) preserved the direction for all ten primary pairs. This does not establish physiological causality or remove artifacts.

## Quality and limitations
Raw traces and spectra were inspected. Several EEGMMIDB channels have high-amplitude excursions (>150 µV peak-to-peak in many channel-seconds). Consumer EEG ds008940 has a large DC baseline (~4 mV in the inspected channels), which constant detrending removes from PSD estimates; this does not validate signal quality. No participant was excluded from the primary descriptive analysis on the basis of the observed effect.

A separately labeled *post-hoc* sensitivity analysis band-passes 1–40 Hz with a zero-phase Butterworth filter, divides each interval into nonoverlapping 2-s segments, jointly retains the same time-index segments in both conditions if all ROI channel peak-to-peak values are ≤150 or ≤300 µV, and requires at least half of the paired windows to remain. At 150 µV, 4/10 EEGMMIDB pairs were evaluable (4 positive, median +3.77 dB); at 300 µV, 7/10 were evaluable (7 positive, +4.40 dB). Both secondary pairs were evaluable at both thresholds and positive (median +6.14 dB). These amplitude gates are exploratory, not validated artifact criteria: genuine large-amplitude alpha can be rejected, and filtering can change the data. They make clear that magnitude and eligible sample depend on QC choices. This is **not an artifact-clean neural estimate**. The result supports a descriptive label-sensitivity example, not a physiological effect-size claim. The primary selected cohort was numbered rather than randomized; fixed run order, artifacts, state and recording context may confound interpretation. No p-value or confidence interval is meaningful for this engineering demonstration as presented. A true label error is not established from alpha power alone; trusted source identity/annotations are necessary.

## Files
- results/alpha-pairs.csv: raw band-power outcomes and contrasts per participant.
- results/summary.json: group summaries and software versions.
- results/qc.json: ranges and signal-quality flags; excluded.json: exclusions.
- results/posthoc_sensitivity.csv: thresholds, retained-window count and outcomes.
- results/01_label_swap.png: per-participant original versus deliberately swapped contrast.
- results/02_all_spectra.png: each primary participant with 8–13 Hz highlighted (individual vertical scales).
- results/03_raw_excerpts.png: S001 raw O1 excerpt, equal vertical scales.
- results/04_partial_swap.png: changes in group median and mean.
- source-manifest.json: source URL, byte SHA-256, size. Source data are not bundled.

## Reproduce (Python 3.12 tested, Linux)
```
python -m venv .venv
# Linux/macOS:
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python fetch.py
.venv/bin/python analyze.py
.venv/bin/python sensitivity.py
# On Windows PowerShell use .\.venv\Scripts\python.exe instead of .venv/bin/python.
```
Run with the created environment's Python. fetch.py checks known hash values;
if working from an earlier local copy, it may reuse those data only after checking
their hashes. The first download is roughly 30 MB. If a source changes or is
unavailable, do not silently substitute a different data set. Tested on Linux;
this standalone study has not been run on Windows.

## Sources and acknowledgment
- Schalk, G. (2009). EEG Motor Movement/Imagery Dataset version 1.0.0. PhysioNet. DOI [10.13026/C28G6P](https://doi.org/10.13026/C28G6P). ODC Attribution 1.0. [Protocol](https://physionet.org/content/eegmmidb/1.0.0/). BCI2000 acquisition. OpenNeuro ds004362 converted event-table snapshot (CC0), pinned commit b06b87a95a0c02739f9b5effd955e513f745551d, DOI [10.18112/openneuro.ds004362.v1.0.0](https://doi.org/10.18112/openneuro.ds004362.v1.0.0). Same underlying recordings, not an independent study.
- Pohlmann, A., Noroña, S., Vélez, M. Dietary identity and the neural categorization of food images: an open EEG dataset with Food-pics stimuli. OpenNeuro ds008940 (CC0); DOI [10.18112/openneuro.ds008940.v1.0.0](https://doi.org/10.18112/openneuro.ds008940.v1.0.0). Pinned commit 92c77796322d32a61a5048a9a2511959f13c17a5; raw EDF hashes additionally verified against git-annex content keys.
- The greater posterior alpha power in eyes-closed rest is an established observation, e.g. [Reactivity of hemodynamic responses and functional connectivity to different states of alpha synchrony](https://pmc.ncbi.nlm.nih.gov/articles/PMC3059127/). This experiment illustrates the downstream effects of label assignment, not discovery of that physiological observation.

## Contribution decision
Do not build a larger platform or claim a novel detection algorithm. The next useful action is to ask the MNE/BIDS community whether a compact cross-source file-pairing / downstream-sensitivity example would be helpful, with these reproducible numbers and limitations. Existing DataLad/git-annex content hashing already supports versioned file identity.
