"""Shared typography and surfaces for the learning graphics."""
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFilter
from art import font
from .captions import wrap
from .renderer import INK, PAPER, MINT, GREEN, CORAL

WHITE = "#fffaf1"
MUTED = "#52665f"
LINE = "#e5d9c5"


@lru_cache(6)
def canvas(width=960, height=794):
    im=Image.new("RGB",(width,height),PAPER)
    d=ImageDraw.Draw(im)
    # Quiet geometric detail stays outside the reading area.
    d.ellipse((width-270,-160,width+230,340),outline=LINE,width=2)
    d.ellipse((width-220,-110,width+180,290),outline=LINE,width=2)
    d.rounded_rectangle((48,34,94,40),3,CORAL)
    return im


def surface(im, box, radius=32):
    shadow=Image.new("RGBA",im.size)
    x0,y0,x1,y1=box
    ImageDraw.Draw(shadow).rounded_rectangle((x0,y0+10,x1,y1+10),radius,(25,28,44,20))
    shadow=shadow.filter(ImageFilter.GaussianBlur(12))
    im.paste(shadow,(0,0),shadow)
    d=ImageDraw.Draw(im)
    d.rounded_rectangle(box,radius,WHITE,LINE,2)


def pill(d, x, y, text, fill=MINT, size=27):
    f=font(size,"Bold")
    width=round(f.getlength(text))+40
    d.rounded_rectangle((x,y,x+width,y+48),24,fill)
    d.text((x+20,y+10),text,font=f,fill=INK,anchor="lt")
    return width


def pair_layout(fr,en,width,height,large=False):
    """Fit complete translations to a defined area; never truncate a phrase."""
    sizes=((120,58),(106,56),(96,54),(84,52),(74,50),(68,48),(64,48)) if large else (
        (92,60),(84,58),(76,56),(72,54),(68,52),(64,48))
    for fs,es in sizes:
        french=balanced(fr,fs,width,"Black")
        english=balanced(en,es,width,"Medium")
        used=len(french)*(fs+12)+44+len(english)*(es+10)
        if used<=height:
            return fs,es,french,english,used
    raise ValueError("Teaching text exceeds its readable area; use a shorter bilingual card")


def balanced(text,size,width,weight):
    lines=wrap(text,size,width,weight)
    f=font(size,weight)
    gap=f.getlength(" ")
    def length(row):
        return sum(f.getlength(token) for token,_ in row)+max(0,len(row)-1)*gap
    # Avoid leaving a single short word on its own line. Keep audio word indices.
    for _ in range(len(lines)):
        for i in range(len(lines)-1):
            left,right=lines[i:i+2]
            while len(left)>1:
                a,b=length(left),length(right)
                token=left[-1]
                extra=f.getlength(token[0])+gap
                if b+extra>width or abs(a-extra-b-extra)>=abs(a-b):
                    break
                right.insert(0,left.pop())
    return lines


def text_lines(d, lines, x, y, size, color=INK, weight="Black", active=-1):
    f=font(size,weight)
    ascent=f.getmetrics()[0]
    accent_top=f.getbbox("ÀÉÊÎÔÛÇgjpqy",anchor="ls")[1]
    gap=f.getlength(" ")
    bounds=[]
    for line in lines:
        left=x
        baseline=y+ascent
        for text,index in line:
            length=f.getlength(text)
            if index==active:
                d.rounded_rectangle((left-5,min(y-4,baseline+accent_top-4),left+length+5,y+size+10),12,MINT)
            # A shared font baseline prevents accents and apostrophes lifting neighbours.
            d.text((left,baseline),text,font=f,fill=color,anchor="ls")
            bounds.append((left,y,left+length,y+size+10))
            left+=length+gap
        y+=size+12 if weight=="Black" else size+10
    return y,bounds


def bilingual(d, fr, en, box, active=-1, large=False, silent=False):
    x,y,right,bottom=box
    fs,es,french,english,used=pair_layout(fr,en,right-x,bottom-y,large)
    # Centre the block vertically while retaining one shared left edge.
    y+=max(0,(bottom-y-used)/2)
    y,bounds=text_lines(d,french,x,y,fs,active=active)
    if silent and bounds:
        last=french[-1][-1][0]
        left,top,right,_=bounds[-1]
        f=font(fs,"Black")
        width=f.getlength(last[-1])
        _,glyph_top,_,glyph_bottom=f.getbbox(last[-1],anchor="ls")
        baseline=top+f.getmetrics()[0]
        d.line((right-width,baseline+glyph_bottom,right,baseline+glyph_top),CORAL,5)
    d.line((x,y+16,min(right,x+88),y+16),CORAL,4)
    text_lines(d,english,x,y+44,es,MUTED,"Medium")
