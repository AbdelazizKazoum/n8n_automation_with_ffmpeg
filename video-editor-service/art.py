"""Original drawn studio, character rigs and teaching overlays."""
from functools import lru_cache
from math import sin, pi, ceil
from PIL import Image, ImageDraw, ImageFont, ImageOps

INK = "#192D42"
DARK = "#112438"
PAPER = "#FFF6E3"
GOLD = "#FFCB54"
RED = "#F2674B"
MINT = "#65DFBE"
TEAL = "#127C78"
BROWN = "#492736"


@lru_cache(maxsize=128)
def font(size, weight="Heavy"):
    return ImageFont.truetype(f"/usr/share/fonts/truetype/lato/Lato-{weight}.ttf", size)


def label(d, xy, s, size, color=INK, weight="Heavy", anchor="mm", limit=1750):
    f = font(size, weight)
    if f.getlength(s) > limit:
        f = font(int(size * limit / f.getlength(s)), weight)
    d.text(xy, s, color, font=f, anchor=anchor)


class Pen:
    """Draw the reusable vector-like layers at double resolution."""
    def __init__(self, w, h, fill=None):
        self.im = Image.new("RGBA", (w*2, h*2), fill)
        self.d = ImageDraw.Draw(self.im)

    def box(self, x, y, w, h, color, r=0):
        self.d.rounded_rectangle((2*x, 2*y, 2*(x+w), 2*(y+h)), r*2, color)

    def oval(self, x, y, rx, ry, color):
        self.d.ellipse(((x-rx)*2, (y-ry)*2, (x+rx)*2, (y+ry)*2), color)

    def line(self, pts, color, width=4):
        self.d.line([(x*2, y*2) for x,y in pts], color, width=width*2, joint="curve")

    def poly(self, pts, color):
        self.d.polygon([(x*2, y*2) for x,y in pts], color)

    def finish(self):
        return self.im.resize((self.im.width//2, self.im.height//2), Image.Resampling.LANCZOS)


@lru_cache(maxsize=1)
def studio():
    p = Pen(1920, 760, "#F8D9AD")
    for x in range(8, 1920, 64):
        p.box(x, 0, 3, 760, "#F1CC9F")
    # Recessed window with sun, rooftops and iron lattice.
    p.box(573, 66, 782, 660, "#D8A77B", 120)
    p.box(560, 56, 800, 660, PAPER, 120)
    p.box(581, 77, 758, 618, "#A8DFE0", 102)
    p.oval(1089, 257, 80, 80, "#FFE18A")
    for x, y in [(710, 214), (1152, 343), (818, 373)]:
        p.oval(x, y, 40, 29, PAPER)
        p.oval(x+40, y+2, 28, 20, PAPER)
        p.box(x-76, y, 166, 19, PAPER, 10)
    for idx in range(9):
        x = 584+idx*84
        y = 475+(idx*37)%89
        p.box(x+8, y-42, 14, 44, "#7CA7AD")
        p.box(x, y, 84, 140, ["#FAE4B8","#EC9E7D","#FEF1D8"][idx%3])
        p.poly([(x,y),(x+9,y-28),(x+74,y-28),(x+84,y)], "#537E92")
        for j in range(3):
            for k in range(3):
                p.box(x+10+23*j, y+10+k*36, 11, 21, "#628495", 3)
    steel = "#345970"
    p.line([(960, 155), (960, 259)], steel, 5)
    p.oval(960, 197, 9, 9, steel)
    for side in (-1, 1):
        path = [(960+side*x,y) for x,y in [(3,201),(15,319),(36,410),(65,479),(112,556)]]
        p.line(path, steel, 13)
        p.line([(960+side*x,y) for x,y in [(0,256),(8,356),(21,414),(42,480),(79,556)]], steel, 7)
        for j in range(6):
            y = 365+24*j
            a = 18 + j*7
            p.line([(960+side*a, y),(960-side*(a+6),y+24)], steel, 3)
    for w,y in [(35,216),(54,349),(103,414),(165,478)]:
        p.box(960-w/2, y, w, 11, steel, 2)
    p.d.arc((1770, 982, 2070, 1310), 180, 360, steel, 21)
    for x in (859,1061):
        p.box(x-22,551,44,14,steel,3)
    for x in [776,1132]:
        p.box(x, 78, 12, 570, PAPER)
    p.box(581, 287, 758, 10, PAPER)
    # Record shelves and book spines
    for offset in [0, 1550]:
        for j in range(8):
            h = 64+(j*13)%47
            p.box(offset+40+j*31, 287-h, 27, h, [RED,TEAL,PAPER,INK,GOLD][j%5], 3)
            p.box(offset+43+j*31, 294-h, 21, 5, "#FFC791")
        p.box(offset, 285, 370, 17, "#AE6144", 5)
        p.box(offset, 285, 370, 7, "#CA8256", 3)
    for x in [115,1805]:
        for dx,dy in [(-92,-125),(61,-145),(-32,-193),(90,-65),(-72,-54)]:
            p.line([(x,636),(x+dx,610+dy)], TEAL, 6)
            p.oval(x+dx,610+dy,30,53, "#408978" if dx>0 else "#275E60")
        p.poly([(x-70,585),(x+70,585),(x+54,684),(x-54,684)], RED)
        p.box(x-78,578,156,22,"#FF9261",6)
    p.box(580,565,760,108,"#69A39D",8)
    return p.finish().convert("RGB")


@lru_cache(maxsize=2)
def torso(right):
    p = Pen(520, 240)
    main, shadow = ("#1B8981","#136264") if right else ("#F2674B","#D34839")
    p.box(33, 54, 454, 310, main, 125)
    p.line([(106,134),(120,235)],shadow,8)
    p.line([(414,134),(400,235)],shadow,8)
    p.oval(260, 55, 84, 52, shadow)
    p.box(210, 0, 100, 90, "#B8664A" if right else "#DE896C", 39)
    if right:
        p.poly([(209,46),(259,90),(211,123),(181,64)],"#50B9A3")
        p.poly([(311,46),(261,90),(309,123),(339,64)],"#50B9A3")
        p.line([(260,95),(260,230)], shadow,5)
        for y in [123,163,203]:
            p.oval(274,y,5,5,PAPER)
    else:
        p.line([(171,66),(196,104),(260,137),(324,104),(349,66)],"#FFB18B",4)
        p.oval(260,137,12,12,GOLD)
    return p.finish()


@lru_cache(maxsize=32)
def head(right, blink, mouth):
    p = Pen(490, 484)
    hair,skin = ("#202B3E","#C87C55") if right else (BROWN,"#FFB28B")
    # Headphones and hair silhouette
    if not right:
        p.oval(190,99,93,70,hair)
        p.oval(200,87,66,52,"#693444")
        p.box(73,121,336,351,hair,132)
        p.oval(112,369,66,92,hair)
        p.oval(335,377,76,91,hair)
    p.oval(245,238,175,184,hair)
    p.d.arc((120,86,850,832),172,363,INK,34)
    p.d.arc((132,97,836,815),203,332,GOLD,11)
    p.box(373,220,66,130,INK,26)
    p.box(105,155,293,281,skin,122)
    p.oval(114,296,41,47,skin)
    p.oval(109,299,17,23,"#BE644D")
    if right:
        for x,y,r in [(138,164,66),(184,122,66),(248,118,79),(310,108,67),(361,142,62),(401,129,39)]:
            p.oval(x,y,r,r,hair)
        for x,y in [(169,120),(245,94),(321,98)]:
            p.d.arc(((x-33)*2,(y-21)*2,(x+33)*2,(y+54)*2),195,295,"#374255",11)
        p.poly([(129,284),(175,365),(222,392),(308,408),(373,364),(353,417),(315,446),(247,449),(181,424),(144,374)],hair)
    else:
        p.oval(188,184,109,69,hair)
        p.oval(348,153,66,83,hair)
        p.d.arc((208,232,566,466),18,125,"#844355",12)
        p.oval(138,351,11,16,GOLD)
    p.box(49,218,83,138,INK,36)
    p.box(48,229,63,116,GOLD,29)
    p.box(59,245,38,84,"#EE9943",19)
    p.box(68,263,13,46,PAPER,6)
    # Eyes, brows, cheeks and smile
    for x in [220,344]:
        p.d.arc(((x-27)*2,462,(x+25)*2,512),195,342,hair,12)
        if blink:
            p.line([(x-15,287),(x+14,287)],hair,6)
        else:
            p.oval(x+4,282,11,16,INK)
            p.oval(x+7,277,4,4,PAPER)
        if right:
            p.d.ellipse(((x-49)*2,484,(x+50)*2,656),outline=INK,width=10)
        else:
            p.oval(x,320,25,11,"#F48D78")
    if right:
        p.line([(269,277),(295,277)],INK,6)
        p.line([(125,267),(171,273)],INK,6)
    p.line([(289,282),(300,314),(281,318)],"#9B503D" if right else "#D97257",5)
    if mouth == 0:
        p.d.arc((488,645,646,731),12,156,BROWN,10)
    else:
        h = 12 + mouth*5
        p.oval(281,355,39-mouth*3,h,BROWN)
        p.box(258,356-h,45,9,"#FFFDF4",4)
        p.oval(281,348+h,17,6,"#F58077")
    im = p.finish()
    return ImageOps.mirror(im) if right else im


@lru_cache(maxsize=1)
def desk():
    p = Pen(1920,264)
    p.box(0,172,1920,92,"#BD6A49")
    p.box(0,171,1920,18,"#F6B870")
    for x in (678,1242):
        p.oval(x,195,101,12,"#995035")
        p.box(x-60,175,120,15,DARK,8)
        p.box(x-9,107,18,70,INK)
        p.box(x-55,50,110,91,INK,42)
        p.box(x-45,35,90,92,"#D69A72",33)
        p.box(x-40,7,80,112,INK,38)
        for j in range(5):
            p.box(x-27,29+13*j,54,5,"#63778A",3)
        p.oval(x,103,6,6,MINT)
    for x in [222,1698]:
        p.oval(x,205,77,10,"#9E5032")
        p.oval(x+51,156,29,30,PAPER)
        p.oval(x+51,156,16,17,"#F6B870")
        p.box(x-47,113,100,90,PAPER,19)
        p.oval(x+3,121,49,10,"#ECCDA4")
        p.oval(x+3,123,42,7,BROWN)
        p.oval(x+3,162,18,18,TEAL)
    return p.finish()


@lru_cache(maxsize=2)
def set_layer(hosts):
    im = Image.new("RGB", (1920, 1080), INK)
    im.paste(studio())
    for right, x in enumerate([448,1472]):
        if not hosts:
            break
        body = torso(right)
        im.paste(body, (x-260,481), body)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((49,35,473,113), 39, INK)
    for j,h in enumerate([13,26,42,22,12]):
        x = 82+j*10
        d.rounded_rectangle((x,74-h/2,x+5,74+h/2), 2, GOLD)
    label(d,(146,73),"Speak French Easy",33,PAPER,"Black","lm")
    d.rectangle((0,745,1920,1080), INK)
    return im


def room(scene, now, volume):
    if scene["type"] != "listen":
        im = set_layer(False).copy()
        im.paste(desk(), (0,496), desk())
        return im
    im = set_layer(True).copy()
    for right, x in enumerate([448,1472]):
        v = volume if scene.get("speaker") == right else 0
        blink = (now+right*1.97) % (3.1+right*.34) < .13
        sprite = head(right, blink, min(4, int(v*5+.35)))
        y = 103 + round(4*sin(now*2.7+right) + v*6)
        im.paste(sprite, (x-245,y), sprite)
    im.paste(desk(), (0,496), desk())
    return im


@lru_cache(maxsize=96)
def text_layer(text, translation, active):
    layer = Image.new("RGB",(1920,214), INK)
    d = ImageDraw.Draw(layer)
    size = 73
    while font(size).getlength(text)>1700 and size>32:
        size -= 2
    f = font(size)
    words = text.split()
    gap = f.getlength(" ")
    width = sum(f.getlength(w) for w in words) + (len(words)-1)*gap
    x = (1920-width)/2
    for j,word in enumerate(words):
        w = f.getlength(word)
        if j == active:
            d.rounded_rectangle((x-9,60-size*.68,x+w+9,60+size*.73), 15,GOLD)
        d.text((x,57), word, INK if j == active else PAPER, font=f, anchor="lm")
        x += w+gap
    label(d,(960,160),translation,43,"#ACE0DA","Regular")
    return layer


def badge(d, text):
    w = font(27).getlength(text) + 70
    d.rounded_rectangle((1865-w,43,1865,108),33,PAPER)
    label(d,(1865-w/2,75),text,27,INK,"Black")


def speak(im, scene, t, now, level):
    d = ImageDraw.Draw(im)
    badge(d, scene["tag"])
    # Audio-reactive equalizer
    d.rounded_rectangle((806,616,1114,712),48,INK)
    for j in range(27):
        x = 827+j*10
        h = 4+level*(12+18*abs(sin(j*.42+now*9)))*sin((j+1)*pi/28)
        d.rounded_rectangle((x,664-h,x+5,664+h),3,GOLD if j % 4 == 0 else MINT)
    i = sum(a <= t for a in scene["beats"])-1
    im.paste(text_layer(scene["fr"],scene["en"],i),(0,785))


@lru_cache(maxsize=12)
def card(kind, title, subtitle, note):
    im = Image.new("RGB",(1540,520), INK)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0,0,1539,519),57,PAPER)
    accent = RED if kind == "intro" else TEAL
    label(d,(770,79),kind.upper() if kind != "intro" else "SPEAK FRENCH EASY",
          34,accent,"Black")
    label(d,(770,200),title,106,INK,"Black",limit=1410)
    label(d,(770,318),subtitle,54,TEAL,"Bold",limit=1420)
    d.rounded_rectangle((148,397,1392,472),36,"#F6E5C8")
    label(d,(770,434),note,36,INK,"Bold",limit=1190)
    return im


