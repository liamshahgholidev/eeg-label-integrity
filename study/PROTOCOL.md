# Final experiment: downstream effect of a deliberate EO/EC label swap
Fixed before computing alpha outcomes (30 Dec 2026).

Primary cohort: EEGMMIDB v1.0.0, first ten numbered subjects S001–S010,
runs 01 (eyes open) and 02 (eyes closed). Include all available pairs, no
replacement based on effect. Verify each run against source filenames and
pinned ds004362 event-table code (BASE1T0 or BASE2T0). Record missing or
invalid pairs without silent substitution. Use O1, Oz, O2 after standardizing
EEGBCI names, 5–55 seconds in each run, Welch 2-second Hann (50% overlap,
constant detrend, mean segments), integrate 8–13 Hz with trapezoidal rule,
mean across the three channels, units microvolt squared. Report closed/open
ratio and 10 log10 ratio in dB per subject, median dB (and transform to ratio).
Sensitivity: first 60 s and median Welch (same primary time window);
report all subject outcomes, no inferential population statistics.

Secondary illustration (do not pool): the two already retrieved subjects of
OpenNeuro ds008940, eyes-open/closed intervals from source events, use common
available O1/O2 channels, 5 s margin each side of each 30-second interval
(20 s analyzed). Same PSD method; if channels or sample-rate incompatible
report unavailable rather than substitute. This dataset is different hardware
and protocol.

Swap only analysis-side condition labels. Leave all bytes untouched; correct
contrast C = 10 log10(Pclosed/Popen), swapped C' = -C by construction. Also
show fixed half-cohort swap (even-numbered IDs) as a sensitivity scenario, not
a model of real error prevalence. No claim that a natural swap occurred or
that alpha proves eye condition. No artifact removal, no clinical conclusions.
Source annotations, clipping, flatness, nonfinite samples, ranges and raw
trace/power spectra inspected; record limitations. Analysis is exploratory
and not a new discovery of alpha reactivity.
