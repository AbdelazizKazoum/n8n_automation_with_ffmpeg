"""Animated illustrations for a single uninterrupted anecdote and a listening break."""
from functools import lru_cache
from math import ceil, cos, pi, sin
from PIL import Image, ImageDraw
from art import label
from .decor import city
from .patisserie import steam, prop
from .podcast import icon
from .renderer import PAPER, INK, GOLD, MINT, CORAL
from .vector import gradient, layer


@lru_cache(5)
def scene_art(kind):
    if kind=="city":
        defs=gradient("sky",["424c86","ea8b7a","ffd391"],True)
        defs+=gradient("sunset",["ffbf66","ffb67800"],radial=True)
        return layer(1920,700,city(),defs).crop((498,122,1418,636)).resize((780,436),3)
    if kind=="coffee":
        return prop("table",430)
    if kind=="book":
        return icon("book")
    if kind=="clock":
        return layer(400,400,'''
          <circle cx="200" cy="200" r="184" fill="#b15e40"/>
          <circle cx="200" cy="194" r="182" fill="#ffd398"/>
          <circle cx="200" cy="194" r="161" fill="#fff3da" stroke="#195054" stroke-width="12"/>
          <circle cx="200" cy="194" r="136" stroke="#aa613b" stroke-width="14"
            stroke-dasharray="1 70.21" fill="none"/>
          <path d="M200 194l-73 -42M200 194l51 -92" stroke="#173942" stroke-width="14"/>''')
    return layer(340,432,'''
      <rect x="51" y="4" width="238" height="424" rx="38" fill="#e9ad68"/>
      <rect x="56" y="9" width="228" height="414" rx="35" fill="#15182a"/>
      <rect x="65" y="18" width="210" height="396" rx="29" fill="url(#screen)"/>
      <path d="M65 298Q145 227 275 258V373Q275 414 240 414H100Q65 414 65 373Z" fill="#287f82"/>
      <path d="M65 345Q171 284 275 322V378Q275 414 240 414H100Q65 414 65 378Z" fill="#175465"/>
      <rect x="122" y="25" width="96" height="18" rx="9" fill="#141829"/>
      <circle cx="204" cy="34" r="4" fill="#487493"/>
      <path d="M49 111v39m0 18v39M291 135v59" stroke="#e9ad68" stroke-width="6"/>
      <path d="M129 399h82" stroke="#fff2dd" stroke-width="5"/>
      ''',gradient("screen",["282d55","9d6391","ffab67"],True))


@lru_cache(16)
def panel(kind,fr,en):
    im=Image.new("RGB",(960,794),"#18253a")
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((45,39,915,755),52,"#243751","#47546a",3)
    if kind!="city":
        d.ellipse((240,60,720,540),"#31536a")
        d.ellipse((269,89,691,511),outline="#57818b",width=3)
        for x,y,r in [(155,287,13),(774,165,9),(815,342,18),(233,115,6),(187,433,9),(754,470,7)]:
            d.polygon([(x,y-r),(x+r*.27,y-r*.25),(x+r,y),(x+r*.27,y+r*.25),
                       (x,y+r),(x-r*.27,y+r*.25),(x-r,y),(x-r*.27,y-r*.25)],GOLD)
    label(d,(480,609),fr,64,PAPER,"Heavy",limit=800)
    label(d,(480,683),en,46,MINT,"Medium",limit=800)
    return im


def illustrate(scene,t):
    kind=scene["illustration"]
    if scene.get("example"):
        from .examples import illustrate_example
        return illustrate_example(kind,t)
    if kind not in {"city","phone","clock","coffee","book"}:
        # Unfamiliar old metadata must not silently display an unrelated phone.
        return panel("speech",scene["card"]["fr"],scene["card"]["en"]).copy()
    im=panel(kind,scene["card"]["fr"],scene["card"]["en"]).copy()
    d=ImageDraw.Draw(im,"RGBA")
    art=scene_art(kind)
    if kind=="city":
        im.paste(art,(90,82),art)
        for i in range(3):
            x=125+(t*44+67*i)%700
            y=186+17*i+12*sin(t+i)
            flap=7*sin(t*5+i)
            d.line([(x-13,y+flap),(x,y+5),(x+13,y+flap)],INK,4)
    elif kind=="phone":
        phase=t%3.3
        motion=max(0,1-phase/.75)
        x=round(480+7*motion*sin(52*t))
        im.paste(art,(x-170,80),art)
        label(d,(x,184),"20:00",51,PAPER,"Heavy")
        if motion:
            for radius in (164,184):
                for side in (0,180):
                    d.arc((x-radius,300-radius,x+radius,300+radius),side-18,side+18,
                          (255,212,134,round(245*motion)),7)
        y=round(232-34*max(0,1-phase/.34)**2)
        d.rounded_rectangle((x-146,y,x+146,y+90),22,PAPER)
        d.ellipse((x-128,y+17,x-72,y+73),"#167268")
        d.rounded_rectangle((x-116,y+33,x-84,y+53),6,PAPER)
        d.polygon([(x-111,y+50),(x-111,y+61),(x-100,y+50)],PAPER)
        for i in range(3):
            d.ellipse((x-110+i*8,y+41,x-106+i*8,y+45),INK)
        for i,width in enumerate((146,106)):
            d.rounded_rectangle((x-50,y+28+i*23,x-50+width,y+39+i*23),5,"#53667b")
        d.ellipse((x+108,y-8,x+153,y+37),CORAL)
        label(d,(x+130,y+14),"1",27,INK)
    elif kind=="clock":
        im.paste(art,(280,106),art)
        theta=pi*2*(t/60+.04)
        d.line((480,300,480+125*sin(theta),300-125*cos(theta)),"#d24f36",6)
        d.ellipse((468,288,492,312),"#d24f36")
    elif kind=="coffee":
        im.paste(art,(265,152),art)
        steam(d,463,238,t,1.4)
    elif kind=="book":
        im.paste(art,(290,142),art)
        # Fold one sheet around the spine, with a moving edge shadow.
        angle=pi*min(1,t%3/1.65)
        edge=478+137*cos(angle)
        y=200-47*sin(angle)
        d.polygon([(478,224),(edge,y),(edge,y+175),(478,399)],"#ffebc4",outline="#c79360")
        d.line((edge,y,edge,y+175),"#d0a573",4)
    return im


def recall(scene,t):
    from .captions import caption
    im=Image.new("RGB",(1920,1080),INK)
    d=ImageDraw.Draw(im)
    label(d,(960,183),"DÉFI D’ÉCOUTE",49,MINT,"Black")
    text=caption(scene["fr"],scene["en"],-1)
    im.paste(text,(0,250))
    center=max(724,250+text.height+115)
    left=scene["duration"]-t
    d.ellipse((870,center-90,1050,center+90),outline="#38516b",width=10)
    d.arc((870,center-90,1050,center+90),-90,-90+360*left/scene["duration"],MINT,10)
    label(d,(960,center),str(ceil(left)),96,PAPER)
    label(d,(960,max(930,center+140)),"Répondez à voix haute",47,GOLD,"Heavy")
    return im
