"""Reels-only SVG artwork. All garments use one connected upper-body template."""


PROFILES = {
    "ines": {"label": "Inès", "skin": ["c78559", "f0b880", "ffdab1"], "hair": ["382c2b", "684337", "95634a"],
             "iris": "#947140", "lip": "#ab5550", "lower_lip": "#d98879",
             "eyes": [{"x": 232, "y": 221, "scale": 1}, {"x": 337, "y": 214, "scale": .76}],
             "clothes": {"casual": "#3d8880", "teacher": "#7b86a9", "police": "#34536c"}},
    "adam": {"label": "Adam", "skin": ["9b6044", "d99768", "f4c58f"], "hair": ["302c2b", "4a3931", "765340"],
             "iris": "#597d85", "lip": "#94504c", "lower_lip": "#bd7865",
             "eyes": [{"x": 232, "y": 221, "scale": 1}, {"x": 337, "y": 214, "scale": .76}],
             "clothes": {"casual": "#bd8c4c", "teacher": "#557b6d", "police": "#34536c"}}
}

BODY_OUTLINE = "M2 1100L8 672Q4 510 94 447L176 409H322L386 440Q442 463 445 605L450 1100Z"


def svg(w, h, drawing, defs="", origin=(0, 0)):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="{origin[0]} {origin[1]} {w} {h}" stroke-linecap="round" '
            f'stroke-linejoin="round"><defs>{defs}</defs>{drawing}</svg>')


def gradient(name, colors):
    return (f'<linearGradient id="{name}" x2="1" y2=".2">' + ''.join(
        f'<stop offset="{i/(len(colors)-1)}" stop-color="#{color}"/>'
        for i, color in enumerate(colors)) + '</linearGradient>')


def shade(color, factor):
    values = [int(color[i:i+2], 16) for i in (1, 3, 5)]
    return "#" + ''.join(f'{round(value*factor if factor<=1 else value+(255-value)*(factor-1)):02x}' for value in values)


def palette(person, color=None):
    profile = PROFILES[person]
    defs = gradient("skin", profile["skin"]) + gradient("hair", profile["hair"])
    if color:
        defs += gradient("cloth", [shade(color, factor)[1:] for factor in (.64, .92, 1.15)])
    return defs


def head(person):
    # Both new faces are painted around the shared neck pivot, not copied portraits.
    if person == "ines":
        back = '''<path d="M122 323Q83 248 103 155Q112 59 229 49Q343 36 397 122Q425 169 412 262L432 382Q420 447 341 446L291 381L149 410Q110 416 105 373Z" fill="url(#hair)"/>'''
        face = '''<path d="M145 174Q147 112 224 94Q316 76 363 142Q394 188 379 247Q389 294 354 348Q323 399 277 410Q212 407 173 363Q141 326 142 266Z" fill="url(#skin)"/>
        <path d="M159 220Q157 310 199 353Q226 386 268 398Q198 390 170 345Q141 304 145 246Z" fill="#b56a49" opacity=".2"/>
        <ellipse cx="217" cy="286" rx="30" ry="18" fill="#df8c68" opacity=".35"/>
        <path d="M298 232Q300 259 320 274Q318 283 304 284" fill="none" stroke="#c17c57" stroke-width="4"/>
        <path d="M302 285L291 282" stroke="#a7624d" stroke-width="3"/>'''
        hair = '''<path d="M118 225Q103 133 158 89Q235 28 326 75Q392 95 407 178Q352 177 308 111Q281 160 225 176Q177 182 154 226L144 300L122 291Z" fill="url(#hair)"/>
        <path d="M135 153Q177 66 268 76Q210 90 174 138L145 203Z" fill="#a87552" opacity=".65"/>
        <path d="M322 102Q379 124 393 166M116 324Q127 390 166 410M383 294Q402 370 375 407" fill="none" stroke="#af7957" stroke-width="5" opacity=".65"/>
        <path d="M160 330Q167 383 201 405L158 425Q122 403 122 371Z" fill="#4c342d"/>'''
    else:
        back = ''
        face = '''<path d="M142 178Q146 114 218 92Q304 73 362 136Q392 183 379 244Q392 294 364 341L330 387Q312 408 275 415Q218 408 177 373Q143 337 140 280Z" fill="url(#skin)"/>
        <path d="M153 230Q156 334 214 376L274 404Q205 393 175 358Q142 319 142 269Z" fill="#995b42" opacity=".23"/>
        <path d="M299 230Q304 264 322 275Q315 285 300 284" fill="none" stroke="#b77b53" stroke-width="4"/>
        <path d="M295 285L286 282M334 363Q313 391 283 396" stroke="#c18a63" stroke-width="3" fill="none"/>'''
        hair = '''<path d="M130 261L109 215Q96 189 112 165Q90 140 116 119Q109 84 146 77Q151 44 187 58Q212 25 246 48Q278 23 305 48Q341 28 357 59Q397 52 399 88Q434 100 413 135Q426 165 393 188Q365 193 350 155Q320 167 299 140Q268 160 243 137Q216 166 188 149L157 191L150 260Z" fill="url(#hair)"/>
        <path d="M134 115Q145 91 167 101M183 79Q206 64 222 83M244 71Q270 52 286 77M312 82Q339 60 355 92M370 114Q399 102 397 130M172 132Q192 115 210 134M266 116Q292 99 310 121" fill="none" stroke="#a07853" stroke-width="6" opacity=".6"/>'''
    ear = '''<path d="M153 237Q114 214 115 259Q117 304 153 306" fill="url(#skin)"/>
    <path d="M134 281Q122 244 140 246L146 269L137 282" fill="none" stroke="#aa6b4d" stroke-width="4"/>'''
    return svg(470, 579, back+face+ear+hair, palette(person))


