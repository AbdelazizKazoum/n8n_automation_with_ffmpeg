"""Articulate both speakers from the aligned French sounds and conversation cues."""
from functools import lru_cache
from math import pi, sin
from PIL import Image
from .hosts import arm, body, expression, lips, place, portrait
from .vector import layer


@lru_cache(48)
def mouth(right, shape, stress):
    if shape=="smile":
        return layer(110,66,'<path d="M9 21Q52 43 103 18Q70 66 32 43Z" fill="#862a38"/><path d="M17 26Q53 43 95 23Q67 50 32 36Z" fill="#fff3d9"/>')
    if shape in ("rest", "shut"):
        if shape == "shut":
            return layer(110,66,'<path d="M20 22Q54 17 90 22Q61 36 20 22" fill="#8f3a42"/>')
        return lips(right,0,False)
    if shape == "teeth":
        return layer(110,66,'''<path d="M16 19Q55 13 94 20Q59 52 16 19" fill="#9b3543"/>
            <path d="M25 21Q54 20 85 21Q61 33 29 26" fill="#fff3dd"/>
            <path d="M26 27Q58 22 84 27Q61 45 26 27" fill="#c55b55"/>''')
    if shape in ("round","hush"):
        w,h = (21,15+stress*2) if shape=="round" else (26,10)
        return layer(110,66,f'''<ellipse cx="57" cy="28" rx="{w+4}" ry="{h+4}" fill="#a13c46"/>
          <ellipse cx="57" cy="28" rx="{w-3}" ry="{h-3}" fill="#451c2a"/>
          <path d="M46 20Q57 14 69 20Q58 23 46 20" fill="#fff2d7"/>''')
    opening = {"wide":2,"soft":2,"narrow":1,"open":5}[shape]
    return lips(right,opening+stress,False)


@lru_cache(92)
def hand(right, point, degrees,color=None,watch=False):
    canvas = Image.new("RGBA",(510,390))
    canvas.paste(arm(right,point,color,watch),(0,100))
    return canvas.rotate(degrees,Image.Resampling.BICUBIC,center=(95,313))


@lru_cache(1)
def apron():
    return layer(360,269,'''<path d="M79 6L96 2L147 105H249L259 5L275 17L270 109L324 269H62L125 112Z" fill="#1b5050"/>
        <path d="M129 115H265M85 239H305" stroke="#eeb171" stroke-width="5"/>
        <circle cx="141" cy="129" r="6" fill="#eeb171"/><circle cx="252" cy="129" r="6" fill="#eeb171"/>
        <path d="M160 172H219Q220 211 193 211Q160 211 160 172M219 178Q248 173 232 195H214" fill="#fff0cc"/>
        <path d="M154 218H231" stroke="#fff0cc" stroke-width="5"/>''')


def act(im, right, scene, t, now, volume, cafe, close):
    if scene.get("podcast") and scene["type"] == "listen" and scene.get("_animation") == "natural":
        from .natural import act as natural_act
        return natural_act(im, right, scene, t, now, volume, cafe, close)
    appearance=scene.get("visuals",{})
    style=appearance.get("lucas" if right else "emma",{})
    outfit,color=style.get("outfit"),style.get("color")
    # Preserve the original artwork, including Emma's necklace, for the classic outfits.
    if (outfit,color)==(("knit","#288989") if right else ("blazer","#f36954")):
        outfit=color=None
    role=scene.get("role","")
    phase = now + right*2.32
    active = scene.get("speaker")==right
    lead = scene["duration"]-t
    pulse = min(1, max(0,t*3), max(0,lead*3))
    query = "?" in scene.get("fr","")
    surprised = scene.get("shot")=="rush" or "!" in scene.get("fr","")
    pleased = scene["type"]=="quiz" and t>scene["reveal"]
    shape = "rest"
    if active:
        for at, cue in scene["mouth"]:
            if at > t+.025: break
            shape = cue
    # Listen first and nod at phrase endings. Allow extra time for a question.
    reaction = sin(pi*min(1,max(0,(lead-.05)/.78)))**2 if not active else 0
    if pleased:
        reaction = sin(pi*min(1,(t-scene["reveal"])/.85))**2
    tilt = (4 if query else -2)*pulse if active else -5*reaction
    blink = (phase+.35*sin(phase*.96))%3.64 < .125
    lift = 8 if (query or surprised) and pulse>.56 else 4 if reaction>.3 else 0
    gaze = 0 if close or pleased or phase%9<1 else 6
    if scene.get("podcast") and scene["type"]=="listen":
        audience=role in ("welcome","topic","invite","question","recall","answer","subscribe","thanks","goodbye")
        amused=role in ("teaser","hook","banter","callback") or scene.get("reaction")=="warm"
        gaze=0 if close or audience and active else 9
        if not active:
            # Respond to emphasis in the incoming line and lean toward the next turn.
            beats=scene.get("beats",[])
            cue=beats[max(0,len(beats)-2)] if beats else scene["duration"]*.60
            start=min(scene["duration"]-.57,max(.15,cue-.08))
            response=sin(pi*min(1,max(0,(t-start)/.60)))**2
            # A restrained mid-thought acknowledgement as well as the final nod.
            camera_t=t+scene.get("camera_offset",0)
            nod=sin(pi*min(1,max(0,(camera_t-3.2)/1.15)))**2
            reaction=max(response, .6*reaction, .45*nod)
            tilt=(-7 if amused else 5 if query else -4)*reaction
            lift=round(9*reaction) if amused or query else round(4*reaction)
            if amused and response>.35:
                shape="smile"
                blink=blink or response>.88
            if lead<.22 and not audience:
                lift=5
        elif volume<.025:
            shape="rest"
    face = portrait(right,style.get("headphones",not cafe),style.get("hair"),style.get("earrings",True)).copy()
    face.alpha_composite(expression(right,blink,lift,gaze,style.get("glasses")),(127,161))
    face.alpha_composite(mouth(right,shape,int(volume>.58)),(237,307))
    angle = tilt+1.25*sin(phase*1.68)
    face = face.rotate(angle,Image.Resampling.BILINEAR,center=(244,375))
    breath = round(2*sin(phase*2.21))
    x = 189+round(5*sin(phase*.95) + (9*pulse if active else 0))
    if not active and role:
        x+=round(reaction*11)
    y = 43+breath
    place(im,body(right,outfit,color),x-115,y+300,right)
    if cafe and not right:
        place(im,apron(),x+44,y+388,right)
    place(im,face,x,y+round(5*reaction+2*volume*active),right)
    point = active and (query or scene.get("shot") in ("phrase","build"))
    turn = sin(pi*min(1,t/scene["duration"]))**2
    if role=="memory":
        turn=sin(pi*(t+scene.get("camera_offset",0))/scene.get("camera_duration",scene["duration"]))**2
    angle = (21 if point else 14 if active else 3)*turn + 4*reaction
    place(im,hand(right,point,round(angle),color,style.get("watch",False)),x-57,410,right)
