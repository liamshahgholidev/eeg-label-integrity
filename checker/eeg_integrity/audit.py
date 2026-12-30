"""Read-only checks of recordings, BIDS metadata and optional event tables."""
import csv
import hashlib
import json
import math
from pathlib import Path

import mne
import numpy as np
from . import __version__
from .spectral import line_evidence
from .provenance import pairing_check


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def numeric(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def read_json(path):
    if path is None:
        return {}
    data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError(f"Expected a JSON object: {path}")
    return data


def audit_raw(raw, metadata=None, reference=None, event_rows=None):
    metadata = metadata or {}
    reference = reference or {}
    sfreq = float(raw.info["sfreq"])
    duration = raw.n_times / sfreq
    counts = raw.get_channel_types()
    fif = {
        "SamplingFrequency": sfreq,
        "RecordingDuration": duration,
        "EEGChannelCount": counts.count("eeg"),
        "EOGChannelCount": counts.count("eog"),
        "ECGChannelCount": counts.count("ecg"),
        "EMGChannelCount": counts.count("emg"),
    }
    checks = []

    def add(name, status, observed=None, declared=None, detail=""):
        checks.append(dict(check=name, status=status, observed=observed, declared=declared, detail=detail))

    # Duration tolerance allows rounding to nearest second in a sidecar.
    for key, observed in fif.items():
        value = metadata.get(key)
        tolerance = 0.5 + 1 / sfreq if key == "RecordingDuration" else 1e-6
        if not numeric(value):
            add(key, "not_checked", observed, value, "Missing or non-numeric declaration")
        else:
            add(key, "match" if abs(value - observed) <= tolerance else "mismatch",
                observed, value, f"Comparison tolerance: {tolerance:.6g}")

    # Compare metadata to an independent dataset sidecar, not assumed ground truth.
    if reference:
        for key in (*fif, "PowerLineFrequency"):
            a, b = metadata.get(key), reference.get(key)
            if numeric(a) and numeric(b):
                add("reference." + key, "match" if math.isclose(a, b, rel_tol=1e-6, abs_tol=1e-6)
                    else "mismatch", b, a, "Reference sidecar vs supplied declaration")

    # Bound memory: use up to the first 120 seconds, explicitly disclosed.
    picks = mne.pick_types(raw.info, eeg=True, exclude="bads")
    limit = min(raw.n_times, round(sfreq * 120))
    data = raw.get_data(picks=picks, start=0, stop=limit) if len(picks) else np.empty((0, limit))
    evidence = line_evidence(data, sfreq)
    declared = metadata.get("PowerLineFrequency")
    candidate = evidence["inferred_candidate_hz"]
    if not numeric(declared) or declared not in (50, 60):
        status = "not_checked"
        detail = "No supported (50/60 Hz) numeric declaration"
    elif candidate is None:
        status = "inconclusive"
        detail = evidence["reason"]
    else:
        status = "consistent" if candidate == declared else "suspect"
        detail = "Spectral support only; verify acquisition context before editing metadata"
    add("PowerLineFrequency.signal", status, candidate, declared, detail)

    annotations = raw.annotations
    # MNE annotation timestamps can incorporate first_samp; convert to file-relative time.
    annotation_problems = []
    for i, (onset, length) in enumerate(zip(annotations.onset, annotations.duration), 1):
        start = float(onset) - raw.first_time
        if not np.isfinite(start + length) or length < 0 or start < -1 / sfreq or start + length > duration + 1 / sfreq:
            annotation_problems.append(i)
    add("annotations.bounds", "suspect" if annotation_problems else "match",
        annotation_problems, None, "1-based rows with out-of-recording or invalid bounds; inspect rather than auto-correct")

    if event_rows is not None:
        suspect, unknown, negative = [], [], []
        for i, row in enumerate(event_rows, 1):
            try:
                start = float(row["onset"])
            except (KeyError, TypeError, ValueError):
                start = math.nan
            try:
                length = float(row["duration"])
            except (KeyError, TypeError, ValueError):
                length = math.nan
            if not math.isfinite(start) or not math.isfinite(length):
                unknown.append(i)
            if math.isfinite(start) and start < 0:
                negative.append(i)  # BIDS can represent events before acquisition
            if ((math.isfinite(length) and length < 0)
                    or (math.isfinite(start) and start > duration + 1 / sfreq)
                    or (math.isfinite(start + length) and start + length > duration + 1 / sfreq)):
                suspect.append(i)
        add("events.bounds", "suspect" if suspect else ("inconclusive" if unknown else "match"),
            {"out_of_bounds_or_negative_duration": suspect, "unknown": unknown, "negative_onset": negative},
            None, "Negative onset is allowed by BIDS and noted only; 1-based data-row indices.")
    return {"schema_version": "1", "tool_version": __version__,
            "recording": {**fif, "samples": int(raw.n_times), "annotations": len(annotations),
                          "eeg_channels_used_for_spectrum": int(len(picks))},
            "checks": checks, "line_evidence": evidence,
            "limitations": ["This tool does not certify BIDS compliance or clinical fitness.",
                "Line-noise detector is an unvalidated heuristic, not evidence of hardware frequency by itself.",
                "PSD uses up to 120 s from the start, excluding marked bad channels but without artifact cleaning.",
                "Absence of a peak does not establish that the metadata are wrong.",
                "No metadata or signal files are modified."]}


def audit_file(path, sidecar=None, reference=None, events=None, manifest=None, record_id=None):
    path = Path(path)
    if path.suffix.lower() != ".edf":
        raise ValueError("Version 0.1 CLI supports EDF recordings only.")
    raw = mne.io.read_raw_edf(path, preload=False, verbose=False)
    rows = None
    if events:
        with Path(events).open(encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file, delimiter="\t")
            if not {"onset", "duration"}.issubset(reader.fieldnames or []):
                raise ValueError("Event TSV requires onset and duration columns")
            rows = list(reader)
    result = audit_raw(raw, read_json(sidecar), read_json(reference), rows)
    result["provenance"] = {
        name: {"file": Path(value).name, "sha256": sha256(value)}
        for name, value in {"edf": path, "sidecar": sidecar, "reference": reference, "events": events}.items()
        if value is not None
    }
    result["checks"].append(pairing_check(result["provenance"], read_json(manifest) if manifest is not None else None, record_id))
    if manifest is not None:
        result["provenance"]["manifest"] = {"file": Path(manifest).name, "sha256": sha256(manifest)}
    result["limitations"].append("Pairing matches byte hashes only against a user-trusted manifest; a wrong manifest can still match.")
    result["versions"] = {"mne": mne.__version__, "numpy": np.__version__}
    return result