def body(person, kind):
    color = PROFILES[person]["clothes"][kind]
    dark, light = shade(color, .69), shade(color, 1.28)
    drawing = f'''<path data-part="torso-outline" d="{BODY_OUTLINE}" fill="url(#cloth)"/>
    <path d="M94 447Q30 480 24 604L25 725L96 736Q85 628 123 517" fill="{dark}" opacity=".72"/>
    <path d="M386 440Q432 483 431 594L429 750L391 746Q400 598 365 512" fill="{dark}" opacity=".6"/>
    <path d="M190 300Q202 366 178 409Q224 467 313 425L325 408Q296 386 302 331Z" fill="url(#skin)"/>
    <path d="M199 345Q245 381 304 362L303 393L223 430L180 410Z" fill="#8b513e" opacity=".14"/>
    <path d="M108 451Q138 440 166 440M353 440Q393 451 414 475" fill="none" stroke="{light}" stroke-width="4" opacity=".65"/>'''
    if kind == "teacher":
        drawing += f'''<path d="M177 416Q241 471 317 417L299 725H191Z" fill="#fff1d9"/>
        <path d="M173 403L122 456L155 490L137 522L235 696L207 474Z M321 407L369 462L340 491L359 523L261 695L282 472Z" fill="{dark}"/>
        <path d="M174 407L136 457L169 489L151 519L237 679M320 412L354 462L324 490L344 520L262 678" fill="none" stroke="{light}" stroke-width="4"/>
        <path d="M333 565H386" stroke="{dark}" stroke-width="6"/><circle cx="247" cy="719" r="6" fill="#e9c98b"/>'''
    elif kind == "police":
        drawing += f'''<path d="M180 406L142 449L194 506L247 464L303 508L352 450L319 408L250 455Z" fill="{light}" stroke="{dark}" stroke-width="3"/>
        <path d="M249 473V824" stroke="{dark}" stroke-width="8"/>
        <path d="M90 452L140 432L148 448L100 468Z M354 438L398 455L392 471L348 453Z" fill="#b3bec1"/>
        <path d="M172 546L188 540L204 547L201 569Q189 586 176 571Z" fill="#edc579" stroke="#b48c4e" stroke-width="2"/>
        <path d="M184 550L189 546L194 551L199 554L194 560L195 566L189 563L183 566L184 559L179 555Z" fill="#9b793e"/>
        <path d="M325 554H379V611L350 624L325 611Z" fill="{dark}" opacity=".75"/>
        <path d="M328 565H375" stroke="#d3dbd9" stroke-width="7"/>
        <circle cx="250" cy="520" r="5" fill="#e8d4ab"/><circle cx="250" cy="575" r="5" fill="#e8d4ab"/>'''
    else:
        drawing += f'''<path d="M176 412Q245 471 318 417L327 438Q250 502 163 434Z" fill="{dark}"/>
        <path d="M174 425Q246 484 320 431" fill="none" stroke="{light}" stroke-width="5"/>
        <path d="M349 543V589H380" fill="none" stroke="{dark}" stroke-width="5" opacity=".6"/>'''
    return svg(450, 800, drawing, palette(person, color), (0, 300))


