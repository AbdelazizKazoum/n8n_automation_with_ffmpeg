"""Build the Reels-only character library from connected native SVG artwork."""
import argparse
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET

from reels_art import PROFILES, arm, body, head, mouth


def svg(w, h, drawing, defs="", origin=(0, 0)):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="{origin[0]} {origin[1]} {w} {h}" stroke-linecap="round" '
            f'stroke-linejoin="round"><defs>{defs}</defs>{drawing}</svg>')


def room(kind):
    defs = '''<linearGradient id="wall" x2="0" y2="1"><stop stop-color="#f5e5ca"/><stop offset="1" stop-color="#d9b78d"/></linearGradient>
    <linearGradient id="sky" x2="0" y2="1"><stop stop-color="#85c3cc"/><stop offset="1" stop-color="#f8e9b7"/></linearGradient>
    <linearGradient id="wood"><stop stop-color="#996a44"/><stop offset=".5" stop-color="#d8a169"/><stop offset="1" stop-color="#a6764c"/></linearGradient>'''
    drawing = '''<rect width="1080" height="1140" fill="url(#wall)"/>
    <rect y="930" width="1080" height="210" fill="#d2b18b"/>
    <path d="M0 935H1080" stroke="#b18a68" stroke-width="12"/>
    <rect x="820" y="125" width="225" height="720" rx="96" fill="#d9bd94"/>
    <rect x="833" y="139" width="199" height="695" rx="88" fill="url(#sky)"/>
    <path d="M932 145V833M836 398H1030M836 620H1030" stroke="#f5ebd0" stroke-width="10"/>
    <path d="M842 750Q891 655 930 735Q982 665 1024 746V827H842Z" fill="#76a48c"/>
    <path d="M825 844H1045" stroke="#ae8056" stroke-width="15"/>'''
    if kind == "teacher":
        drawing += '''<rect x="72" y="289" width="836" height="404" rx="14" fill="url(#wood)"/>
        <rect x="88" y="305" width="804" height="370" rx="7" fill="#315e57"/>
        <path d="M110 650H874" stroke="#70968a" stroke-width="2"/>
        <g transform="translate(485 390)"><path d="M-105 15Q-50 -2 0 20Q50 -2 105 15V172Q50 150 0 174Q-50 150 -105 172Z" fill="#d9e4ca"/>
        <path d="M0 20V174M-82 49L-21 59M-82 77L-21 87M22 59L82 49M22 87L82 77" stroke="#6b9688" stroke-width="5" fill="none"/></g>
        <path d="M79 697H901" stroke="#c49260" stroke-width="15"/>
        <rect x="669" y="683" width="43" height="11" rx="4" fill="#f8edcd"/>'''
    elif kind == "police":
        drawing += '''<rect x="0" y="282" width="786" height="638" fill="#dce5e5"/>
        <path d="M0 477H788" stroke="#5f8594" stroke-width="19"/>
        <rect x="447" y="310" width="245" height="620" rx="13" fill="#8fa8b0"/>
        <rect x="464" y="326" width="211" height="600" rx="7" fill="#6b8997"/>
        <rect x="486" y="354" width="167" height="281" rx="8" fill="#bfd7da"/>
        <path d="M640 692V745" stroke="#f3deb2" stroke-width="10"/>
        <rect x="78" y="335" width="270" height="110" rx="11" fill="#f0f2e9"/>
        <path d="M109 365H313M109 388H267M109 412H294" stroke="#a0b4b4" stroke-width="6"/>
        <circle cx="568" cy="229" r="42" fill="#fff5dc" stroke="#6d8d95" stroke-width="8"/>
        <path d="M568 199V229L590 245" stroke="#38576a" stroke-width="5" fill="none"/>'''
    else:
        drawing += '''<rect x="70" y="293" width="672" height="28" rx="6" fill="url(#wood)"/>
        <rect x="70" y="615" width="672" height="28" rx="6" fill="url(#wood)"/>
        <rect x="392" y="337" width="238" height="221" rx="10" fill="#b4895d"/>
        <rect x="405" y="350" width="212" height="195" rx="4" fill="#f8e5b9"/>
        <path d="M437 499L476 422L527 468L568 398L595 510H435Z" fill="#779e86"/>
        <circle cx="450" cy="390" r="22" fill="#efc26b"/>'''
        for i, color in enumerate(("#5b8178", "#b76951", "#d2a15d", "#7b8290", "#8c6256")):
            drawing += f'<rect x="{95+i*40}" y="{210-i%2*20}" width="32" height="{83+i%2*20}" rx="3" fill="{color}"/>'
    return svg(1080, 1140, drawing, defs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--editor", type=Path, default=Path(__file__).resolve().parents[3]/"video-editor-service")
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()
    if args.output.exists() and not args.refresh:
        parser.error("Library already exists; use --refresh only for this generated test library.")
    args.output.mkdir(parents=True, exist_ok=True)
    metadata = {"source": "Reels-only native SVG: Inès and Adam", "files": {}, "characters": {},
                "joints": {"neck": [244, 375], "elbow": [38, 680]},
                "placement": {"body": [0, 300], "head": [0, 0], "forearm": [-5, 650], "mouth": [237, 307]},
                "body_width": 450, "rest_hand_y": 895}

    def save(name, source):
        ET.fromstring(source)
        target = args.output / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(source)
        document = ET.fromstring(source)
        metadata["files"][name] = {"width": float(document.get("width")), "height": float(document.get("height")),
                                   "viewBox": [float(v) for v in document.get("viewBox").split()],
                                   "sha256": hashlib.sha256(source.encode()).hexdigest()}

    for name, profile in PROFILES.items():
        save(f"{name}/head.svg", head(name))
        metadata["characters"][name] = {"label": profile["label"], "head": f"{name}/head.svg", "eyes": profile["eyes"],
                                         "iris": profile["iris"], "brow": "#503831" if name == "ines" else "#44352e", "outfits": {}}
        for kind in ("casual", "teacher", "police"):
            stem = f"{name}/{kind}"
            save(stem+"-body.svg", body(name, kind))
            save(stem+"-arm-rest.svg", arm(name, kind))
            save(stem+"-arm-open.svg", arm(name, kind, True))
            metadata["characters"][name]["outfits"][kind] = {"body": stem+"-body.svg", "arm": stem+"-arm-rest.svg",
                                                              "open": stem+"-arm-open.svg", "color": profile["clothes"][kind]}
        for shape in ("rest", "shut", "teeth", "round", "hush", "wide", "soft", "narrow", "open", "smile"):
            save(f"{name}/mouth-{shape}.svg", mouth(name, shape))
    for name in ("casual", "teacher", "police"):
        save(f"rooms/{name}.svg", room(name))
    metadata["source_hashes"] = {name: hashlib.sha256((Path(__file__).parent/name).read_bytes()).hexdigest()
                                 for name in ("reels_art.py", "export.py")}
    metadata["podcast_hashes"] = {name: hashlib.sha256((args.editor/"studio"/name).read_bytes()).hexdigest()
                                  for name in ("hosts.py", "wardrobe.py", "performance.py")}
    (args.output/"manifest.json").write_text(json.dumps(metadata, indent=2)+"\n")
    print(json.dumps({"characters": 2, "outfits_per_character": 3, "native_svg_files": len(metadata["files"]), "output": str(args.output)}))


if __name__ == "__main__":
    main()
