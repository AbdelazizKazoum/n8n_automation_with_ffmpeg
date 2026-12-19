"""Articulated portrait layers. Both rigs face inward from the edges of the desk."""
from functools import lru_cache
from math import sin, pi
from PIL import Image, ImageOps

from .vector import gradient, layer
from .wardrobe import shade, fabric, collar, tied_hair, mens_hair

def palette(lucas,color=None):
    return ''.join([
        gradient("face", ["9d513f","d9855d","f9b67d"] if lucas else ["d77961","ffb58d","ffe1ad"]),
        gradient("neck", ["833f35","bf6746","e79766"] if lucas else ["ac493e","eb856b","ffbe8b"]),
        gradient("hair", ["101926","243042","452f31"] if lucas else ["2a1726","592933","a94c35"]),
        fabric(color) if color else gradient("cloth", ["0c2532","15545a","288989","61ba9b"] if lucas else ["83283a","c44043","f36954","ffa671"]),
        gradient("copper", ["a95334","ffc077","fff2ba","c07941"]),
        gradient("cans", ["0b1723","334355","121a26"]),
        gradient("blush", ["ed724f","ffb48a"], radial=True),
    ])


@lru_cache(20)
def body(lucas,outfit=None,color=None):
    seam = "#16474b" if lucas else "#b63b40"
    light = "#57b498" if lucas else "#ff9773"
    if color:
        seam,light=shade(color,.62),shade(color,1.28)
    svg = f'''
    <rect x="-35" y="403" rx="99" width="479" height="392" fill="#191827"/>
    <path d="M-16 705 Q-29 447 76 443 L187 397 H304 L410 441 Q467 453 481 546 L526 715Z" fill="url(#cloth)"/>
    <path d="M-15 705L-7 546 Q17 443 130 443 Q51 486 90 580 L126 692Z" fill="{seam}"/>
    <path d="M97 518 Q145 623 125 681 L91 713 M389 518 Q361 633 418 693 L465 693" fill="{seam}" opacity=".75"/>
    <path d="M317 413 Q471 457 475 526" fill="none" stroke="{light}" stroke-width="6"/>
    <path d="M189 294 Q195 385 166 417 Q202 516 315 461 L326 421 Q294 403 302 333Z" fill="url(#neck)"/>
    <path d="M184 334 L305 351 L303 395 Q257 398 211 452 L177 418Z" fill="#6f2930" opacity=".37"/>'''
    if outfit:
        svg += collar(outfit,color)
    elif lucas:
        svg += '''
        <path d="M154 399Q222 464 319 414L344 440Q238 536 136 423Z" fill="#0f3440"/>
        <path d="M143 421Q247 498 342 433" fill="none" stroke="#57ae94" stroke-width="5"/>
        <path d="M85 440 Q149 458 195 558 M377 448L338 510" fill="none" stroke="#103941" stroke-width="5"/>
        <path d="M153 409Q237 486 331 428" stroke="#358682" stroke-dasharray="2 7" stroke-width="14" fill="none"/>
        '''
    else:
        svg += '''
        <path d="M164 421 L277 465 L329 421 L332 679 L160 681Z" fill="#fff1d1"/>
        <path d="M150 397L104 446L129 498L99 522L233 692L195 483Z" fill="#e05448"/>
        <path d="M154 391 Q235 469 270 671 L127 509 L162 491 L106 458Z" fill="url(#cloth)" stroke="#ff8862" stroke-width="4"/>
        <path d="M321 401 Q367 516 279 671 L401 525L369 502 L409 482 Z" fill="#ff8968"/>
        <path d="M186 409 Q217 470 279 494 Q322 459 313 407" stroke="#ffcd7c" stroke-width="4" fill="none"/>
        <ellipse cx="280" cy="506" rx="11" ry="15" fill="url(#copper)"/>
        '''
    return layer(675,356,svg, palette(lucas,color),(-115,300))