def arm(person, kind, opened=False):
    color = PROFILES[person]["clothes"][kind]
    dark, light = shade(color, .72), shade(color, 1.17)
    # A vertical sleeve has its elbow cap at (38,680), inside the torso's upper sleeve.
    sleeve = f'''<path d="M10 677Q18 655 36 657Q60 658 74 684L104 805Q112 826 100 845L59 854Q40 834 34 807Z" fill="url(#cloth)"/>
    <path d="M16 685Q24 714 33 781L49 833" fill="none" stroke="{dark}" stroke-width="5" opacity=".35"/>
    <path d="M59 807Q81 816 104 808L107 832Q84 846 55 834Z" fill="{dark}"/>
    <path d="M60 816Q82 824 103 818" stroke="{light}" stroke-width="3" fill="none"/>'''
    if opened:
        hand = '''<path d="M63 833L99 831L109 850L130 861Q139 869 132 875L113 865L125 895Q128 904 121 906L109 882L116 916Q118 926 110 926L99 892L103 927Q103 938 95 936L86 898L85 924Q83 935 76 929L68 890L59 866Z" fill="url(#skin)"/>
        <path d="M79 861Q90 871 105 869M86 882L89 899" stroke="#b67a58" stroke-width="2.6" fill="none"/>'''
    else:
        hand = '''<path d="M63 833L99 831L106 850L120 862Q128 871 123 878L112 870L116 912Q117 923 110 923L105 899L107 930Q106 939 99 936L94 903L94 935Q91 943 85 937L81 902L79 929Q75 936 69 929L62 885Q56 869 63 851Z" fill="url(#skin)"/>
        <path d="M81 871L84 895M93 868L97 894M105 867L108 890" stroke="#b67a58" stroke-width="2.5" fill="none"/>'''
    return svg(210, 310, sleeve+hand, palette(person, color), (-5, 650))


def mouth(person, shape):
    profile = PROFILES[person]
    lip, lower = profile["lip"], profile["lower_lip"]
    if shape in ("rest", "shut"):
        drawing = f'<path d="M22 25Q52 {32 if shape=="rest" else 26} 88 24" stroke="{lip}" stroke-width="3.2" fill="none"/><path d="M39 32Q57 39 74 31" stroke="{lower}" stroke-width="3" fill="none"/>'
    elif shape in ("round", "hush"):
        radius = 13 if shape == "round" else 10
        drawing = f'<ellipse cx="57" cy="29" rx="{radius+3}" ry="{radius+5}" fill="{lower}"/><ellipse cx="57" cy="28" rx="{radius-2}" ry="{radius}" fill="#51312e"/><path d="M49 18Q56 15 65 18" stroke="#fff0d4" stroke-width="3" fill="none"/>'
    else:
        height = {"teeth": 8, "wide": 16, "soft": 12, "narrow": 7, "open": 25, "smile": 14}[shape]
        drawing = f'<path d="M20 23Q53 31 90 22Q76 {36+height} 54 {38+height}Q34 {36+height} 20 23Z" fill="{lip}"/><path d="M25 25Q54 31 86 25Q69 {31+height} 54 {33+height}Q37 {32+height} 25 25Z" fill="#51312e"/><path d="M27 25Q55 31 83 25L77 33Q54 39 33 32Z" fill="#fff3db"/>'
        if height > 14:
            drawing += f'<path d="M39 {36+height}Q54 {27+height} 69 {35+height}Q55 {40+height} 39 {36+height}" fill="{lower}"/>'
    return svg(110, 66, drawing)
