"""Reusable studio graphics driven entirely by the lesson metadata."""
from functools import lru_cache
from math import sin
import re
from PIL import Image, ImageDraw
from art import label
from .renderer import PAPER,INK,MINT,GOLD,CORAL,GREEN
from .patisserie import prop
from .vector import layer


# Choose artwork by an exact word, with a speech bubble for unfamiliar concepts.
SYMBOLS={
    "rush":"train station métro gare railway trains",
    "table":"coffee café espresso coffees tea thé",
    "croissant":"croissant croissants",
    "book":"book library novel livre livres read reading bibliothèque",
    "time":"clock time hour hours heure minutes appointment rendez",
    "speech":"question questions speak parler phrase mot",
    "place":"city town paris street place rue ville direction directions address chemin gauche droite carrefour avenue route road here there",
    "shop":"shopping store shop market supermarket marché magasin panier price buy acheter"
}
SVG={
    "place":'''<path d="M30 125L126 84L249 130L351 88V258L251 295L128 257L30 296Z" fill="#65c0aa"/>
        <path d="M126 84L249 130V295L126 257Z" fill="#3e948b"/>
        <path d="M57 201Q76 150 128 195T211 233" stroke="#fff2cb" stroke-width="9" stroke-dasharray="11 15" fill="none"/>
        <path d="M213 232C139 153 107 47 211 27C316 31 298 145 213 232" fill="#de6246"/>
        <circle cx="212" cy="105" r="37" fill="#fff2cb"/>''',
    "book":'''<path d="M23 60L188 90L352 60V254L190 288L23 254Z" fill="#17545b"/>
        <path d="M41 37Q127 20 187 79Q257 20 335 37V234Q261 221 190 266Q108 219 41 234Z" fill="#fff9df"/>
        <path d="M188 82V259" stroke="#dbb58e" stroke-width="8"/>
        <path d="M255 43V154L281 125L305 146V36" fill="#e7654e"/>
        <path d="M77 94L149 108M77 131L149 145M77 169L149 184" stroke="#3e948b" stroke-width="10"/>''',
    "shop":'''<path d="M32 120H350L309 272H73Z" fill="#1d736e"/>
        <path d="M79 124L149 35M303 124L233 35" stroke="#bd5136" stroke-width="23"/>
        <path d="M30 127H354" stroke="#f58658" stroke-width="30"/>
        <path d="M116 168L122 231M191 168V231M265 168L259 231" stroke="#fae7ac" stroke-width="22"/>''',
    "time":'''<circle cx="190" cy="151" r="136" fill="#18575d"/>
        <circle cx="190" cy="151" r="114" fill="#fff9df"/>
        <path d="M190 62V151L253 189" fill="none" stroke="#192236" stroke-width="16"/>
        <circle cx="190" cy="151" r="15" fill="#ef7459"/>''',
    "speech":'''<path d="M95 46H280Q346 46 346 107V176Q346 219 301 219H192L122 281L127 219H95Q38 219 38 170V107Q38 46 95 46" fill="#176c68"/>
        <path d="M115 115V152M152 86V183M190 106V166M228 76V191M265 116V152" stroke="#ffe0a6" stroke-width="17"/>'''
}


@lru_cache(10)
def icon(key):
    return layer(380,310,SVG[key]) if key in SVG else prop(key,380)


@lru_cache(48)
def card(fr,en,slow):
    img=Image.new("RGB",(960,794),PAPER)
    d=ImageDraw.Draw(img)
    label(d,(480,93),"RÉPÉTEZ APRÈS MOI" if slow else "À RETENIR",36,GREEN,"Black")
    d.rounded_rectangle((427,137,533,143),3,CORAL)
    d.ellipse((293,173,667,547),"#f5dcb6")
    label(d,(480,608),fr,86,INK,"Black",limit=845)
    label(d,(480,702),en,50,GREEN,"Bold",limit=840)
    return img


def flashcard(scene,t):
    fr,en=scene["card"]["fr"],scene["card"]["en"]
    img=card(fr,en,scene.get("slow",False)).copy()
    terms=set(re.findall(r"\w+",(fr+" "+en).casefold()))
    key=next((k for k,v in SYMBOLS.items() if terms.intersection(v.split())),"speech")
    item=icon(key)
    y=round(203+48*max(0,1-t/.42)**3+4*sin(3*t))
    img.paste(item,(290,y),item)
    return img


def chapter_card(scene,t,now):
    end=scene["type"]=="end"
    img=Image.new("RGB",(1920,1080),INK)
    d=ImageDraw.Draw(img)
    label(d,(960,170),"SPEAK FRENCH EASY     /     "+scene["level"],41,GOLD,"Black")
    from .captions import caption
    wrapped=len(scene["fr"])>50 or len(scene["en"])>65
    text=caption(scene["fr"],scene["en"],-1) if wrapped else None
    for i in range(0 if text is not None and text.height>400 else 49):
        x=384+i*24
        h=6+(19+37*abs(sin(4*now+.37*i)))*sin(3.14159*i/48)
        d.rounded_rectangle((x-6,343-h,x+6,343+h),6,MINT if i<24 else CORAL)
    y=round(531+48*max(0,1-t/.4)**3)
    if text is not None:
        img.paste(text,(0,300 if text.height>400 else 410))
    else:
        label(d,(960,y),scene["fr"],120,PAPER,"Black",limit=1700)
        label(d,(960,y+130),scene["en"],65,MINT,"Bold",limit=1680)
    footer="Utilisez cette expression en commentaire !" if end else f'Emma  &  Lucas     •     Chapitre {scene["chapter"]:02}'
    if scene.get("show"):
        footer="Répondez en français dans les commentaires !" if end else "Le podcast d’Emma et Lucas"
    if scene.get("outro"):
        footer="Merci pour votre écoute !     •     Emma et Lucas"
    label(d,(960,878),footer,46,GOLD,"Heavy")
    return img
