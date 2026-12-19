"""Glyph-level regressions for accents, apostrophes, descenders and word emphasis."""
from math import ceil, floor
import unittest
import numpy as np
from PIL import Image, ImageDraw
from art import font
from studio.captions import draw_lines
from studio.learning_layout import text_lines


class Baselines(unittest.TestCase):
    def test_each_word_has_the_same_font_baseline(self):
        tokens=["un", "café,", "s’il", "vous", "plaît.", "Été", "déjà", "gyp"]
        for weight,centered in (("Black",False),("Medium",False),("Heavy",True),("Medium",True)):
            with self.subTest(weight=weight,centered=centered):
                size,y,width=74,50,1920
                f=font(size,weight)
                rows=[list(zip(tokens,range(len(tokens))))]
                im=Image.new("RGB",(width,200),"black")
                d=ImageDraw.Draw(im)
                if centered:
                    draw_lines(d,rows,size,y,width,"white",weight)
                    total=sum(f.getlength(t) for t in tokens)+f.getlength(" ")*(len(tokens)-1)
                    x=(width-total)/2
                else:
                    x=50
                    text_lines(d,rows,x,y,size,"white",weight)
                for token in tokens:
                    # Compare actual glyph bounds to a single common baseline, not ink tops.
                    crop=im.crop((floor(x)-1,0,ceil(x+f.getlength(token))+1,200))
                    actual=crop.getbbox()
                    expected=f.getbbox(token,anchor="ls")
                    baseline=y+f.getmetrics()[0]
                    self.assertAlmostEqual(actual[1],baseline+expected[1],delta=1,msg=token)
                    self.assertAlmostEqual(actual[3],baseline+expected[3],delta=1,msg=token)
                    x+=f.getlength(token)+f.getlength(" ")

    def test_highlight_never_moves_the_letters(self):
        rows=[[('café,',0),('s’il',1),('vous',2),('plaît.',3)]]
        def glyphs(active):
            im=Image.new("RGB",(1200,200),"white")
            text_lines(ImageDraw.Draw(im),rows,40,40,92,color="#191c2c",active=active)
            return np.all(np.asarray(im)==(25,28,44),axis=2)
        plain=glyphs(-1)
        for active in range(4):
            self.assertTrue(np.array_equal(plain,glyphs(active)))


unittest.main()
