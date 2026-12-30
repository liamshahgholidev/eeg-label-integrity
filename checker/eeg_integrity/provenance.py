"""Compare input bytes to an explicitly selected, trusted recording manifest."""
import re

ROLES = {"edf", "reference", "events", "sidecar"}


def pairing_check(provenance, manifest=None, record_id=None):
    """Report byte identity relative to a manifest, never acquisition authenticity."""
    name = "provenance.pairing"
    if manifest is None:
        if record_id is not None:
            raise ValueError("record_id requires a manifest")
        return dict(check=name,status="unverified",observed=None,declared=None,
                    detail="No trusted expected pairing supplied; compatible contents do not establish identity.")
    if type(manifest.get("schema_version")) is not int or manifest["schema_version"] != 1:
        raise ValueError("Unsupported pairing manifest schema_version")
    records = manifest.get("records")
    if not isinstance(records, dict) or not isinstance(record_id, str) or record_id not in records:
        raise ValueError("Select an existing record_id in the manifest")
    record = records[record_id]
    if not isinstance(record, dict):
        raise ValueError("Invalid record in manifest")
    expected = record.get("files")
    if not isinstance(expected, dict) or "edf" not in expected or not expected.keys() <= ROLES or len(expected) < 2:
        raise ValueError("Manifest record requires EDF and at least one companion file")
    comparison = {}
    for role, entry in sorted(expected.items()):
        if not isinstance(entry, dict) or not isinstance(entry.get("source"), str) or not entry["source"].strip():
            raise ValueError(f"Manifest requires a source description: {role}")
        digest = entry.get("sha256")
        if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}",digest):
            raise ValueError(f"Invalid SHA256 in manifest: {role}")
        actual = provenance.get(role, {}).get("sha256")
        status = "missing" if actual is None else "match" if actual == digest else "mismatch"
        comparison[role] = {"status":status,"expected_sha256":digest,"observed_sha256":actual,
                            "source":entry["source"]}
    # A supplied claim-sidecar may intentionally be an independent assertion,
    # unlike reference/events. If no expected hash is present, do not certify it.
    untracked = sorted(provenance.keys() & {"reference","events"} - expected.keys())
    statuses = {v["status"] for v in comparison.values()}
    status = "mismatch" if "mismatch" in statuses else "unverified" if "missing" in statuses or untracked else "match"
    return dict(check=name,status=status,observed={"files":comparison,"untracked_companions":untracked},
                declared=record_id,detail="Byte identity relative to the supplied manifest only; not an authenticity or scientific-validity guarantee.")
