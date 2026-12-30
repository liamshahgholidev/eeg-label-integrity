"""Transparent exploratory evidence for 50/60-Hz mains interference."""
import numpy as np
from scipy.signal import welch

THRESHOLD_DB = 6.0
MIN_CHANNEL_FRACTION = 0.5
CANDIDATES_HZ = (50, 60)


def line_evidence(data, sfreq):
    """Return evidence, not an inferred hardware setting.

    Per-channel Welch PSD, four-second Hann windows, half overlap.
    Compare the maximum within target ±0.5 Hz to the median 2–5 Hz away.
    A peak needs both median prominence and channel support. Both candidates
    must be observable to distinguish them; ambiguous evidence stays ambiguous.
    """
    x = np.asarray(data, dtype=float)
    if x.ndim != 2 or not np.isfinite(sfreq) or sfreq <= 0:
        raise ValueError("Expected channels × samples and positive sampling frequency")
    result = {"status": "inconclusive", "inferred_candidate_hz": None,
              "candidates": {}, "valid_channels": 0, "analyzed_seconds": x.shape[1] / sfreq,
              "method": {"window_seconds": 4, "overlap_fraction": 0.5,
                         "peak_half_width_hz": 0.5, "background_offset_hz": [2, 5],
                         "threshold_db": THRESHOLD_DB, "min_channel_fraction": MIN_CHANNEL_FRACTION}}
    if x.shape[1] < 8 * sfreq:
        result["reason"] = "Less than eight seconds of data"
        return result
    x = x[np.isfinite(x).all(axis=1)]
    x = x[np.ptp(x, axis=1) > 0]
    result["valid_channels"] = len(x)
    if len(x) < 2:
        result["reason"] = "Fewer than two finite, non-flat EEG channels"
        return result
    nperseg = round(4 * sfreq)
    f, p = welch(x, fs=sfreq, window="hann", nperseg=nperseg,
                 noverlap=nperseg // 2, detrend="constant", axis=-1)
    for hz in CANDIDATES_HZ:
        peak = np.abs(f - hz) <= 0.5
        bg = (np.abs(f - hz) >= 2) & (np.abs(f - hz) <= 5)
        if f[-1] < hz + 5 or not peak.any() or not bg.any():
            result["candidates"][str(hz)] = {"observable": False}
            continue
        numer, denom = p[:, peak].max(axis=1), np.median(p[:, bg], axis=1)
        usable = (numer > 0) & (denom > 0) & np.isfinite(numer) & np.isfinite(denom)
        if usable.sum() < max(2, len(x) * MIN_CHANNEL_FRACTION):
            result["candidates"][str(hz)] = {"observable": False}
            continue
        db = 10 * (np.log10(numer[usable]) - np.log10(denom[usable]))
        med, fraction = float(np.median(db)), float(np.mean(db >= THRESHOLD_DB))
        result["candidates"][str(hz)] = {
            "observable": True, "median_prominence_db": round(med, 3),
            "fraction_channels_ge_6db": round(fraction, 4),
            "channels_scored": int(usable.sum()),
            "supported": med >= THRESHOLD_DB and fraction >= MIN_CHANNEL_FRACTION,
        }
    if not all(c.get("observable") for c in result["candidates"].values()):
        result["reason"] = "One or both candidate frequency neighborhoods unavailable"
        return result
    supported = [int(hz) for hz, c in result["candidates"].items() if c["supported"]]
    if len(supported) == 1:
        result.update(status="supported", inferred_candidate_hz=supported[0],
                      reason="One candidate has a spatially widespread narrow spectral peak")
    elif len(supported) == 2:
        result.update(status="ambiguous", reason="Both frequency candidates are supported")
    else:
        result["reason"] = "No widespread prominent candidate; filtered or clean recordings may have no peak"
    return result
