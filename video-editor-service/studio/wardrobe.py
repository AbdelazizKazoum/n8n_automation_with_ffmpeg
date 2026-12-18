"""Outfit details in the existing host coordinates. Only validated RGB values enter SVG."""
import re
from .vector import gradient


def shade(color,k):
    if not isinstance(color,str) or not re.fullmatch("#[0-9a-fA-F]{6}",color):
        raise ValueError("Invalid garment color")
    def value(i):
        channel=int(color[i:i+2],16)
        return round(channel*k if k<=1 else channel+(255-channel)*(k-1))
    return "#"+"".join(f"{value(i):02x}" for i in (1,3,5))


def fabric(color):
    return gradient("cloth",[shade(color,k)[1:] for k in (.34,.67,1,1.36)])


def collar(kind,color):
    shadow=shade(color,.52)
    edge=shade(color,1.35)
    fold=shade(color,.82)
    if kind=="blazer":
        return f'''
        <path d="M160 412Q240 490 325 413L297 665H192Z" fill="#fff3da"/>
        <path d="M166 397L99 450L145 490L114 521L247 664Z M321 398L398 457L361 486L389 515L257 664Z" fill="{shadow}"/>
        <path d="M166 395L121 451L165 485L134 517L247 664Z M320 399L374 456L340 486L370 515L257 664Z" fill="url(#cloth)" stroke="{edge}" stroke-width="4"/>
        <path d="M340 573l69 -13" stroke="{shadow}" stroke-width="8"/>
        <path d="M349 567l13 -24 17 15 14 -13 9 12" fill="#ffe6bc"/>'''
    if kind in ("shirt","polo"):
        contrast="#fff0d2" if kind=="polo" else edge
        return f'''
        <path d="M151 421L252 487L337 422L314 625H195Z" fill="{fold}"/>
        <path d="M247 476V658" stroke="{shadow}" stroke-width="14"/>
        <path d="M165 389L122 444L168 530L248 472Z M316 390L370 444L323 530L251 472Z" fill="{contrast}" stroke="{shadow}" stroke-width="4"/>
        <path d="M168 528L249 475L323 528" stroke="{color}" stroke-width="5" fill="none"/>
        <circle cx="248" cy="511" r="6" fill="#fff8e3"/><circle cx="248" cy="560" r="6" fill="#fff8e3"/>
        <path d="M337 540l73 -7v55l-31 21 -41 -12Z" fill="{fold}" stroke="{shadow}" stroke-width="3"/>
        <path d="M338 546l71 -7" stroke="{edge}" stroke-width="5"/>'''
    if kind=="hoodie":
        return f'''
        <path d="M136 374Q31 345 16 461Q91 545 239 505Q402 562 467 448Q444 352 337 381L316 429Q252 482 155 420Z" fill="{shadow}"/>
        <path d="M84 389Q151 464 243 489Q348 476 402 394L451 452Q363 561 234 515Q129 532 38 446Z" fill="{fold}" stroke="{edge}" stroke-width="6"/>
        <path d="M171 498L185 601M326 503L315 620" stroke="#ffe7bc" stroke-width="8"/>
        <path d="M185 600v18M315 617v18" stroke="url(#copper)" stroke-width="11"/>
        <path d="M197 498Q240 519 282 496" stroke="{shadow}" stroke-width="5" fill="none"/>'''
    return f'''
    <path d="M149 395Q247 474 329 402L351 431Q248 533 130 418Z" fill="{shadow}"/>
    <path d="M142 412Q237 494 338 421" fill="none" stroke="{edge}" stroke-dasharray="2 8" stroke-width="16"/>
    <path d="M76 460Q154 492 173 561M405 460L337 546" fill="none" stroke="{shadow}" stroke-width="6"/>
    <path d="M174 529L219 564L260 535L306 565L339 540" stroke="{edge}" stroke-width="6" fill="none" opacity=".7"/>'''


def tied_hair(kind):
    back='''<path d="M99 301Q35 189 100 98Q169 1 275 26Q405 28 397 187L305 131L124 310Z" fill="url(#hair)"/>'''
    if kind=="bun":
        back='''<ellipse cx="93" cy="99" rx="83" ry="82" fill="url(#hair)"/>
        <path d="M24 117Q26 17 119 38Q61 52 45 121M42 146Q103 42 158 102" fill="none" stroke="#bd684a" stroke-width="6"/>
        <path d="M90 181L145 62" stroke="url(#copper)" stroke-width="14"/>'''+back
    else:
        back='''<path d="M136 105Q2 42 22 217Q52 326 4 423Q131 365 98 232L129 164Z" fill="url(#hair)"/>
        <path d="M80 121Q15 106 46 258Q58 330 39 367" fill="none" stroke="#a65743" stroke-width="10"/>
        <path d="M88 97L83 176" stroke="url(#copper)" stroke-width="21"/>'''+back
    fringe='''<path d="M151 269Q58 208 91 131Q131 30 248 29Q374 15 400 184Q360 168 316 101Q284 160 184 177L154 260Z" fill="url(#hair)"/>
    <path d="M114 157Q151 48 298 53Q208 105 114 157M204 148Q285 117 303 74Q311 134 204 148M329 64Q368 78 389 153Z" fill="#c66d47" opacity=".72"/>
    <path d="M164 156Q149 206 174 258" fill="none" stroke="#6d3531" stroke-width="10"/>'''
    return back,fringe


def mens_hair(kind,original):
    beard=original[original.index('<path d="M137 267'):]
    if kind=="swept":
        cut='''<path d="M104 269L86 139Q78 69 149 68Q178 14 299 11Q370 11 439 60Q439 137 351 158Q309 165 248 125L159 185L143 278Z" fill="url(#hair)"/>
        <path d="M135 123Q172 28 323 33L397 62Q307 39 256 85Q182 131 135 123M250 109Q388 32 420 74Q395 146 250 109" fill="#70504a"/>
        <path d="M201 83Q284 10 385 57M316 124Q390 119 418 76" stroke="#c37a53" stroke-width="5" fill="none"/>'''
    else:
        cut='''<path d="M98 262Q78 159 117 107Q143 40 249 39Q385 30 398 163Q347 120 304 122L209 117L160 166L139 264Z" fill="url(#hair)"/>
        <path d="M111 181L150 119Q215 53 355 87L314 105L218 99Z" fill="#151c2a"/>
        <path d="M195 75Q283 27 369 94M152 105Q199 43 290 59" fill="none" stroke="#8a5643" stroke-width="6"/>'''
    return cut+beard
