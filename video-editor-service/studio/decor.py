"""A sunset over Paris behind a warm, wood-panelled studio."""
from functools import lru_cache
import random
from PIL import ImageDraw, ImageFilter, ImageFont
from .vector import gradient, layer

LIGHT = "#ffe7be"


def city():
    rng = random.Random(2026)
    parts = ['''<rect width="1920" height="720" fill="url(#sky)"/>
    <circle cx="822" cy="383" r="253" fill="url(#sunset)"/>
    <circle cx="822" cy="383" r="73" fill="#fff3b3"/>''']
    for i in range(8):
        x,y = rng.randrange(500,1260),rng.randrange(145,430)
        parts.append(f'<path transform="translate({x} {y})" d="M-105 15 Q-64 2 -40 6 Q-23 -7 14 1 Q45 2 80 15Z" fill="#ffe6b2" opacity=".38"/>')
    for i in range(45):
        x = 500+i*22
        y = rng.randrange(424,500)
        parts.append(f'<path d="M{x} 635V{y}h30V635" fill="#b87573" opacity=".7"/>')
    parts.append('''
    <g fill="#523d50" transform="translate(1010 155)">
    <path d="M-2 0h4v39h-4zM-8 33h16l-2 35h-12z"/>
    <path d="M-6 62Q-16 263 -101 371H-66Q0 254 66 371H101Q16 263 6 62Z" fill-rule="evenodd"/>
    <path d="M0 104L-4 160H4ZM-6 171L-25 255H25L6 171ZM-26 265L-40 300H40L26 265Z" fill="#ffb281"/>
    <path d="M-13 55H13V61H-13ZM-20 159H20V168H-20ZM-46 254H46V265H-46ZM-71 301H71V314H-71Z"/>
    <path d="M-6 172L11 198L-17 226L25 256M6 172L-11 198L17 226L-25 256M-25 264L39 301M25 264L-39 301" stroke="#694253" stroke-width="4" fill="none"/>
    <path d="M-18 163H18M-42 259H42M-67 308H67" stroke="#ffc478" stroke-width="3" stroke-dasharray="1 6"/>
    </g>''')
    for row in (0,1):
        for i in range(9):
            x=453+124*i+row*55
            y=rng.randrange(479,540)+row*89
            roof = ["#614659","#393449"][row]
            wall = rng.choice(["#aa6963","#e4976e","#d0826a"]) if not row else "#75505a"
            parts.append(f'''<g transform="translate({x} {y})">
            <path d="M0 0h129v200H0z" fill="{wall}"/>
            <path d="M8 -25v-29h14v29M96 -16v-29h17v29M-4 0l15 -35h104l14 35Z" fill="{roof}"/>
            <path d="M0 1H126" stroke="#ffb273" stroke-width="4"/>''')
            for j in range(4):
                for k in range(3):
                    light=rng.choice(["#ffb05f","#ffe490",roof,roof])
                    parts.append(f'<rect x="{11+30*j}" y="{14+40*k}" width="13" height="25" rx="4" fill="{light}"/>')
            parts.append('</g>')
    return ''.join(parts)


def shelf():
    svg = '''
    <rect width="590" height="715" fill="url(#walnut)"/>
    <rect x="18" y="16" width="433" height="688" rx="12" fill="url(#wall)"/>
    <rect x="25" y="325" width="425" height="19" fill="#a5603a"/>
    <path d="M24 341H451" stroke="#f7a557" stroke-width="5"/>
    <path d="M590 0V690" stroke="#feaa5b" stroke-width="8"/>
    <path d="M152 0V112" stroke="#231928" stroke-width="7"/>
    <rect x="136" y="91" width="32" height="54" rx="9" fill="url(#gold)"/>
    <circle cx="152" cy="188" r="145" fill="url(#halo)"/>
    <circle cx="152" cy="175" r="32" fill="#fff8c0"/>
    <path d="M60 176 Q83 111 152 111 Q221 111 244 176Z" fill="url(#gold)"/>
    <path d="M65 176H239" stroke="#ffe9a0" stroke-width="7"/>'''
    for i in range(9):
        color=['#e07850','#51857e','#fabc6b','#673d40','#b77b52'][i%5]
        svg += f'''<g transform="translate({42+i*28} 325)">
        <rect y="{-77+i*11%34}" width="24" height="{77-i*11%34}" fill="{color}" rx="3"/>
        <path d="M4 -17h15 M4 -23h15" stroke="#eed491" stroke-width="2"/></g>'''
    for x in range(465,581,17):
        svg += f'<rect x="{x}" width="7" height="711" fill="#241923"/>'
    for i in range(-4,5):
        color=['#44847b','#275d5d','#438378','#1e4f52'][i%4]
        svg += f'''<g transform="translate(115 642) rotate({i*17})">
        <path d="M0 0V-123" stroke="#32685a" stroke-width="6"/>
        <path d="M0 -48 Q-54 -85 -39 -138 Q-22 -198 0 {-199-22*(i%3)} Q67 -110 0 -48" fill="{color}"/>
        <path d="M0 -45V-176" stroke="#d6c17d" opacity=".4" stroke-width="3"/></g>'''
    return svg + '<path d="M36 604H192L168 705H60Z" fill="url(#gold)"/>'


