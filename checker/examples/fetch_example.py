"""Fetch only public, attributed source recording and metadata; verify SHA256."""
from hashlib import sha256
from pathlib import Path
from urllib.request import Request, urlopen

BASE = Path(__file__).parent / "data"
FILES = {
    "S001R01.edf": (
        "https://physionet.org/files/eegmmidb/1.0.0/S001/S001R01.edf",
        "4743b736131a7e147c150e8b37711029b6cda5e356c4b3e8261a03cdcaaf8b0c"),
    "openneuro-run1.json": (
        "https://raw.githubusercontent.com/OpenNeuroDatasets/ds004362/main/sub-001/eeg/sub-001_task-motion_run-1_eeg.json",
        "37976029827423a7b9656c447ed9be63fe7c8a07c206917158d721bb47be28de"),
    "S001R02.edf": (
        "https://physionet.org/files/eegmmidb/1.0.0/S001/S001R02.edf",
        "31a95e0a880e6c3d89960d9d62c144f24cc4e9f5d7e93c7f864ef61cd49e847e"),
    "openneuro-run2.json": (
        "https://raw.githubusercontent.com/OpenNeuroDatasets/ds004362/main/sub-001/eeg/sub-001_task-motion_run-2_eeg.json",
        "37976029827423a7b9656c447ed9be63fe7c8a07c206917158d721bb47be28de"),
    "openneuro-run2-events.tsv": (
        "https://raw.githubusercontent.com/OpenNeuroDatasets/ds004362/main/sub-001/eeg/sub-001_task-motion_run-2_events.tsv",
        "5c18c3663a65cbcd54c8cc9b2f727ed76a02011632eff3cf708cd46fad7eee5f"),
}


def main():
    BASE.mkdir(exist_ok=True)
    for name, (url, expected) in FILES.items():
        dest = BASE / name
        if dest.exists():
            if sha256(dest.read_bytes()).hexdigest() != expected:
                raise RuntimeError(f"Local file differs; move it before fetching: {dest}")
            print("Verified:", dest)
            continue
        with urlopen(Request(url, headers={"User-Agent": "EEG-Integrity-Checker/0.1"}), timeout=60) as res:
            data = res.read(10 * 1024 * 1024)
        if sha256(data).hexdigest() != expected:
            raise RuntimeError(f"Source bytes changed for {name}; inspect provenance before using.")
        dest.write_bytes(data)
        print("Downloaded and verified:", dest)


if __name__ == "__main__":
    main()
