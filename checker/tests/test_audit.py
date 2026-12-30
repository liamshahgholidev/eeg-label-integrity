import json
from pathlib import Path

import mne
import numpy as np
import pytest
from eeg_integrity.audit import audit_raw, audit_file, sha256
from eeg_integrity.cli import main
from test_spectral import signal


def raw(tones=(60,)):
    info = mne.create_info(["A","B","C","D"], 160, "eeg")
    return mne.io.RawArray(signal(tones, channels=4)*1e-6, info, verbose=False)


def checks(report):
    return {row["check"]: row for row in report["checks"]}


def test_detect_metadata_conflicts_and_no_mutation():
    r = raw()
    before = r.get_data().copy()
    report = audit_raw(r, {"PowerLineFrequency":50, "SamplingFrequency":160, "RecordingDuration":20,
                           "EEGChannelCount":4}, {"PowerLineFrequency":60})
    c = checks(report)
    assert c["PowerLineFrequency.signal"]["status"] == "suspect"
    assert c["reference.PowerLineFrequency"]["status"] == "mismatch"
    assert c["RecordingDuration"]["status"] == "mismatch"
    assert c["SamplingFrequency"]["status"] == "match"
    assert c["EEGChannelCount"]["status"] == "match"
    np.testing.assert_array_equal(before, r.get_data())
    json.dumps(report, allow_nan=False)


def test_missing_metadata_not_assumed():
    c = checks(audit_raw(raw(), {}))
    assert c["PowerLineFrequency.signal"]["status"] == "not_checked"
    assert c["SamplingFrequency"]["status"] == "not_checked"


def test_correct_declaration():
    assert checks(audit_raw(raw(), {"PowerLineFrequency":60}))["PowerLineFrequency.signal"]["status"] == "consistent"


def test_absent_peak_inconclusive():
    assert checks(audit_raw(raw(()), {"PowerLineFrequency":60}))["PowerLineFrequency.signal"]["status"] == "inconclusive"


def test_events_negative_onset_is_not_error():
    c = checks(audit_raw(raw(), event_rows=[{"onset":"-1","duration":"2"}]))
    assert c["events.bounds"]["status"] == "match"
    assert c["events.bounds"]["observed"]["negative_onset"] == [1]


def test_events_out_of_bounds_and_unknown():
    c = checks(audit_raw(raw(), event_rows=[{"onset":"11","duration":"2"},{"onset":"0","duration":"n/a"}]))
    assert c["events.bounds"]["status"] == "suspect"
    assert c["events.bounds"]["observed"]["unknown"] == [2]


def test_output_never_overwrites_source(tmp_path):
    f = tmp_path / "x.edf"
    f.write_bytes(b"do not overwrite")
    assert main([str(f),"--json-out",str(f)]) == 2
    assert f.read_bytes() == b"do not overwrite"


def test_real_sample_if_downloaded(tmp_path):
    base = Path(__file__).parents[1] / "examples"
    edf = base / "data/S001R02.edf"
    if not edf.exists():
        pytest.skip("Run examples/fetch_example.py first")
    before = sha256(edf)
    out = tmp_path / "report.json"
    assert main([str(edf),"--sidecar",str(base/"tutorial-claims.json"),"--reference",
                 str(base/"data/openneuro-run2.json"),"--events",str(base/"data/openneuro-run2-events.tsv"),
                 "--json-out",str(out)]) == 0
    report = json.loads(out.read_text())
    assert report["recording"]["samples"] == 9760
    assert report["recording"]["SamplingFrequency"] == 160
    assert report["line_evidence"]["inferred_candidate_hz"] == 60
    assert checks(report)["RecordingDuration"]["status"] == "mismatch"
    assert checks(report)["PowerLineFrequency.signal"]["status"] == "suspect"
    assert sha256(edf) == before


def test_second_real_sample_if_downloaded():
    base = Path(__file__).parents[1] / "examples/data"
    if not (base/"S001R01.edf").exists():
        pytest.skip("Run examples/fetch_example.py first")
    report = audit_file(base/"S001R01.edf", base/"openneuro-run1.json")
    assert checks(report)["PowerLineFrequency.signal"]["status"] == "consistent"
    assert report["recording"]["RecordingDuration"] == 61.0


def test_event_onset_is_checked_even_with_unknown_duration():
    c = checks(audit_raw(raw(), event_rows=[{"onset":"99","duration":"n/a"}]))
    assert c["events.bounds"]["status"] == "suspect"
    assert c["events.bounds"]["observed"]["out_of_bounds_or_negative_duration"] == [1]
    assert c["events.bounds"]["observed"]["unknown"] == [1]
