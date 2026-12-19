"""Dialogue camera, illustrated prompts and sentence-building exercises."""
from math import sin, pi, ceil
from functools import lru_cache

from PIL import Image, ImageDraw
from art import label
from .decor import background, foreground
from .podcast import chapter_card, flashcard
from .story import illustrate, recall
from .patisserie import terrace, serving, air, prop, steam
from .performance import act
from .sets import set_image
from .renderer import GOLD, CORAL, MINT, GREEN, PAPER, INK, DENIM, question
from .captions import caption, words


@lru_cache(16)
def stamp(who):
    tag=Image.new("RGBA",(258,64))
    d=ImageDraw.Draw(tag)
    d.rounded_rectangle((0,0,257,63),32,MINT if who else CORAL)
    label(d,(150,29),"Lucas" if who else "Emma",37,INK,"Black")
    return tag


def identify(im, speaker, level, now, top=794):
    tag=stamp(speaker)
    im.paste(tag,(831,top-36),tag)
    d=ImageDraw.Draw(im)
    for j in range(6):
        x=863+8*j
        h=3+level*(4+abs(sin(j*1.4+now*8))*15)
        d.rounded_rectangle((x,top-4-h,x+4,top-4+h),2,INK)


@lru_cache(12)
def vocabulary(shot):
    panel=Image.new("RGB",(960,794),PAPER)
    d=ImageDraw.Draw(panel)
    topic,phrase,meaning={
        "table":("Au café","Sur place","For here"),
        "rush":("À la gare","Le train","The train"),
        "takeaway":("Au café","À emporter","To go"),
        "croissant":("La boulangerie","Un croissant","A croissant"),
        "phrase":("Pour commander","Je voudrais…","I’d like…")
    }[shot]
    label(d,(480,102),topic.upper(),36,GREEN,"Black")
    d.rounded_rectangle((420,154,540,161),3,CORAL)
    d.ellipse((274,186,686,562),"#f6dfbb")
    label(d,(480,609),phrase,87,INK,"Black",limit=845)
    label(d,(480,707),meaning,52,GREEN,"Bold")
    return panel


@lru_cache(12)
def build_phrase(pastry,part):
    panel=Image.new("RGB",(960,794),PAPER)
    d=ImageDraw.Draw(panel)
    label(d,(480,102),"LA COMMANDE",38,GREEN,"Black")
    labels=["Je voudrais","un croissant" if pastry else "un café","s’il vous plaît."]
    for i,text in enumerate(labels):
        y=184+i*173
        d.rounded_rectangle((108,y,852,y+132),38,[GOLD,MINT,CORAL][i] if i<=part else "#ecdcbc")
        label(d,(480,y+62),text if i<=part else "…",73,INK,"Black",limit=685)
        if i!=2: label(d,(480,y+151),"+",34,GREEN,"Black")
    return panel


def illustrated(scene,t,idx):
    shot=scene["shot"]
    if shot=="build":
        return build_phrase("croissant" in scene["fr"],int(idx>=2)+int(idx>=4))
    panel=vocabulary(shot).copy()
    item="table" if shot=="phrase" else shot
    art=prop(item,390)
    y=202+round(69*max(0,1-t/.42)**3+4*sin(t*3))
    panel.paste(art,(285,y),art)
    if item=="table": steam(ImageDraw.Draw(panel,"RGBA"),463,y+62,t,.86)
    if item=="rush":
        d=ImageDraw.Draw(panel)
        for j in range(8):
            x=295+int(372*((j/8+t*.7)%1))
            d.line((x,522,x+26,522),GREEN,7)
    return panel


@lru_cache(4)
def title_art(end):
    art=Image.new("RGB",(1920,1080),INK)
    d=ImageDraw.Draw(art)
    for y in [48,1032]:
        d.line((90,y,1830,y), "#c78253",3)
    label(d,(960,138),"SPEAK FRENCH EASY     /     A1",40,GOLD,"Black")
    label(d,(960,282),"À vous de commander !" if end else "Au café de la gare",112,PAPER,"Black")
    label(d,(960,884),"Je voudrais …, s’il vous plaît." if end else "Sur place ou à emporter ?",78,MINT,"Heavy")
    label(d,(960,969),"Leave your order in the comments." if end else "For here or to go?",44,PAPER,"Medium")
    return art


def still(scene,t,now):
    kind=scene["type"]
    if kind in ("title","end") and scene.get("podcast"):
        return chapter_card(scene,t,now)
    if kind in ("title","end"):
        im=title_art(kind=="end").copy()
        for j,item in enumerate(["table","croissant","takeaway"]):
            x=300+460*j
            y=401+round(7*sin(now*3+j)+68*max(0,1-(t-j*.08)/.44)**3)
            art=prop(item,400)
            im.paste(art,(x,y),art)
            if j==0: steam(ImageDraw.Draw(im,"RGBA"),x+189,y+68,t,.87)
        return im
    im=Image.new("RGB",(1920,1080),INK)
    d=ImageDraw.Draw(im)
    label(d,(960,183),"À VOUS DE PARLER",44,MINT,"Black")
    text=caption(scene["fr"],scene["en"],-1)
    im.paste(text,(0,260))
    wave_y=max(765,260+text.height+70)
    for j in range(41):
        x=560+20*j
        h=(7+38*abs(sin(now*4.7+j*.38)))*sin((j+1)*pi/42)
        d.rounded_rectangle((x-5,wave_y-h,x+5,wave_y+h),4,MINT if j/41 < t/scene["duration"] else DENIM)
    label(d,(960,max(895,wave_y+110)),"Répétez à voix haute",48,PAPER,"Bold")
    return im


