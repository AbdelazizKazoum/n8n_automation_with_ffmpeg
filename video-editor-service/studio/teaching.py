"""Modern, quiet learning panels driven by existing bilingual scene fields."""
from functools import lru_cache
from math import ceil
import unicodedata
from PIL import Image, ImageDraw
from art import font, label
from .captions import words
from .learning_layout import canvas, surface, pill, bilingual, balanced, text_lines, WHITE, MUTED, LINE
from .renderer import INK, PAPER, MINT, GREEN, CORAL, DENIM


def aligned_word(scene,t):
    """Highlight a card only when its complete phrase occurs in the spoken caption."""
    def key(word):
        return "".join(c for c in unicodedata.normalize("NFKD",word.casefold()) if c.isalnum())
    spoken=[key(w) for w in words(scene.get("fr",""))]
    phrase=[key(w) for w in words(scene["card"]["fr"])]
    current=sum(b<=t for b in scene.get("beats",[]))-1
    for offset in range(len(spoken)-len(phrase)+1):
        if spoken[offset:offset+len(phrase)]==phrase:
            if offset<=current<offset+len(phrase):
                return current-offset
    return -1


def sound_mark(d,x,y,color=GREEN):
    for j,h in enumerate((10,24,38,24,10)):
        d.rounded_rectangle((x+j*10,y-h/2,x+j*10+4,y+h/2),2,color)


@lru_cache(48)
def word_card(fr,en,repeat=False,active=-1,heading=None,tip=None,silent=False):
    im=canvas().copy()
    d=ImageDraw.Draw(im)
    label(d,(52,92),heading or ("Répétez avec nous" if repeat else "Le français en pratique"),44,INK,"Black","lm",850)
    pill(d,52,133,"ÉCOUTEZ · RÉPÉTEZ" if repeat else "VOCABULAIRE" if len(fr.split())<=3 else "EXPRESSION")
    sound_mark(d,827,155)
    surface(im,(48,194,912,728))
    d=ImageDraw.Draw(im)
    d.text((92,215),"FRANÇAIS",font=font(25,"Bold"),fill=GREEN)
    bilingual(d,fr,en,(92,250,866,704),active,large=len(fr.split())<=3,silent=silent)
    label(d,(480,750),tip or ("À votre rythme, à voix haute." if repeat else "Une expression à utiliser au quotidien."),
          29,MUTED,"Medium",limit=850)
    return im


def flashcard(scene,t):
    card=scene.get("card") or {"fr":scene["fr"],"en":scene["en"]}
    local=dict(scene,card=card)
    return word_card(card["fr"],card["en"],scene.get("slow",False),aligned_word(local,t)).copy()


@lru_cache(12)
def sentence_build(pastry,part):
    im=canvas().copy()
    d=ImageDraw.Draw(im)
    d.text((52,68),"Construisez votre phrase",font=font(43,"Black"),fill=INK)
    pill(d,52,133,"POUR COMMANDER")
    chunks=("Je voudrais","un croissant" if pastry else "un café","s’il vous plaît.")
    for i,text in enumerate(chunks):
        y=232+i*156
        reached=i<=part
        if i<2:
            d.line((86,y+94,86,y+163),LINE,3)
        d.ellipse((58,y+30,114,y+86),MINT if reached else LINE)
        label(d,(86,y+57),str(i+1),28,INK,"Bold")
        d.rounded_rectangle((143,y,907,y+120),24,WHITE if reached else PAPER, GREEN if i==part else LINE,3 if i==part else 2)
        d.rounded_rectangle((166,y+25,172,y+95),3,CORAL if i==part else MINT if reached else LINE)
        label(d,(205,y+59),text if reached else "…",66,INK,"Black","lm",660)
    label(d,(480,750),"Une idée, puis la suivante.",29,MUTED,"Medium")
    return im


@lru_cache(8)
def exercise_base(fr,en,recall=False):
    im=Image.new("RGB",(1920,1080),INK)
    d=ImageDraw.Draw(im)
    # A single light reading surface anchors the exercise; motion stays in the timer.
    d.ellipse((1470,-380,2270,420),outline=DENIM,width=2)
    d.ellipse((-430,680,370,1480),outline=DENIM,width=2)
    d.text((126,65),"SPEAK FRENCH EASY",font=font(28,"Bold"),fill=MINT)
    d.text((126,119),"À vous de répondre" if recall else "À vous de parler",font=font(65,"Black"),fill=PAPER)
    surface(im,(120,230,1800,858),40)
    d=ImageDraw.Draw(im)
    pill(d,172,263,"DÉFI D’ÉCOUTE" if recall else "RÉPÉTEZ À VOIX HAUTE")
    bilingual(d,fr,en,(184,340,1734,822),large=True)
    d.text((128,913),"Répondez à voix haute." if recall else "Prenez votre temps. À vous !",font=font(40,"Bold"),fill=PAPER)
    d.text((128,975),"Puis continuez avec Emma et Lucas.",font=font(29,"Medium"),fill=MINT)
    return im


def exercise(scene,t,recall=False):
    im=exercise_base(scene["fr"],scene["en"],recall).copy()
    d=ImageDraw.Draw(im)
    remaining=max(0,scene["duration"]-t)
    fraction=min(1,remaining/scene["duration"])
    d.rounded_rectangle((1050,939,1610,947),4,DENIM)
    if fraction>0:
        d.rounded_rectangle((1050,939,1050+560*fraction,947),4,MINT)
    d.ellipse((1660,881,1784,1005),outline=DENIM,width=4)
    d.arc((1660,881,1784,1005),-90,-90+360*fraction,MINT,5)
    label(d,(1722,944),str(ceil(remaining)),49,PAPER,"Bold")
    return im


def choice(scene,t):
    im=canvas(960,832).copy()
    d=ImageDraw.Draw(im)
    d.text((52,68),"À vous de choisir",font=font(46,"Black"),fill=INK)
    pill(d,52,138,"LA BONNE EXPRESSION")
    for size in (70,64,58,52,48,44,40):
        rows=balanced(scene["question"],size,830,"Black")
        if len(rows)*(size+12)<=112:
            break
    else:
        raise ValueError("Quiz question exceeds its readable area")
    text_lines(d,rows,58,204+(112-len(rows)*(size+12))/2,size)
    reveal=t>=scene["reveal"]
    for i,text in enumerate(scene["options"]):
        y=330+145*i
        correct=reveal and i==scene["answer"]
        d.rounded_rectangle((58,y,902,y+116),24,MINT if correct else WHITE,GREEN if correct else LINE,3 if correct else 2)
        d.rounded_rectangle((80,y+29,138,y+87),15,INK if correct else PAPER)
        label(d,(109,y+57),"ABC"[i],29,PAPER if correct else GREEN,"Black")
        for size in (55,50,46,44,40):
            rows=balanced(text,size,642,"Black")
            if len(rows)*(size+12)<=112:
                break
        else:
            raise ValueError("Quiz option exceeds its readable area")
        text_lines(d,rows,171,y+(116-len(rows)*(size+12))/2,size)
        if correct:
            d.line(((831,y+55),(843,y+68),(866,y+43)),GREEN,6,joint="curve")
    return im
