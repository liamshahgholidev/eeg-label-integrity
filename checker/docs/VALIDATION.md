# v0.2 feasibility study — recording-associated file identity

## Question
Can a small audit distinguish a synthetically crossed EDF/event companion pair
from the expected pairing when the expected mapping is established in advance?
Without a trusted mapping, can it explicitly abstain? This is not a new
cryptographic method and does not infer condition identity from EEG.

## Protocol (fixed selection, exploratory)
- Six EEGMMIDB recordings: subjects 001–003, runs 01/02 (eyes open/closed).
  PhysioNet v1.0.0 original EDFs; corresponding OpenNeuro ds004362 companions
  pinned to commit b06b87a95a0c02739f9b5effd955e513f745551d.
  The converted data and source EDFs are two representations of the same study,
  not independent acquisition evidence. Mapping follows documented source
  subject/run and BASE1T0/BASE2T0 labels.
- Two independent OpenNeuro ds008940 recordings: subjects 01–02; EDF, JSON, TSV
  pinned to commit 92c77796322d32a61a5048a9a2511959f13c17a5. EDF SHA-256
  verified against the source git-annex content key. Pohlmann, A., Noroña, S.,
  Vélez, M. *Dietary identity and the neural categorization of food images:
  an open EEG dataset with Food-pics stimuli*. [OpenNeuro DOI
  10.18112/openneuro.ds008940.v1.0.0](https://doi.org/10.18112/openneuro.ds008940.v1.0.0),
  CC0. This second study is a distinct recording setting and task.
- Source paths and byte hashes in examples/validation-manifest.json are fixed
  before perturbing the inputs. PhysioNet hashes were captured from the
  retrieved version, not independently signed by the provider. Companions
  from the pinned commit are retained only as expected identities; the raw data
  and event tables are not redistributed.
- For each recording, compare correct, crossed events, crossed EDF, missing
  events, and no-manifest cases. Cross within subject for EEGMMIDB and across
  the two subjects for ds008940. No mutation of input files. The same real
  source JSON is provided as a declaration and reference for the benchmark;
  their equality is not independent evidence.
- Expected classes: match, mismatch, mismatch, unverified, unverified.
  Only pairing identity is scored; the original time/PSD findings are
  logged for comparison.

## Observed outcome
| Condition | Expected | Observed |
| --- | --- | --- |
| Correct | 8 matches | 8 |
| Crossed events | 8 mismatches | 8 |
| Crossed EDF | 8 mismatches | 8 |
| Missing expected events | 8 unverified | 8 |
| No manifest | 8 unverified | 8 |
| Total | 40 expected outcomes | 40 |

Seven of the eight crossed event cases **did not** produce a suspect flag
in the original event-bound check; six were in the baseline study with
unknown duration. This is a demonstrated limitation of timing alone, not
a measured result against another validator. For correct recordings, the
line-frequency heuristic produced 60 Hz evidence in four EEGMMIDB runs
and abstained in the two remaining EEGMMIDB runs and both ds008940 runs.
No 50 Hz detection rate or general sensitivity/specificity is estimated.

## Decision
This is a reproducible engineering feasibility demonstration. Exact-byte
matching is expected to succeed against hand-constructed perturbations and
does not demonstrate a new detection algorithm or estimate real-world errors.
If the source manifest is wrong, the audit can match the wrong input; if two
files have identical bytes, their distinct semantic identity cannot be inferred.
Filename aliases do not change hashes. Legitimate re-encoding, newline changes,
or metadata edits produce a different hash; this is not proof the data is bad.
We explicitly abstain without a mapping. The current implementation does not
authenticate manifests, infer eye condition, validate BIDS compliance, or
provide a general-purpose research QC pipeline.

## Positioning and stopping criterion
[BIDS Validator](https://bids-validator.readthedocs.io/en/stable/validation-model/inheritance-principle.html)
resolves metadata associations and validates schemas/constraints. [DataLad
basic concepts](https://docs.datalad.org/en/latest/basics.html) and
[git-annex data integrity](https://handbook.datalad.org/en/0.15/basics/101-115-symlinks.html)
already support content identity and versioned provenance. MEEGqc and EEGDash
provide substantial signal/data QC. We do not claim those tools fail on this
fixture; no executable comparison has been run. The potential contribution
is a compact, evidence-linked example of cross-source pairing errors and
explicit abstention, perhaps as a test or educational example in an existing
project, rather than a new competing platform. Before publishing, discuss
the fixture with relevant maintainers and identify whether an existing
workflow already handles the case. If so, prefer contribution there or stop.

## Reproduce
Install the package, run examples/fetch_validation.py, then
examples/validate_pairing.py. Details and raw outcome matrix are included in
examples/validation-results.json. pytest covers synthetic contracts and the
original demonstration; the 40-case benchmark is a separate finite test.
