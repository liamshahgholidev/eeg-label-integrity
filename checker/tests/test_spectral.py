import numpy as np
import pytest
from eeg_integrity.spectral import line_evidence


def signal(tones=(), fs=160, seconds=12, channels=8):
    rng = np.random.default_rng(29)
    t = np.arange(round(fs * seconds))/fs
    y = rng.normal(0, 1, (channels, len(t)))
    for hz in tones:
        y += 3 * np.sin(2*np.pi*hz*t)[None, :]
    return y


@pytest.mark.parametrize("hz", [50, 60])
def test_known_tone(hz):
    result = line_evidence(signal([hz]), 160)
    assert result["status"] == "supported"
    assert result["inferred_candidate_hz"] == hz


def test_both_ambiguous():
    result = line_evidence(signal([50, 60]), 160)
    assert result["status"] == "ambiguous"
    assert result["inferred_candidate_hz"] is None


def test_no_tone_not_guessed():
    result = line_evidence(signal(), 160)
    assert result["inferred_candidate_hz"] is None


def test_too_short():
    assert line_evidence(signal([60], seconds=4), 160)["status"] == "inconclusive"


def test_nyquist_neighborhood_insufficient():
    assert line_evidence(signal([50], fs=120), 120)["status"] == "inconclusive"


def test_flat_nonfinite_channels_ignored():
    y = signal([60], channels=5)
    y[0] = 0
    y[1, 0] = np.nan
    result = line_evidence(y, 160)
    assert result["valid_channels"] == 3
    assert result["inferred_candidate_hz"] == 60


def test_one_artifact_channel_not_consensus():
    y = signal()
    y[0] += 100*np.sin(2*np.pi*60*np.arange(y.shape[1])/160)
    assert line_evidence(y, 160)["inferred_candidate_hz"] is None


def test_shape_guard():
    with pytest.raises(ValueError):
        line_evidence(np.zeros(16), 160)
