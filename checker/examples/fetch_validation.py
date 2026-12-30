"""Retrieve only the eight manifest-pinned public recordings and companions."""
from pathlib import Path
from hashlib import sha256
from urllib.request import Request, urlopen
import json
import time

BASE=Path(__file__).parent
LIMIT=15_000_000


def main():
    manifest=json.loads((BASE/"validation-manifest.json").read_text())
    dest_dir=BASE/"data"
    dest_dir.mkdir(exist_ok=True)
    for record in manifest["records"].values():
        for spec in record["files"].values():
            name=spec["filename"]
            if Path(name).name!=name or "/" in name or "\\" in name:
                raise ValueError("Unsafe fixture filename")
            target=dest_dir/name
            expected=spec["sha256"]
            if target.exists():
                if sha256(target.read_bytes()).hexdigest()!=expected:
                    raise RuntimeError(f"Existing file differs: {target}")
                continue
            for attempt in range(3):
                try:
                    with urlopen(Request(spec["source"],headers={"User-Agent":"EEG-Integrity-Checker/0.2"}), timeout=40) as res:
                        data=res.read(LIMIT+1)
                    if len(data)>LIMIT or sha256(data).hexdigest()!=expected:
                        raise ValueError(f"Source changed or exceeds limit: {name}")
                    target.write_bytes(data)
                    print("Verified",name,flush=True)
                    break
                except OSError:
                    if attempt==2: raise
                    time.sleep(2**attempt)

if __name__=="__main__":
    main()
