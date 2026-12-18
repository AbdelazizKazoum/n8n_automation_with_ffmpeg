"""Painted café set, serving props and moving background details."""
from functools import lru_cache
from math import sin, cos, pi
from PIL import ImageDraw
from art import label
from .vector import layer, gradient
from .decor import city

CREAM = "#fff1cf"
CORAL = "#ce5143"
GOLD = "#ffc777"
INK = "#172638"


@lru_cache(2)
def terrace(wide):
    defs = gradient("sky",["67b4c4","fde5b1","fff3d8","feab83"],True)
    defs += gradient("sunset",["fff7d3","fcd19f"],radial=True)
    defs += gradient("counter",["db8c52","8b4334","542833"],True)
    defs += gradient("tiles",["174246","357465","174246"])
    svg = city()+'''
    <rect x="0" y="0" width="590" height="710" fill="url(#tiles)"/>
    <rect x="1330" y="0" width="590" height="710" fill="url(#tiles)"/>'''
    for dx in [0,1330]:
        svg += f'<g transform="translate({dx},0)">'
        for y in range(80,702,54):
            svg += f'<path d="M0 {y}h590" stroke="#082d36" opacity=".6" stroke-width="4"/>'
            for x in range((y//54%2)*60,590,120):
                svg += f'<path d="M{x} {y}v52" stroke="#082d36" opacity=".6" stroke-width="4"/>'
        svg+='</g>'
    for j in range(20):
        x=j*96
        c = CORAL if j%2==0 else CREAM
        svg+=f'<path d="M{x} 0h96v76q-48 63 -96 0Z" fill="{c}"/>'
    for x in [587,1333]:
        svg+=f'<path d="M{x} 85V702" stroke="#61332d" stroke-width="26"/><path d="M{x} 90V703" stroke="#f2ac64" stroke-width="9"/>'
    for x in [145,1775]:
        svg+=f'''<path d="M{x} 84v166" stroke="#152933" stroke-width="8"/>
        <circle cx="{x}" cy="247" r="57" fill="#ffecb2"/>
        <path d="M{x-23} 192h46" stroke="#df9657" stroke-width="20"/>'''
    svg+='''
    <path d="M0 656H1920V827H0Z" fill="#102f35"/>
    <path d="M0 680H1920V829H0Z" fill="url(#counter)"/>
    <path d="M0 682H1920M0 798H1920" stroke="#f3b260" stroke-width="8"/>
    <rect x="671" y="106" width="578" height="89" rx="42" fill="#143338" stroke="#efbb76" stroke-width="5"/>'''
    if not wide:
        svg=svg.split('<rect x="671"')[0]
        return layer(1920,830,svg,defs).convert("RGB")
    im=layer(1920,830,svg,defs).convert("RGB")
    label(ImageDraw.Draw(im),(960,148),"Café de la Gare",50,CREAM,"HeavyItalic")
    return im


@lru_cache(12)
def prop(kind, size):
    defs = gradient("pastry",["bd4d25","ffb541","ffdb74","d66421"])
    defs += gradient("glaze",["d28453","ffdf97","fff6bd","d97824"])
    defs += gradient("cup",["ceae94","fffae6","ffdaaf"])
    defs += gradient("sleeve",["164344","21796d","155457"])
    svg = '<ellipse cx="200" cy="285" rx="166" ry="19" fill="#5e3331" opacity=".19"/>'
    if kind=="croissant":
        svg+='''<ellipse cx="198" cy="247" rx="183" ry="46" fill="url(#cup)"/>
        <ellipse cx="198" cy="244" rx="160" ry="33" fill="#d5a071"/>
        <path d="M60 263Q4 200 63 136Q193 14 337 135Q398 206 336 266L279 212Q205 174 123 213L60 263Z" fill="#ad4126"/>
        <path d="M55 252Q27 204 56 161L118 208Q85 216 55 252 M342 251Q314 210 282 208L337 154Q373 201 342 251" fill="url(#pastry)"/>
        <path d="M47 161Q66 102 120 108L163 196Q112 221 102 223Z M284 105Q342 109 352 163L300 222L237 196Z" fill="url(#glaze)" stroke="#c05a23" stroke-width="5"/>
        <path d="M104 109Q118 56 163 82L188 195L140 207Z M296 112Q277 56 237 82L212 195L260 207Z" fill="url(#pastry)" stroke="#cd6424" stroke-width="6"/>
        <path d="M144 75Q199 42 259 79L230 199Q196 215 172 198Z" fill="url(#glaze)" stroke="#ba5223" stroke-width="5"/>
        <path d="M165 110Q200 91 240 111M169 128Q201 106 234 130M177 153Q199 134 229 153M70 154L110 194 M332 152L296 193" fill="none" stroke="#d98323" stroke-width="5"/>'''
    elif kind=="takeaway":
        svg+='''<path d="M89 47H311L273 279Q201 296 126 279Z" fill="url(#cup)"/>
        <path d="M96 113Q189 128 303 114L284 228Q199 245 114 228Z" fill="url(#sleeve)"/>
        <path d="M69 74L78 41H96L108 14H292L305 41H320L331 74Q214 87 69 74" fill="#1b2a32"/>
        <path d="M90 51H308" stroke="#495367" stroke-width="6"/>'''
    elif kind=="rush":
        svg+='''<rect x="48" y="27" width="305" height="223" rx="68" fill="#205754"/>
        <rect x="73" y="81" width="254" height="86" rx="15" fill="#ffecd0"/>
        <path d="M200 80V169M97 237L58 297M297 237L342 297" stroke="#182e35" stroke-width="17"/>
        <path d="M63 187H337" stroke="#ec7252" stroke-width="17"/>
        <path d="M156 55H247" stroke="#fff4cc" stroke-width="8"/>
        <circle cx="108" cy="218" r="16" fill="#ffd568"/><circle cx="292" cy="218" r="16" fill="#ffd568"/>'''
    else:
        svg+='''<ellipse cx="198" cy="262" rx="184" ry="37" fill="url(#cup)"/>
        <ellipse cx="196" cy="255" rx="138" ry="18" fill="#9f6140"/>
        <path d="M297 110C409 47 379 223 286 212" fill="none" stroke="#e1b893" stroke-width="27"/>
        <path d="M63 85H312Q321 263 190 261Q64 264 63 85" fill="url(#cup)"/>
        <ellipse cx="187" cy="83" rx="125" ry="32" fill="#fff3d6"/>
        <ellipse cx="187" cy="87" rx="111" ry="23" fill="#67362e"/>
        <ellipse cx="187" cy="88" rx="96" ry="16" fill="#3f2525"/>
        <path d="M90 140Q201 172 288 140" stroke="#bf7136" fill="none" stroke-width="6"/>
        <circle cx="199" cy="199" r="38" fill="#185755"/>'''
    if kind in ("table","takeaway"):
        for i,h in enumerate([12,24,41,24,12]):
            svg+=f'<path d="M{179+i*10} {189-h/2}v{h}" stroke="#ffd691" stroke-width="6"/>'
    return layer(400,320,svg,defs).resize((size,round(size*.8)),3)


def steam(d,x,y,now,scale=1):
    for j in range(3):
        q=(now*.43+j*.33)%1
        pts=[]
        for i in range(18):
            a=q*7+i*.21
            pts.append((x+scale*(17*(j-1)+8*sin(a)),y-scale*(q*88+i*2)))
        d.line(pts,fill=(255,243,223,int(142*sin(pi*q))),width=max(2,round(4*scale)))


def air(im, now, outdoors):
    d=ImageDraw.Draw(im,"RGBA")
    if not outdoors:
        for x in [105,1815]: steam(d,x,657,now+x/81)
    for j in range(3):
        x=727+((now*29+j*48)%459)
        y=258+j*18+sin(now+j)*9
        flap=8*sin(now*5+j)
        d.line([(x-11,y+flap),(x,y+4),(x+11,y+flap)],fill=(59,48,68,150),width=3)


def serving(im,now):
    for item,x,size in [("table",750,215),("croissant",954,232)]:
        art=prop(item,size)
        im.paste(art,(x,778-art.height),art)
    steam(ImageDraw.Draw(im,"RGBA"),850,645,now,1.35)
