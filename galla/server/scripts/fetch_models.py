"""Download the two voice models (about 29 MB) into a folder, checking SHA-256.

Run at image build time. If a download fails the build still succeeds: Galla then runs
without voiceprints (demo mode is unaffected) and /api/status says why.

    python scripts/fetch_models.py /models
"""
import hashlib
import sys
import time
import urllib.request
from pathlib import Path

BASE = "https://github.com/k2-fsa/sherpa-onnx/releases/download"
MODELS = [
    ("silero_vad.onnx", f"{BASE}/asr-models/silero_vad.onnx",
     "9e2449e1087496d8d4caba907f23e0bd3f78d91fa552479bb9c23ac09cbb1fd6"),
    # "recongition" is the real (misspelled) release tag
    ("3dspeaker_speech_campplus_sv_zh_en_16k-common_advanced.onnx",
     f"{BASE}/speaker-recongition-models/3dspeaker_speech_campplus_sv_zh_en_16k-common_advanced.onnx",
     "53cab20ba8f2eb2f6e2d89ecc18e88ef3222169b61b4419cbc13666744a4574b"),
]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def fetch(name: str, url: str, digest: str, out: Path) -> bool:
    dest = out / name
    if dest.exists() and sha256(dest) == digest:
        print(f"ok      {name} (already here)")
        return True
    tmp = dest.with_suffix(".part")
    for attempt in range(1, 4):
        try:
            urllib.request.urlretrieve(url, tmp)
            if sha256(tmp) != digest:
                raise ValueError("checksum mismatch")
            tmp.replace(dest)
            print(f"ok      {name} ({dest.stat().st_size // 1024} KB)")
            return True
        except Exception as exc:
            print(f"retry   {name}: {exc} (attempt {attempt})")
            tmp.unlink(missing_ok=True)
            time.sleep(2 * attempt)
    print(f"FAILED  {name}: Galla will run without voiceprints")
    return False


def main() -> None:
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "models")
    out.mkdir(parents=True, exist_ok=True)
    for name, url, digest in MODELS:
        fetch(name, url, digest, out)


if __name__ == "__main__":
    main()
