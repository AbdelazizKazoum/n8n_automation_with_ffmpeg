"""Podcast scenery. All rooms share the same desk height and camera coordinates."""
from functools import lru_cache
from math import sin
import random

from PIL import Image, ImageDraw
from art import label
from .decor import background, city
from .patisserie import terrace
from .vector import gradient, layer

SKIES={"sunset":["545486","e68878","ffdd9f","ed885e"],
       "day":["497fb4","86c6d6","fff0bf","ffd898"],
       "night":["121934","293964","65517c","bc7264"]}


def window(light):
    svg=city()
    if light=="night":
        svg=svg.replace('cx="822" cy="383" r="73"','cx="825" cy="240" r="46"').replace('cx="822" cy="383" r="253"','cx="825" cy="240" r="125"')
        svg=svg.replace("#ffe6b2","#757299").replace("#b87573","#35365a").replace("#523d50","#171d37")
        for color in ("#aa6963","#e4976e","#d0826a","#75505a"):
            svg=svg.replace(color,"#383852")
        rng=random.Random(74)
        for _ in range(80):
            svg+=f'<circle cx="{rng.randrange(560,1380)}" cy="{rng.randrange(130,430)}" r="{rng.choice([1,2,3])}" fill="#ffebbb" opacity=".72"/>'
    return svg


def shelves():
    rng=random.Random(412)
    svg='<rect width="1920" height="710" fill="#301f2b"/>'
    for y in range(155,720,135):
        for x in range(0,1920,310):
            svg+=f'<rect x="{x}" y="0" width="13" height="710" fill="#774435"/>'
            for i in range(10):
                h=rng.randrange(60,110)
                c=rng.choice(["5c3746","28716c","bb5538","446081","cc8845","544562"])
                svg+=f'<g transform="translate({x+18+28*i},{y})"><rect y="{-h}" width="25" height="{h}" rx="3" fill="#{c}"/><path d="M4 -13h17 M4 -20h17 M5 {-h+11}h15" stroke="#ffd687" stroke-width="3"/></g>'
        svg+=f'<path d="M0 {y}H1920" stroke="#76412d" stroke-width="17"/><path d="M0 {y-6}H1920" stroke="#edab59" stroke-width="4"/>'
    svg+='''<rect x="806" y="207" width="308" height="208" rx="15" fill="#b87440"/>
    <rect x="815" y="216" width="290" height="190" rx="9" fill="#153739"/>
    <path d="M856 268Q904 252 960 283Q1017 252 1064 268V362Q1010 342 960 373Q903 342 856 362Z" fill="#fae7bc"/>
    <path d="M960 283V372M875 292l63 9M875 314l63 9M983 301l63 -9M983 323l63 -9" stroke="#b57252" stroke-width="7" fill="none"/>'''
    return svg


def acoustic():
    svg='<rect width="1920" height="710" fill="#18203a"/>'
    for x in range(0,1920,60):
        svg+=f'<rect x="{x}" y="5" width="51" height="685" rx="22" fill="#293357"/><path d="M{x+6} 46V672" stroke="#414871" stroke-width="3"/>'
    for x in (108,580,1340,1812):
        svg+=f'<path d="M{x} 15V698" stroke="#7fd6da" stroke-width="9"/>'
    svg+='<rect x="635" y="130" width="650" height="417" rx="48" fill="#101a30" stroke="#596695" stroke-width="6"/>'
    for i in range(31):
        h=14+abs(sin(i*.71))*92*abs(sin(i*.12))
        color="#ff8d74" if i<15 else "#63d4cc"
        svg+=f'<path d="M{696+i*17.6} {336-h}v{h*2}" stroke="{color}" stroke-width="10"/>'
    return svg


def mirror(svg):
    return svg+'<g transform="translate(1920,0) scale(-1,1)">'+svg+'</g>'


def room(room,light):
    if room=="library":
        return shelves()
    if room=="modern":
        return acoustic()
    svg=window(light)
    if room=="apartment":
        svg+=mirror('''<path d="M0 0H683L518 357L583 710H0Z" fill="#b66e52"/>
            <path d="M0 0H645L481 370L551 710H0Z" fill="#edb885"/>
            <path d="M69 0Q37 332 61 713M231 0L205 702M534 0L440 336L493 713" stroke="#d48f64" stroke-width="21" fill="none"/>
            <path d="M109 196V704" stroke="#54323a" stroke-width="13"/>
            <path d="M53 123H165L204 240H14Z" fill="#fff1bb"/>''')
        svg+='<path d="M575 598H1345M715 0V715M1205 0V715" stroke="#f4d8a6" stroke-width="14"/>'
    if room=="summer":
        svg+=mirror('<rect width="595" height="708" fill="#609d95"/><path d="M0 682Q129 438 91 25Q335 202 153 709M131 672Q32 308 0 328V659Z" fill="#216d62"/>')
        for i in range(20):
            color="#fff2cb" if i%2 else "#ec8850"
            svg+=f'<path d="M{i*96} 0h96v95q-48 63 -96 0Z" fill="{color}"/>'
        svg+='<path d="M560 536H1360" stroke="#164851" stroke-width="14"/>'
        for i in range(16):
            svg+=f'<path d="M{584+50*i} 540v160" stroke="#164851" stroke-width="8"/>'
    return svg


def garland():
    svg='<path d="M0 80Q960 325 1920 80" fill="none" stroke="#214c42" stroke-width="38"/>'
    for i in range(40):
        x=i*49
        y=81+490*(x/1920)*(1-x/1920)
        svg+=f'<circle cx="{x}" cy="{y}" r="9" fill="#ffe799"/>'
        if i%3==0:
            svg+=f'<path d="M{x} {y}v37" stroke="#ffcf83" stroke-width="4"/><circle cx="{x}" cy="{y+47}" r="19" fill="#c53539" stroke="#ffd98c" stroke-width="4"/>'
    return svg


@lru_cache(10)
def set_image(name,light,wide):
    if name=="paris" and light=="sunset":
        return background(wide)
    defs=gradient("sky",SKIES[light],True)+gradient("sunset",["ffda88","ffae7400"],radial=True)
    if name=="cafe":
        im=terrace(False).copy()
    else:
        im=background(False).copy()
    if name in ("paris","christmas","cafe"):
        picture=layer(1920,700,window(light),defs)
        top=120 if name=="cafe" else 123
        im.paste(picture.crop((597,top,1322,617)),(597,top))
        for x in (700,1207):
            ImageDraw.Draw(im).rectangle((x,top,x+10,617),fill="#4b2d39")
    else:
        artwork=layer(1920,700,room(name,light),defs)
        im.paste(artwork,(0,0),artwork)
    if name=="christmas":
        art=layer(1920,357,garland())
        im.paste(art,(0,0),art)
    if light=="night":
        im=Image.blend(im,Image.new("RGB",im.size,"#0f1b44"),.19)
    elif light=="day":
        im=Image.blend(im,Image.new("RGB",im.size,"#fff3ce"),.10)
    else:
        im=Image.blend(im,Image.new("RGB",im.size,"#fb773f"),.07)
    if wide:
        d=ImageDraw.Draw(im)
        d.rounded_rectangle((654,14,1266,108),43,"#18243a","#ffbd78",4)
        label(d,(960,58),"Speak French Easy",54,"#ffe8b8","HeavyItalic")
    return im
