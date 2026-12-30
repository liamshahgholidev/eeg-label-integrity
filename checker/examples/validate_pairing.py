"""Deliberate perturbation benchmark. No files or metadata are changed."""
import json
from pathlib import Path
from eeg_integrity.audit import audit_file

BASE=Path(__file__).parent
MANIFEST=BASE/"validation-manifest.json"
DATA=BASE/"data"
RECORDS=json.loads(MANIFEST.read_text())["records"]


def file(record, role):
    return DATA/RECORDS[record]["files"][role]["filename"]


def swap(record):
    return record[:-1]+("2" if record.endswith("1") else "1")


def run(record, condition, expected, edf, events, manifest=True):
    result=audit_file(file(edf,"edf"),sidecar=file(record,"reference"),
        reference=file(record,"reference"),events=file(events,"events") if events else None,
        manifest=MANIFEST if manifest else None,record_id=record if manifest else None)
    checks={c["check"]:c for c in result["checks"]}
    pairing=checks["provenance.pairing"]["status"]
    row={"record":record,"dataset":RECORDS[record]["dataset"],"case":condition,
         "expected":expected,"observed":pairing,"pass":expected==pairing,
         "event_bounds":checks.get("events.bounds",{}).get("status"),
         "header_duration":checks["RecordingDuration"]["status"],
         "line_candidate_hz":result["line_evidence"]["inferred_candidate_hz"],
         "line_status":checks["PowerLineFrequency.signal"]["status"]}
    return row


def main():
    rows=[]
    for record in sorted(RECORDS):
        other=swap(record)
        rows.extend([run(record,"correct","match",record,record),
                     run(record,"crossed_events","mismatch",record,other),
                     run(record,"crossed_edf","mismatch",other,record),
                     run(record,"missing_events","unverified",record,None),
                     run(record,"no_manifest","unverified",record,record,False)])
    result={"method":"Fixed selection: EEGMMIDB first 3 subjects, first 2 baseline runs; ds008940 first 2 subjects. Correct and deliberately crossed companions, not a prevalence study.",
            "counts":{"cases":len(rows),"expected_outcomes":sum(r["pass"] for r in rows)},
            "cases":rows}
    path=BASE/"validation-results.json"
    path.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result["counts"]))
    for row in rows:
        print(row["record"],row["case"],row["observed"],"event bounds:",row["event_bounds"],"line:",row["line_candidate_hz"])
    if not all(r["pass"] for r in rows): raise SystemExit(1)

if __name__=="__main__":
    main()
