"""Quiet, concrete cutaways drawn with the existing studio palette and SVG layers."""
from functools import lru_cache
from PIL import Image, ImageDraw
from art import label
from .renderer import INK, PAPER, GOLD, MINT, CORAL
from .vector import layer
from .podcast import icon
from .story import scene_art


LABELS = {
    "pizza": ("Une pizza", "A pizza"), "parcel": ("Un carton", "A box"),
    "remote": ("La télécommande", "The remote control"),
    "phone": ("Le téléphone", "The phone"), "screen": ("Un écran", "A screen"),
    "train": ("À la gare", "At the station"), "shop": ("Les courses", "Shopping"),
    "weather": ("La météo", "The weather"), "map": ("Une adresse", "An address"),
    "coffee": ("Un café", "A coffee"), "book": ("Un livre", "A book"),
    "clock": ("L’heure", "The time"),
}

ART = {
    "pizza": '''<ellipse cx="400" cy="391" rx="307" ry="79" fill="#126c65"/>
      <ellipse cx="400" cy="369" rx="295" ry="78" fill="#fff1d9"/>
      <ellipse cx="400" cy="306" rx="267" ry="113" fill="#bf714b"/>
      <ellipse cx="400" cy="291" rx="267" ry="111" fill="#ffd18b"/>
      <ellipse cx="400" cy="289" rx="239" ry="91" fill="#f2674b"/>
      <ellipse cx="400" cy="287" rx="221" ry="78" fill="#f4bf70"/>
      <g fill="#bc523b"><ellipse cx="280" cy="261" rx="29" ry="18"/>
      <ellipse cx="448" cy="244" rx="29" ry="18"/><ellipse cx="520" cy="302" rx="29" ry="18"/>
      <ellipse cx="360" cy="321" rx="29" ry="18"/></g>
      <path d="M345 240q23-32 42 3q-23 28-42-3M444 315q16-30 38-3q-16 30-38 3" fill="#126c65"/>
      <path d="M400 283L230 365M400 283L627 332M400 283L420 183" stroke="#bf714b" stroke-width="4"/>''',
    "parcel": '''<path d="M154 201L402 127L656 201L411 286Z" fill="#ffd18b"/>
      <path d="M154 201V384L411 471V286Z" fill="#cc8b59"/>
      <path d="M411 286L656 201V384L411 471Z" fill="#a96746"/>
      <path d="M260 168L516 251V354L560 338V236L306 154Z" fill="#fff1d9"/>
      <rect x="209" y="284" width="128" height="77" rx="8" fill="#fff1d9"/>
      <path d="M232 307L306 329M232 327L284 343" stroke="#126c65" stroke-width="7"/>
      <path d="M154 201L411 286L656 201M411 286V471" fill="none" stroke="#754d3e" stroke-width="5"/>''',
    "remote": '''<rect x="289" y="84" width="216" height="393" rx="64" fill="#111f33"/>
      <rect x="306" y="98" width="182" height="362" rx="51" fill="#36405a"/>
      <circle cx="345" cy="140" r="17" fill="#ff947f"/>
      <circle cx="397" cy="247" r="58" fill="#85dfc7"/>
      <circle cx="397" cy="247" r="27" fill="#192d42"/>
      <g fill="#fff1d9"><rect x="333" y="342" width="47" height="22" rx="9"/>
      <rect x="410" y="342" width="47" height="22" rx="9"/>
      <rect x="333" y="389" width="47" height="22" rx="9"/>
      <rect x="410" y="389" width="47" height="22" rx="9"/></g>''',
    "screen": '''<rect x="109" y="99" width="582" height="339" rx="26" fill="#111f33"/>
      <rect x="130" y="120" width="540" height="285" rx="12" fill="#36405a"/>
      <path d="M130 322Q290 208 400 292T670 254V405H130Z" fill="#126c65"/>
      <circle cx="542" cy="199" r="38" fill="#ffd18b"/>
      <path d="M354 438L332 480M446 438L468 480" stroke="#111f33" stroke-width="18"/>''',
    "train": '''<rect x="65" y="348" width="670" height="13" rx="5" fill="#ffd18b"/>
      <rect x="92" y="165" width="609" height="184" rx="53" fill="#fff1d9"/>
      <path d="M93 275H700V315H93Z" fill="#ff947f"/>
      <rect x="139" y="194" width="91" height="61" rx="12" fill="#126c65"/>
      <rect x="265" y="194" width="91" height="61" rx="12" fill="#126c65"/>
      <rect x="391" y="194" width="91" height="61" rx="12" fill="#126c65"/>
      <path d="M536 194H638Q674 199 676 255H536Z" fill="#126c65"/>
      <path d="M76 405H726M76 433H726" stroke="#85dfc7" stroke-width="8"/>
      <g fill="#192d42"><circle cx="207" cy="349" r="27"/><circle cx="573" cy="349" r="27"/></g>''',
    "weather": '''<circle cx="321" cy="207" r="102" fill="#ffd18b"/>
      <path d="M321 65V40M321 374V350M180 207H154M487 207H462M220 106L202 88M420 106L440 86"
        stroke="#ffd18b" stroke-width="12"/>
      <path d="M260 327Q209 323 215 278Q216 237 260 231Q268 165 332 168Q393 164 416 219Q472 188 514 229Q580 224 590 281Q600 327 543 327Z" fill="#fff1d9"/>
      <path d="M296 369L275 406M386 369L365 406M476 369L455 406" stroke="#85dfc7" stroke-width="12"/>''',
}


@lru_cache(16)
def artwork(kind):
    if kind in ART:
        return layer(800, 530, ART[kind])
    if kind in ("shop", "map"):
        return icon("place" if kind == "map" else "shop")
    return scene_art(kind)


@lru_cache(16)
def panel(kind):
    im = Image.new("RGB", (960, 794), INK)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((40, 32, 920, 754), 44, "#243751", "#47546a", 3)
    d.ellipse((140, 80, 820, 595), "#31536a")
    # A grounded still life, with a stable horizon and ample empty space.
    d.rounded_rectangle((85, 493, 875, 543), 20, "#a96746")
    item = artwork(kind)
    ratio = min(800 / item.width, 505 / item.height)
    item = item.resize((round(item.width * ratio), round(item.height * ratio)), Image.Resampling.LANCZOS)
    im.paste(item, ((960 - item.width) // 2, 55 + (505 - item.height) // 2), item)
    fr, en = LABELS[kind]
    label(d, (480, 622), fr, 62, PAPER, "Heavy", limit=810)
    label(d, (480, 700), en, 46, MINT, "Medium", limit=810)
    return im


def illustrate_example(kind, t):
    # One gentle entrance per held shot; no loops, shaking or flashing.
    im = panel(kind).copy()
    if t < .4:
        base = Image.new("RGB", im.size, INK)
        im = Image.blend(base, im, .8 + .2 * min(1, t / .4))
    return im