@lru_cache(2)
def background(wide=True):
    defs = gradient("sky", ["4a537f","c87f8d","ffc287","de6957"], True)
    defs += gradient("walnut", ["231722","593037","412226"])
    defs += gradient("wall", ["201c2b","50323a","35202a"], True)
    defs += gradient("gold", ["793722","cb7843","ffe297","b96332"])
    defs += gradient("desk", ["a05236","713833","291827"], True)
    for name in ("halo","sunset"):
        defs += f'<radialGradient id="{name}"><stop stop-color="#ffce62" stop-opacity=".95"/><stop offset="1" stop-color="#ff963a" stop-opacity="0"/></radialGradient>'
    side = shelf()
    svg = city()+side+'<g transform="translate(1920) scale(-1 1)">'+side+'</g>'
    for x in [697,1209]:
        svg += f'<rect x="{x}" width="14" height="690" fill="#3a2430"/><rect x="{x}" width="3" height="690" fill="#fbac67"/>'
    svg += '''
    <path d="M581 115H1339M582 621H1339" stroke="#341f2c" stroke-width="20"/>
    <rect x="587" y="-6" width="746" height="120" fill="#241929"/>
    <path d="M586 116H1334" stroke="#fd9d61" stroke-width="4"/>
    <rect y="699" width="1920" height="134" fill="url(#desk)"/>
    <path d="M0 701H1920" stroke="#ffb768" stroke-width="5"/>'''
    for i in range(30):
        x=32*i*7%1920
        svg += f'<path d="M{x} {708+13*i%112}h{322+i*6}" stroke="#ec9c5e" stroke-width="2" opacity=".19"/>'
    im = layer(1920,830,svg,defs).convert("RGB")
    for x in (368,1552):
        ImageDraw.Draw(im).ellipse((x-195,703,x+230,760),fill="#683038")
    if not wide:
        return im
    # The neon sign uses separate light and letter layers.
    from PIL import Image
    sign = Image.new("L",(746,112))
    d = ImageDraw.Draw(sign)
    d.text((373,53),"Speak French Easy",font=ImageFont.truetype(
        "/usr/share/fonts/truetype/lato/Lato-HeavyItalic.ttf",58),fill=255,anchor="mm")
    for x in (72,674):
        for i,h in enumerate([11,23,39,23,11]):
            d.line((x+9*(i-2),55-h/2,x+9*(i-2),55+h/2),255,5)
    for blur,color in [(10,"#ff3649"),(4,"#ff754e"),(0,LIGHT)]:
        im.paste(color,(587,0,1333,112),sign.filter(ImageFilter.GaussianBlur(blur)))
    return im


@lru_cache(1)
def foreground():
    defs = gradient("metal",["161724","57505c","131522"])
    defs += gradient("brass",["a45133","ffe597","a26144"])
    defs += gradient("cup",["95847d","fff5da","ffc679"])
    svg = '''
    <ellipse cx="753" cy="773" rx="126" ry="13" opacity=".4"/>
    <ellipse cx="758" cy="758" rx="88" ry="19" fill="#1d1720"/>
    <ellipse cx="758" cy="751" rx="88" ry="15" fill="url(#metal)"/>
    <path d="M758 746V629L723 579" fill="none" stroke="#121827" stroke-width="24"/>
    <path d="M764 727V651" stroke="#885953" stroke-width="4"/>
    <g transform="translate(721 550) rotate(-34)">
    <rect x="-45" y="-75" width="90" height="193" rx="37" fill="url(#metal)"/>
    <path d="M-59 -2V55Q-59 111 0 111Q59 111 59 56V-2" fill="none" stroke="#131625" stroke-width="12"/>
    <rect x="-50" y="-96" width="100" height="114" rx="44" fill="#181c2a"/>
    <path d="M-41 -64 Q-32 -99 16 -90" stroke="#87665c" fill="none" stroke-width="5"/>
    <path d="M-43 21H43" stroke="url(#brass)" stroke-width="8"/>
    <circle cy="55" r="18" fill="url(#brass)"/><circle cy="55" r="10" fill="#171621"/></g>
    <ellipse cx="107" cy="779" rx="92" ry="14" opacity=".34"/>
    <path d="M52 699Q-9 688 18 737Q26 751 62 746" stroke="#d9ae80" stroke-width="14" fill="none"/>
    <path d="M39 679H173Q166 775 143 774H71Q47 774 39 679" fill="url(#cup)"/>
    <ellipse cx="106" cy="680" rx="67" ry="14" fill="#ffe5b9"/>
    <ellipse cx="106" cy="682" rx="59" ry="9" fill="#462432"/>
    <path d="M91 723V733 M99 717V739 M107 709V746 M115 717V739 M123 723V733" stroke="#7c4434" stroke-width="4"/>'''
    return layer(1920,380,svg+'<g transform="translate(1920) scale(-1 1)">'+svg+'</g>',defs,(0,435))
