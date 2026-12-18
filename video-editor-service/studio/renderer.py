"""Compose character poses, cameras, subtitles and timed teaching boards."""
from functools import lru_cache
from math import ceil, sin, pi

from PIL import Image, ImageDraw
from art import font, label
from .decor import background, foreground
from .hosts import perform

INK = "#191c2c"
PAPER = "#fff1d9"
GOLD = "#ffd18b"
CORAL = "#ff947f"
MINT = "#85dfc7"
DENIM = "#36405a"
GREEN = "#126c65"


def stage(scene, t, now, level):
    focus = scene.get("focus")
    frame = background(focus is None).copy()
    speaker = scene.get("speaker")
    rounded = False
    if scene["type"] == "listen":
        index = sum(b <= t for b in scene["beats"])-1
        if index >= 0:
            word = scene["fr"].split()[index].lower()
            rounded = any(vowel in word for vowel in ("ou","oi","u","on","au"))
    reveal = scene.get("reveal", 0)
    response = 0
    if scene["type"] in ("practice", "quiz"):
        response = sin(pi*min(1,max(0,t-reveal)/1.75))**2
    for right in (0,1):
        if focus is None or right == focus:
            perform(frame, right, now, level, speaker == right, rounded, focus is not None, response)
    frame.paste(foreground(),(0,435),foreground())
    return frame


def header(d, x, y, title):
    label(d,(x,y),title.upper(),32,GREEN,"Black",limit=770)
    d.line((x-44,y+44,x+44,y+44), "#ed7753",5)


@lru_cache(maxsize=16)
def board(title, main, secondary, tip, silent):
    panel = Image.new("RGB",(960,832), PAPER)
    d = ImageDraw.Draw(panel)
    header(d,480,164,title)
    size = min(146,round(835/font(146,"Black").getlength(main)*146))
    label(d,(480,348),main,size,INK,"Black",limit=836)
    if silent:
        # Mark the final letter without crossing out the rest of the word.
        f = font(size,"Black")
        right = 480 + f.getlength(main)/2
        d.line((right-f.getlength(main[-1]),402,right+4,313),"#df573b",10)
    label(d,(480,470),secondary,49,GREEN,"Bold",limit=860)
    d.rounded_rectangle((53,590,907,686),24,"#f4dec2")
    label(d,(480,636),tip,36,INK,"Bold",limit=810)
    return panel


def question(scene, t):
    panel = Image.new("RGB",(960,832),PAPER)
    d = ImageDraw.Draw(panel)
    header(d,480,93,"À vous de choisir")
    label(d,(480,225),scene["question"],78,INK,"Black",limit=844)
    reveal = t >= scene["reveal"]
    for i,opt in enumerate(scene["options"]):
        y = 330+145*i
        correct = reveal and i == scene["answer"]
        x = 94+round(46*max(0,1-(t-i*.09)/.35)**3)
        d.rounded_rectangle((x,y,x+772,y+116),28,MINT if correct else "#efd8b9")
        d.ellipse((x+25,y+20,x+101,y+96),INK)
        label(d,(x+63,y+56),"ABC"[i],36,PAPER,"Black")
        label(d,(x+141,y+54),opt,56,INK,"Black","lm",515)
        if correct:
            d.line([(x+660,y+57),(x+680,y+77),(x+717,y+37)],GREEN,10,joint="curve")
    return panel


@lru_cache(80)
def subtitles(fr,en,active):
    strip = Image.new("RGB",(1920,195),INK)
    d = ImageDraw.Draw(strip)
    words = fr.split()
    size=70
    while size>28 and font(size).getlength(fr) > 1720:
        size -= 2
    f = font(size)
    gap = f.getlength(" ")
    x = (1920-sum(f.getlength(word) for word in words)-gap*(len(words)-1))/2
    for i,word in enumerate(words):
        color = GOLD if i==active else PAPER
        d.text((x,57),word,font=f,fill=color,anchor="lm")
        width = f.getlength(word)
        if i==active:
            d.rounded_rectangle((x,108,x+width,113),2,GOLD)
        x += width+gap
    label(d,(960,154),en,41,"#c5d3dd","Regular",limit=1740)
    return strip


def nameplate(d, who, now, level):
    color = MINT if who else CORAL
    d.rounded_rectangle((833,790,1087,856),33,color)
    for j in range(7):
        x=865+8*j
        height=3+level*(6+abs(sin(j*1.2+now*8))*14)
        d.rounded_rectangle((x,823-height,x+4,823+height),2,INK)
    label(d,(990,822),"Lucas" if who else "Emma",35,INK,"Black")


def draw_frame(lesson, scene, t, now, volume, fraction):
    kind = scene["type"]
    stage_im = stage(scene,t,now,volume)
    im = Image.new("RGB",(1920,1080),INK)
    d = ImageDraw.Draw(im)
    if "focus" not in scene:
        im.paste(stage_im)
    else:
        right = scene["focus"]
        # Keep the speaker's eyeline stable and the sign out of the portrait crop.
        x = 1090 if right else 0
        view = stage_im.crop((x,16,x+830,808)).resize((960,916),Image.Resampling.BILINEAR)
        im.paste(view.crop((0,0,960,830)), (right*960,0))
        if kind == "quiz":
            graphic = question(scene,t)
        elif kind == "practice":
            graphic = board("À vous de parler",scene["fr"],scene["en"],scene["note"],False)
        else:
            graphic = board(scene["heading"],scene["main"],scene["secondary"],
                            scene["tip"],scene.get("silent",False))
        im.paste(graphic,((1-right)*960,0))
    if kind=="listen":
        active=sum(beat<=t for beat in scene["beats"])-1
        im.paste(subtitles(scene["fr"],scene["en"],active),(0,854))
        nameplate(d,scene["speaker"],now,volume)
    elif kind=="intro":
        rise=round(32*max(0,1-t/.48)**3)
        d.rounded_rectangle((783,793,1137,857),32,GOLD)
        label(d,(960,824),f'{lesson["level"]}    /    LEÇON {lesson["episode"]}',30,INK,"Black")
        label(d,(960,911+rise),scene["fr"],82,PAPER,"Black")
        label(d,(960,1001+rise),"Emma   &   Lucas      •      "+scene["en"],39,MINT,"Bold")
    elif kind=="practice":
        label(d,(960,909),"Répétez à voix haute",60,PAPER,"Black")
        left = scene["duration"]-t
        for i in range(ceil(scene["duration"])):
            x=960+(i-(ceil(scene["duration"])-1)/2)*72
            d.ellipse((x-15,983,x+15,1013),GOLD if left>i else DENIM)
    elif kind=="quiz":
        left = scene["reveal"]-t
        if left>0:
            label(d,(850,937),"Quelle est la bonne réponse ?",53,PAPER,"Bold")
            d.arc((1272,870,1412,1010),-90,-90+360*left/scene["reveal"],GOLD,10)
            label(d,(1342,938),str(ceil(left)),54,GOLD)
        else:
            label(d,(960,906),scene["explanation"],62,MINT,"Black")
            label(d,(960,995),scene["meaning"],43,PAPER,"Bold")
    d.rectangle((0,1069,1920,1080),DENIM)
    d.rectangle((0,1069,1920*fraction,1080),GOLD)
    return im
