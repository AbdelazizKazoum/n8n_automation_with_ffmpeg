"""Fetch the two demo voices on a fresh machine, with pinned content hashes."""
import hashlib
from pathlib import Path
import sys
import tarfile
from urllib.request import urlopen

MODELS = {
    "siwis": ("b015076c2bedcff22fbedd5da6ffb49b7d0abb2e3bdc51e1a7906e0000e411ed",
              "3b3efdbcdcae930c40d8255527170ec5c87bf05e510b67f53d75fd028df40f43"),
    "tom": ("1548b82666f41f5adf24e0924c622170e504c1dc49f7aaed723f718d8ed368a5",
            "2f7f885ad5a0aad802e3cc24e4f57239febdcb142b4876de5d238094674361cc")
}


def fetch(name, suffix, folder, digest):
    path = folder / f"{name}.{suffix}"
    model = f"fr_FR-{name}-medium"
    if path.exists():
        raw = path.read_bytes()
    elif suffix == "onnx":
        url = ("https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/"
               f"vits-piper-{model}.tar.bz2")
        with urlopen(url, timeout=120) as response, tarfile.open(fileobj=response,mode="r|bz2") as archive:
            member = next(entry for entry in archive if entry.isfile() and entry.name.endswith(".onnx"))
            raw = archive.extractfile(member).read()
    else:
        url = ("https://huggingface.co/rhasspy/piper-voices/resolve/main/fr/fr_FR/"
               f"{name}/medium/{model}.onnx.json")
        with urlopen(url,timeout=60) as response:
            raw = response.read()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"Unexpected file hash for {path}")
    if not path.exists():
        path.write_bytes(raw)
    print("Verified", path)


if __name__ == "__main__":
    directory = Path(sys.argv[1])
    directory.mkdir(parents=True, exist_ok=True)
    for voice, hashes in MODELS.items():
        for extension, expected in zip(("onnx","json"), hashes):
            fetch(voice, extension, directory, expected)