def exercise(im, scene, t):
    d = ImageDraw.Draw(im)
    y = 174+int(55*max(0,1-t/.32)**3)
    d.rounded_rectangle((173,y-16,1747,y+540),69,INK)
    block = card(scene["type"], scene["fr"],scene["en"],scene["note"])
    im.paste(block,(190,y))
    if scene["type"] == "practice":
        remaining = scene["duration"]-t
        label(d,(960,855),"À vous !   •   Say it aloud",58,PAPER)
        for j in range(ceil(scene["duration"])):
            x = 960+60*(j-(ceil(scene["duration"])-1)/2)
            d.ellipse((x-14,933,x+14,961),GOLD if j<remaining else "#385268")
    else:
        label(d,(960,856),scene["footer"],55,PAPER,limit=1700)
        label(d,(960,948),scene["hint"],39,MINT,"Bold")


def quiz(im, scene, t):
    d = ImageDraw.Draw(im)
    revealed = t>=scene["reveal"]
    d.rounded_rectangle((135,136,1785,732),52,INK)
    d.rounded_rectangle((150,151,1770,717),41,PAPER)
    label(d,(960,233),scene["question"],65,INK,"Black",limit=1470)
    for i, option in enumerate(scene["options"]):
        y = 318+122*i
        ok = revealed and i == scene["answer"]
        d.rounded_rectangle((324,y,1596,y+99),28,MINT if ok else "#F3E4CB")
        d.ellipse((356,y+16,422,y+82),INK)
        label(d,(389,y+48),"ABC"[i],34,PAPER)
        label(d,(466,y+48),option,45,INK,"Heavy","lm",1050)
    if revealed:
        label(d,(960,856),scene["explanation"],57,MINT,limit=1710)
        label(d,(960,951),scene["meaning"],42,PAPER,"Regular",limit=1710)
    else:
        left = scene["reveal"]-t
        label(d,(870,895),"Choose your answer",54,PAPER)
        d.arc((1180,830,1310,960),-90,-90+360*left/scene["reveal"],GOLD,10)
        label(d,(1245,894),str(ceil(left)),58,GOLD)


def draw_frame(lesson, scene, t, now, volume, fraction):
    im = room(scene,now,volume)
    if scene["type"] == "listen":
        speak(im,scene,t,now,volume)
    else:
        if scene["type"] == "quiz":
            quiz(im,scene,t)
        else:
            exercise(im,scene,t)
        badge(ImageDraw.Draw(im), scene["tag"])
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((70,1034,1850,1045),5,"#425468")
    end = 70+1780*fraction
    d.rounded_rectangle((70,1034,end,1045),5,GOLD)
    d.ellipse((end-10,1029,end+10,1049),PAPER)
    return im