EMMA_HAIR = '''
<path d="M117 201 Q103 96 214 59 Q334 30 378 117 L402 244 Q450 371 410 429 Q389 467 426 490 Q339 521 320 413 L307 300Z" fill="url(#hair)"/>
<path d="M120 324 Q43 226 90 119 Q126 24 258 26 Q341 10 375 90 Q267 85 201 231Z" fill="url(#hair)"/>
'''
EMMA_FRINGE = '''
<path d="M322 93 Q329 139 299 167 Q252 212 185 209 Q204 197 205 175 Q148 241 180 323 Q227 420 177 492 Q138 544 178 565 Q61 565 59 472 Q48 434 77 367 C111 300 25 219 100 102 Q175 16 280 39 Q374 10 407 144 Q412 177 403 198 Q357 188 322 93" fill="url(#hair)"/>
<path d="M320 81 Q305 173 204 188 Q277 149 276 108 Q222 172 151 182 Q229 54 320 81 M335 72 Q393 84 398 165 Q371 144 335 72" fill="#bc5a3a" opacity=".68"/>
<path d="M147 299 C168 380 229 405 164 491 Q147 516 150 542 Q84 468 147 412 Q169 382 147 299" fill="#793436"/>
<path d="M161 141Q236 43 300 70 M270 118Q244 153 203 161 M361 71Q411 118 405 176 M152 360Q215 441 156 482" stroke="#f39656" stroke-width="4" opacity=".66" fill="none"/>
<path d="M93 358 C74 417 -11 477 90 536 Q21 477 102 416" fill="#3a1e29"/>
'''
LUCAS_HAIR = '''
<path d="M100 293 C83 207 54 182 98 125 Q98 58 165 53 Q192 0 242 31 Q287 -6 340 37 Q397 20 403 72 Q464 116 397 164 Q412 137 379 136 Q289 174 234 126 Q209 155 175 157 L147 281Z" fill="url(#hair)"/>
<path d="M113 144 Q139 81 194 100 Q235 119 255 85 Q302 126 366 98 Q316 162 253 124 Q225 147 183 138 L144 268Z" fill="#171c2b"/>
<path d="M130 99 Q152 43 219 61 Q284 1 343 57 Q391 30 410 89 Q344 43 326 93 Q284 62 262 85 Q196 60 182 94Z" fill="#554044"/>
<path d="M391 63 Q423 89 405 125 M275 40 Q315 28 341 58 M216 60Q244 24 270 48" stroke="#ab6444" stroke-width="6" fill="none"/>
<path d="M137 267 Q166 295 196 313 Q215 320 235 317 Q262 307 277 319 Q262 319 249 349 Q254 373 296 375 Q333 370 329 331 L318 319 Q357 336 377 298 Q377 342 357 364 L330 399 Q311 417 263 404 Q168 369 147 323Z" fill="#332732"/>
<path d="M161 315 Q210 376 285 392 L328 389 Q296 432 207 379Z" fill="#1a202d"/>
<path d="M247 323 Q276 300 300 314 Q329 307 341 327 L312 321 L298 324 Q281 319 247 323" fill="#3a2932"/>
'''
CANS = '''
<path d="M108 240 C71 3 307 -41 380 120" stroke="#141827" stroke-width="28" fill="none"/>
<path d="M94 206 C80 40 257 -50 361 80" stroke="url(#copper)" stroke-width="6" fill="none"/>
<g transform="rotate(-9 109 252)">
<rect x="83" y="175" width="81" height="147" rx="36" fill="#0f1826"/>
<rect x="68" y="181" width="84" height="139" rx="38" fill="url(#copper)"/>
<rect x="59" y="187" width="83" height="127" rx="36" fill="url(#cans)"/>
<ellipse cx="98" cy="251" rx="29" ry="43" fill="#152333" stroke="#9b6e53" stroke-width="2"/>
<path d="M85 247v8 M92 241v19 M99 233v34 M106 243v15 M113 246v9" fill="none" stroke="#ffd282" stroke-width="4"/>
</g>'''


@lru_cache(16)
def portrait(lucas, headphones=True,hair=None,earrings=True):
    back,fringe=tied_hair(hair) if hair in ("ponytail","bun") else (EMMA_HAIR,EMMA_FRINGE)
    svg = '' if lucas else back
    svg += '''
    <path d="M137 247 Q113 121 222 73 Q357 47 386 170 Q403 209 385 253 Q395 304 368 339 Q330 410 291 399 Q180 381 144 291Z" fill="url(#face)"/>
    <path d="M137 191 Q175 138 241 133 Q187 186 181 261 Q180 341 265 391 Q173 367 137 286Z" fill="#943b3e" opacity=".32"/>
    <path d="M378 157 Q399 218 382 247 Q401 314 335 376" fill="none" stroke="#ffce8f" stroke-width="6"/>
    <path d="M301 218 Q307 264 328 278 Q317 297 291 287 Q314 286 301 218" fill="#aa503f" opacity=".55"/>
    <path d="M321 278Q317 289 300 286 M278 286Q274 279 284 276" fill="none" stroke="#813533" stroke-width="3"/>
    <path d="M311 265L319 276" stroke="#ffdb9a" stroke-width="5"/>'''
    if not lucas:
        svg += '''
        <ellipse cx="221" cy="277" rx="46" ry="28" fill="url(#blush)" opacity=".46"/>
        <path d="M215 265h1M232 277h1M211 280h1 M246 266h1 M358 268h1 M367 262h1" stroke="#b05c43" stroke-width="4"/>
        <path d="M191 191Q223 168 263 194 M320 191Q343 178 373 186" stroke="#9f4336" stroke-width="5" opacity=".35" fill="none"/>
        ''' + fringe
    else:
        svg += mens_hair(hair,LUCAS_HAIR) if hair in ("short","swept") else LUCAS_HAIR
    if headphones:
        svg += CANS
    else:
        svg += """<path d="M161 217Q120 191 119 244 Q123 302 165 298" fill="url(#face)"/>
        <path d="M136 266Q122 219 151 234L154 259L145 271" fill="none" stroke="#9a503d" stroke-width="5"/>"""
        if not lucas:
            svg += '<path d="M125 110Q96 155 111 222Q63 203 106 131" fill="#512731"/>'
            if earrings:
                svg += '<path d="M157 293v16" stroke="#f8cb79" stroke-width="6"/>'
    if not lucas and earrings:
        svg += '<ellipse cx="160" cy="320" rx="14" ry="23" fill="none" stroke="url(#copper)" stroke-width="6"/>'
    return layer(470,579,svg,palette(lucas))