def render_frame(scene,t,now,level,fraction):
    kind=scene["type"]
    if kind=="recall":
        im=recall(scene,t)
    elif kind not in ("listen","quiz"):
        im=still(scene,t,now)
    else:
        quiz=kind=="quiz"
        shot=scene.get("shot")
        camera_t=t+scene.get("camera_offset",0)
        progress=camera_t/scene.get("camera_duration",scene["duration"])
        focus=scene.get("speaker",scene.get("answer",0)%2) if shot not in ("studio","cafe","medium","portrait","speaker") else None
        outdoors=shot!="studio" and not scene.get("podcast")
        visuals=scene.get("visuals")
        wide=focus is None and shot!="speaker"
        if visuals:
            stage=set_image(visuals["background"],visuals["lighting"],wide).copy()
        else:
            stage=(terrace(wide) if outdoors else background(wide)).copy()
        for side in (0,1):
            if focus in (None,side):
                act(stage,side,scene,t,now,level,outdoors,focus is not None)
        if outdoors and focus is None: serving(stage,now)
        if not outdoors: stage.paste(foreground(),(0,435),foreground())
        if visuals and visuals["background"] in ("modern","library"):
            for x in (105,1815): steam(ImageDraw.Draw(stage,"RGBA"),x,657,now+x/81)
        else:
            air(stage,now,outdoors)
        im=Image.new("RGB",(1920,1080),INK)
        d=ImageDraw.Draw(im)
        idx=sum(b<=t for b in scene.get("beats",[]))-1
        if shot=="speaker":
            # Give the speaker room and retain the listener's whole face in a quiet inset.
            active=scene["speaker"]
            x=870 if active else 0
            hero=stage.resize((1280,794),Image.Resampling.BILINEAR,box=(x,0,x+1050,651.3))
            listener_x=120 if active else 1160
            listener=stage.crop((listener_x,0,listener_x+640,794))
            im.paste(hero,(640 if active else 0,0))
            im.paste(listener,(0 if active else 1280,0))
            seam=640 if active else 1280
            d.line((seam,0,seam,794),DENIM,4)
        elif shot in ("medium","portrait"):
            # Push closer on the two friends, keeping their eyes and gestures visible.
            zoom=1.105+.045*(1-sin(pi/2+pi*progress))
            center=960 if shot=="medium" else 960+70*(scene["speaker"]*2-1)
            half=960/zoom
            im.paste(stage.resize((1920,794),Image.Resampling.BILINEAR,
                     box=(center-half,0,center+half,794/zoom)))
        elif focus is None:
            im.paste(stage)
        else:
            # Slow push in as the host introduces a new word.
            k=(1-sin(pi/2+pi*progress))/2
            width=854-50*k
            x=(1480 if focus else 440)-width/2
            y=9+15*k
            column=0 if scene.get("example") else focus
            im.paste(stage.resize((960,794), Image.Resampling.BILINEAR,
                                  box=(x,y,x+width,y+width*794/960)),(960*column,0))
            if quiz:
                board=question(scene,t)
            elif shot=="illustrated":
                board=illustrate(scene,camera_t)
            elif scene.get("podcast"):
                board=flashcard(scene,t)
            else:
                board=illustrated(scene,t,idx)
            im.paste(board,(960*(1-column),0))
        if quiz:
            left=scene["reveal"]-t
            if left>0:
                label(d,(830,920),"Quelle est votre réponse ?",62,PAPER,"Heavy")
                d.arc((1250,864,1370,984),-90,-90+360*left/scene["reveal"],GOLD,10)
                label(d,(1310,922),str(ceil(left)),54,GOLD)
            else:
                label(d,(960,897),scene["options"][scene["answer"]],68,MINT,"Black",limit=1650)
                explanation=scene.get("meaning") or ("You’re staying at the café." if scene["answer"] else
                                                    "You’re taking your coffee with you.")
                label(d,(960,984),explanation,50,PAPER,"Medium",limit=1650)
        else:
            panel=caption(scene["fr"],scene["en"],idx,scene.get("caption_height",0))
            top=1080-panel.height
            if top!=794:
                # Fit the complete set above the text, preserving faces and gestures.
                visual=im.crop((0,0,1920,794)).resize((round(1920*top/794),top),Image.Resampling.BILINEAR)
                im.paste(Image.new("RGB",(1920,top),INK),(0,0))
                im.paste(visual,((1920-visual.width)//2,0))
            im.paste(panel,(0,top))
            identify(im,scene["speaker"],level,now,top)
    d=ImageDraw.Draw(im)
    d.rectangle((0,1069,1920,1080),DENIM)
    d.rectangle((0,1069,1920*fraction,1080),GOLD)
    return im
