# EEG Integrity Checker · v0.2

**A read-only research-engineering prototype** for investigating whether metadata
claims agree with the recording and with independent metadata. It reports evidence
instead of silently changing the data. No clinical claims, no AI model, no diagnosis.

## New in v0.2: expected file pairing

Run the optional benchmark after installation:

```powershell
.\.venv\Scripts\python.exe examples/fetch_validation.py
.\.venv\Scripts\python.exe examples/validate_pairing.py
.\.venv\Scripts\python.exe -m eeg_integrity examples/data/S001R02.edf --reference examples/data/S001R02-reference.json --events examples/data/S001R02-events.tsv --manifest examples/validation-manifest.json --record-id S001R02
```

Without a manifest, pairing is `unverified`. With a user-trusted expected
manifest, `match` means bytes agree, `mismatch` means a supplied expected
file differs, and `unverified` means an expected component is missing or an
untracked reference/event companion is supplied. A supplied claim-sidecar
is not certified unless listed in the manifest. See the [feasibility study](docs/VALIDATION.md):
8 records, 2 datasets, 40 deliberate cases, 40 expected outcomes. These are not
clinical or field performance metrics.

## Why this exists

The MNE-BIDS [EEG conversion example](https://github.com/mne-tools/mne-bids/blob/main/examples/convert_eeg_to_bids.py)
describes two minutes of eyes-closed rest, and sets `raw.info["line_freq"] = 50`.
The original PhysioNet protocol describes nominal one-minute baselines; the same
record translated into BIDS has a [60 Hz, 61 s sidecar](https://raw.githubusercontent.com/OpenNeuroDatasets/ds004362/main/sub-001/eeg/sub-001_task-motion_run-2_eeg.json).
A plausible metadata value need not be correct just because it passes a schema
check. We use the discrepancy as a reproducible case study, not proof of a defect
in MNE-BIDS itself or a claim that this class of checks is novel.

## Run on Windows (PowerShell) or Linux/macOS

Requires Python 3.10+ (tested on Python 3.12.16). Open a terminal in this folder.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe examples/fetch_example.py
.\.venv\Scripts\python.exe -m eeg_integrity examples/data/S001R02.edf --sidecar examples/tutorial-claims.json --reference examples/data/openneuro-run2.json --events examples/data/openneuro-run2-events.tsv --json-out examples/audit-report.json
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe examples/plot_evidence.py
```

On Linux/macOS substitute `.venv/bin/python` for the Windows executable.
The first download retrieves ~2.5 MB: two EEG recordings and three metadata files,
checked against preserved SHA-256 digests. If a source changes, the helper stops
instead of accepting different data. The raw files are not redistributed in this ZIP.

## What it checks

- EDF sampling frequency, recording length and typed channel counts vs a provided JSON.
- Declared metadata vs a second independently sourced sidecar.
- 50 and 60 Hz narrow peaks across EEG channels: match, suspect, ambiguous or
  inconclusive. It does not modify signal or metadata or automatically filter.
- MNE annotation extents and optional BIDS event TSV bounds; missing durations are
  reported as unknown, not fabricated. A negative onset is allowed by BIDS and noted.
- File hashes, tool versions, methods, and limitations are captured in JSON.

The CLI accepts a single EDF file. No metadata is guessed if the sidecar is absent.
This is not a replacement for the BIDS validator. Exit 0 means an audit completed,
not that its data passed. Exit 2 means execution failed.

## First observed result

On subject S001, R01 (eyes open) and R02 (eyes closed), both EDF files contain
9,760 samples per channel at 160 Hz, i.e. **61 seconds**, and 64 EEG channels.
Both OpenNeuro sidecars declare 60 Hz and 61 s.

| Source / run | 50 Hz median prominence | 60 Hz median prominence | Channels supporting 60 Hz (≥6 dB) |
|---|---:|---:|---:|
| S001 R01 | +1.175 dB | +8.003 dB | 41/64 (64.06%) |
| S001 R02 | −0.322 dB | +7.205 dB | 42/64 (65.62%) |

The spectral evidence favors 60 Hz for these two recordings; it does **not** establish
which hardware generated the signal. The R02 audit flags the tutorial-derived
50 Hz and 120 s declarations, while agreement with the reference metadata and
the raw recording is visible, not assumed. The two recordings are from one person,
not independent participants or a validated general-purpose detector.
The metadata file `examples/tutorial-claims.json` is explicitly constructed from
the tutorial text/code and dataset documentation; it is **not** an original
sidecar published by MNE-BIDS.

![Measured PSD for the two real recordings](examples/line-frequency-evidence.png)

## Sources / provenance

- Schalk, G. (2009). *EEG Motor Movement/Imagery Dataset* v1.0.0.
  [PhysioNet DOI:10.13026/C28G6P](https://doi.org/10.13026/C28G6P)
  (ODC Attribution 1.0). Signal acquisition: BCI2000.
- [OpenNeuro ds004362](https://openneuro.org/datasets/ds004362),
  [DOI 10.18112/openneuro.ds004362.v1.0.0](https://doi.org/10.18112/openneuro.ds004362.v1.0.0),
  BIDS-converted counterpart, CC0 metadata. Fetched sidecars from public repository
  main on 29 Dec 2026; exact hashes in JSON outputs and fetch script.
- [BIDS EEG specification](https://bids-specification.readthedocs.io/en/stable/modality-specific-files/electroencephalography.html).
- [Welch's PSD implementation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.welch.html).
- Independent study using the same public dataset applied removal of 60 Hz line noise:
  [PLOS Computational Biology, DOI 10.1371/journal.pcbi.1009988](https://doi.org/10.1371/journal.pcbi.1009988).
  Research preprocessing choices are not a guarantee of the physical acquisition frequency.

## Method limitations and next step

The fixed 6 dB threshold and 50% channel consensus are explicitly exploratory.
We use per-channel Welch spectra (4 s, Hann, 50% overlap, constant detrend);
compare the maximum within ±0.5 Hz with the median 2–5 Hz away.
A narrow peak must be supported across at least half of usable channels. Both
neighborhoods must be observable; low sample rate, short/flat signals, filtered
data or dual peaks produce inconclusive/ambiguous outputs. No notch filter or
artifact correction is applied by the audit itself. We analyze up to 120 s
from the start. Nonstationarity and strong artifacts can mislead the heuristic.

Next: compare with existing QC tooling; validate on known mains-frequency
recordings across different sites and intentionally corrupted sidecars, assess
false positives/negatives, and create a minimal reproducible issue/PR only after
reviewing the results with Liam. No upstream changes or public claims yet.

See [initial prior-art scan](docs/PRIOR-ART.md) before deciding whether this should
become an independent tool or a contribution to an existing project.

Validation: v0.2 has 30 passing unit/integration tests plus a 40-case real-data pairing benchmark on Linux Python 3.12. The previous v0.1 was verified on Windows with 19 passing tests; do not mistake that for Windows verification of this release.
