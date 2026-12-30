# Prior-art and research positioning (initial scan, 29 December 2026)

The differentiator is a hypothesis to test, not a novelty or publication claim.

- [BIDS Validator](https://bids-validator.readthedocs.io/en/stable/user_guide/faq.html)
  checks compliance with the standard, including filename/sidecar/schema rules
  and more. We have not run it on deliberately perturbed fixtures or proven
  which inconsistencies it does or does not catch.
- [MEEGqc](https://github.com/ANCPLabOldenburg/MEEGqc) is a much more comprehensive
  BIDS-aligned EEG/MEG QA/QC platform with spectral metrics, thresholds, reports
  and dataset comparisons. Do not rebuild its whole QC workflow.
- [Scalp to Source, notebook 2.1](https://eeg.neurokinetikz.com/notebooks/nb-2-1-bids/)
  already provides a pedagogical EEGMMIDB conversion, round trip, and a comparison
  to ds004362. Its example uses 60 Hz and includes structural checks. Therefore a
  simple cross-format comparison or a 50/60 Hz correction alone is not novel.
- [EEGDash ds004362](https://eegdash.org/api/dataset/eegdash.dataset.DS004362.html)
  exposes dataset metadata and quality summaries including line-noise metrics.

**Candidate contribution:** a small, non-mutating, evidence-first audit of
metadata claims against raw signal and independent provenance, with explicit
inconclusive results and reproducible adversarial metadata fixtures. The
prototype is deliberately minimal. The next research step is to compare its
checks with existing QC tools and validate detection with synthetic perturbations
and independent real datasets across sites. If current tools already solve it,
contribute improvements or reproducible tests there rather than creating a
redundant package. No guarantees about novelty or upstream acceptance.

## v0.2 recheck
DataLad and git-annex already provide content identities and versioned provenance:
[DataLad concepts](https://docs.datalad.org/en/latest/basics.html),
[Data integrity](https://handbook.datalad.org/en/0.15/basics/101-115-symlinks.html).
BIDS Validator also resolves file associations using BIDS entities and inheritance.
A manifest hash check is not novel; the candidate contribution is the reproducible
cross-source swap fixture and honest abstention. See [validation](VALIDATION.md)
for observed comparisons and limitations.