@lru_cache(128)
def expression(lucas, closed, lift, gaze, glasses=None, openness=1, asymmetric=False):
    iris = "#815234" if lucas else "#276361"
    svg = ''
    for i,(x,scale) in enumerate([(233,1),(349,.78)]):
        y = 230
        raised = lift*(.82 if asymmetric and i else 1)
        svg += f'<g transform="translate({x},{y}) scale({scale},1)">'
        svg += f'<path d="M-42 {-27-raised} Q-22 {-49-raised} 30 {-35-raised} Q40 {-28-raised} 30 {-25-raised} Q-16 {-35-raised} -42 {-27-raised}" fill="#37202b"/>'
        if closed or openness <= .07:
            svg += '<path d="M-35 -2 Q-2 17 31 -2" fill="none" stroke="#321f29" stroke-width="5"/>'
        else:
            if openness != 1:
                svg += f'<g transform="scale(1,{openness})">'
            svg += f'''
            <path d="M-33 0 Q-8 -31 31 2 Q4 28 -33 0" fill="#fff6df"/>
            <g transform="translate({gaze} 0)">
            <circle r="14" fill="#27222e"/><circle r="12" fill="{iris}"/>
            <circle r="8" fill="#171827"/><circle cx="5" cy="-6" r="4" fill="#fffdf5"/>
            <circle cx="-5" cy="5" r="1.8" fill="#fac47e"/></g>
            <path d="M-40 -8 Q-30 -5 -26 -9 Q0 -27 32 2 Q-2 -18 -29 4Z" fill="#2a1d27"/>
            <path d="M-24 12Q-9 21 8 16" fill="none" stroke="#ae604f" stroke-width="2"/>'''
            if openness != 1:
                svg += '</g>'
        svg += '</g>'
    if (lucas if glasses is None else glasses):
        svg += '''
        <g stroke="#192436" stroke-width="6" fill="none"><ellipse cx="233" cy="231" rx="52" ry="44"/>
        <ellipse cx="351" cy="231" rx="43" ry="43"/>
        <path d="M285 222Q295 213 308 222 M181 217L139 208"/></g>
        <path d="M194 214Q208 189 237 193 M319 213Q324 198 351 193" stroke="#fff7d0" stroke-width="4" fill="none" opacity=".56"/>'''
    return layer(275,123,svg,origin=(127,161))


@lru_cache(32)
def lips(lucas, opening, rounded):
    w = 25 if rounded else 44
    h = opening * 4
    top = "#8c3a3c" if lucas else "#a93343"
    lower = "#b45445" if lucas else "#ec5a56"
    svg = f'''<g transform="translate(294,331) rotate(3) scale({w/44},1)">
        <path d="M-47 -6 Q-18 -12 -4 -9 Q5 -13 42 -6 Q3 {22+h} -47 -6" fill="{top}"/>
        <path d="M-43 -5 Q-5 {7+h} 41 -6 Q-4 {35+h} -43 -5" fill="{lower}"/>'''
    if opening:
        svg += f'''<path d="M-40 -5 Q-6 -3 38 -5 Q2 {12+h*1.6} -40 -5" fill="#54202b"/>
        <path d="M-34 -5 Q-5 -2 34 -5 Q3 10 -34 -5" fill="#fff5da"/>'''
        if opening > 2:
            svg += f'<path d="M-18 {h-3} Q-4 {h-11} 14 {h-3} Q-2 {h+5} -18 {h-3}" fill="#d55c63"/>'
    else:
        svg += '<path d="M-47 -6Q-8 9 42 -6" fill="none" stroke="#782b38" stroke-width="3"/>'
    return layer(110,66,svg+'</g>',origin=(237,307))


