import json
from hashlib import sha256
import pytest
from eeg_integrity.provenance import pairing_check
from eeg_integrity.cli import main


def digest(data):
    return sha256(data).hexdigest()


def sample():
    observed = {"edf":{"sha256":digest(b"signal")},"events":{"sha256":digest(b"events")}}
    m = {"schema_version":1,"records":{"r1":{"files":{
         k:{"sha256":v["sha256"],"source":"synthetic fixture"} for k,v in observed.items()}}}}
    return observed,m


def test_no_manifest_is_not_verified():
    p,m=sample()
    assert pairing_check(p)["status"]=="unverified"


def test_manifest_match():
    p,m=sample()
    assert pairing_check(p,m,"r1")["status"]=="match"


def test_wrong_events_flagged():
    p,m=sample()
    p["events"]["sha256"]=digest(b"other events")
    c=pairing_check(p,m,"r1")
    assert c["status"]=="mismatch"
    assert c["observed"]["files"]["events"]["status"]=="mismatch"


def test_missing_events_unknown():
    p,m=sample()
    del p["events"]
    assert pairing_check(p,m,"r1")["status"]=="unverified"


def test_untracked_companion_unknown():
    p,m=sample()
    p["reference"]={"sha256":digest(b"unknown")}
    assert pairing_check(p,m,"r1")["status"]=="unverified"


def test_assertion_sidecar_not_certified():
    p,m=sample()
    p["sidecar"]={"sha256":digest(b"assertion")}
    c=pairing_check(p,m,"r1")
    assert c["status"]=="match"
    assert "sidecar" not in c["observed"]["files"]


def test_bad_record_id():
    p,m=sample()
    with pytest.raises(ValueError): pairing_check(p,m,"bad")


def test_malformed_digest():
    p,m=sample()
    m["records"]["r1"]["files"]["events"]["sha256"]="invalid"
    with pytest.raises(ValueError): pairing_check(p,m,"r1")


def test_manifest_output_cannot_overwrite(tmp_path):
    p,m=sample()
    f=tmp_path/"manifest.json"
    f.write_text(json.dumps(m))
    before=f.read_bytes()
    assert main(["a.edf","--manifest",str(f),"--record-id","r1","--json-out",str(f)])==2
    assert f.read_bytes()==before


def test_require_both_options():
    assert main(["a.edf","--record-id","r1"])==2


def test_real_cli_manifest_binding(tmp_path):
    from pathlib import Path
    base=Path(__file__).parents[1]/"examples"
    required=[base/"data/S001R02.edf",base/"data/S001R02-reference.json",
              base/"data/S001R02-events.tsv",base/"data/S001R01-events.tsv"]
    if not all(p.exists() for p in required):
        pytest.skip("Run examples/fetch_validation.py")
    out=tmp_path/"report.json"
    for events,status in [(required[2],"match"),(required[3],"mismatch")]:
        assert main([str(required[0]),"--reference",str(required[1]),"--events",str(events),
                     "--manifest",str(base/"validation-manifest.json"),"--record-id","S001R02",
                     "--json-out",str(out)])==0
        checks={c["check"]:c for c in json.loads(out.read_text())["checks"]}
        assert checks["provenance.pairing"]["status"]==status