@lru_cache(24)
def arm(lucas, point=False,color=None,watch=False):
    # The elbow is the pivot of the movable forearm, at (95, 213).
    detail = "#934737" if lucas else "#d27859"
    cuff = shade(color,.85) if color else ("#196368" if lucas else "#ed6153")
    svg = f'''
    <path d="M246 153L317 151Q352 147 372 133Q392 118 401 126Q407 133 380 151L441 164Q455 171 448 180Q468 189 458 197Q473 202 460 212L443 214Q455 227 434 229L344 215L304 207L251 211Z" fill="url(#face)"/>
    <path d="M448 180L393 167M457 197L388 185M444 214L383 201" stroke="{detail}" stroke-width="3" fill="none"/>
    <path d="M31 164 Q51 122 118 130 L277 137 Q312 173 283 227 L90 257 Q-2 257 31 164" fill="url(#cloth)"/>
    <path d="M48 246Q113 219 227 215L265 232L76 258Z" fill="{detail}" opacity=".25"/>
    <path d="M68 146Q141 121 264 146" fill="none" stroke="{cuff}" stroke-width="9"/>
    <path d="M251 137Q267 184 245 233L292 228Q316 180 292 137Z" fill="{cuff}"/>
    <path d="M287 141Q306 180 286 224" fill="none" stroke="#ffd3a5" opacity=".53" stroke-width="4"/>'''
    if point:
        svg = '''<path d="M240 158L320 149Q340 123 365 124L428 88Q448 85 443 103L390 144Q423 145 418 164Q432 173 418 186Q417 210 401 211Q389 229 358 210L296 209L239 198Z" fill="url(#face)"/>
        <path d="M390 144L369 152Q353 173 383 166L416 162 M380 168Q368 185 387 186H415M386 187Q379 205 405 207" fill="none" stroke="#b46350" stroke-width="3"/>''' + svg[svg.index('<path d="M31 164'):]
    if not lucas:
        svg += '<circle cx="274" cy="203" r="9" fill="url(#copper)"/>'
    if lucas and watch:
        svg += '<path d="M288 147Q306 175 287 222" fill="none" stroke="#382631" stroke-width="24"/><circle cx="297" cy="180" r="23" fill="#152536" stroke="url(#copper)" stroke-width="6"/><path d="M285 175L297 180L307 167" fill="none" stroke="#ffdfa1" stroke-width="4"/>'
    return layer(490,287,svg,palette(lucas,color))


@lru_cache(40)
def gesture(lucas, angle):
    return arm(lucas).rotate(angle, Image.Resampling.BICUBIC, center=(95,213))


def place(im, part, x, y, right):
    if right:
        x = im.width - part.width - x
        part = ImageOps.mirror(part)
    im.paste(part,(int(x),int(y)),part)


def perform(im, right, now, level, active, rounded, focus=False, response=0):
    phase = now + right*1.78
    # Nods, small gaze changes, eyelids and a deliberate forearm gesture.
    beat = (phase + .24*sin(phase*1.34)) % 3.73
    nod = sin(pi*min(1, beat/.72))**2
    blink = (phase+.39*sin(phase*1.7))%3.52 < .115
    lift = 6 if (active and beat < 1.15) or response > .3 else 0
    gaze = 0 if focus or phase%6.8 < 1.6 else 6
    opening = min(5, int(level*5.3+.42)) if active else 0
    face = portrait(right).copy()
    for piece,pos in [(expression(right,blink,lift,gaze),(127,161)),
                      (lips(right,opening,rounded and opening>0),(237,307))]:
        face.alpha_composite(piece,pos)
    angle = round(1.8*sin(1.8*phase) - (2 if active else 4)*nod - 4*response, 1)
    face = face.rotate(angle, Image.Resampling.BILINEAR, center=(240,371))
    breath = round(2*sin(phase*2.35))
    x,y = 189,43+breath
    place(im,body(right),x-115,y+300,right)
    place(im,face,x,y+round(3*nod),right)
    # Ease in and out to keep the wrist above the desk.
    pos = (phase % (7.7 if right else 6.8))-1.0
    rise = sin(pi*pos/2.5)**2 if 0 < pos < 2.5 else 0
    pose = max((18 if active else 10)*rise, 18*response)
    place(im,gesture(right,round(pose)),x-57,510,right)
