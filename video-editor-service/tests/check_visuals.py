"""Offline contracts for visual direction, phone captions and old timeline compatibility."""
from copy import deepcopy
from unittest import TestCase, main
from PIL import ImageChops, ImageColor
from art import font
from studio.captions import caption, layout, words, wrap
from studio.direction import direct, example
from studio.episode import render_frame
from studio.examples import LABELS


def line(fr="Je regarde la pizza.", **kw):
    s = dict(type="listen", podcast=True, role="discussion", shot="studio", speaker=0,
             fr=fr, en="I am looking at the pizza.", duration=9, mouth=[[0,"soft"]], beats=[0,.2,.4,.6])
    s.update(kw)
    return s


class Visuals(TestCase):
    def test_concrete_matches_and_fallback(self):
        for text, expected in [("Une pizza", "pizza"), ("À la gare", "train"),
                               ("Le téléphone", "phone"), ("Le carton fermé", "parcel"),
                               ("La télécommande", "remote"), ("Une librairie", None),
                               ("Nous discutons ensemble", None), ("Ça marche !", None)]:
            self.assertEqual(example(text), expected)

    def test_legacy_copies_keep_all_audio_and_subtitle_contracts(self):
        original = [line(), line("Bonjour !", role="welcome"),
                    line(shot="focus",card={"fr":"Une pizza","en":"A pizza"}),
                    dict(type="recall",duration=5,fr="Pourquoi ?",en="Why?")]
        snapshot = deepcopy(original)
        result = direct(original)
        self.assertEqual(original, snapshot)
        for a,b in zip(original,result):
            for field in ("type","duration","speaker","fr","en","audio","start","beats","mouth"):
                self.assertEqual(a.get(field),b.get(field))
        self.assertEqual(result[0]["illustration"], "pizza")
        self.assertEqual(result[1:], original[1:])

    def test_held_shots_and_variation(self):
        rows = [line("Nous discutons ensemble.", duration=4, speaker=(i//3)%2) for i in range(18)]
        result = direct(rows)
        self.assertEqual({s["shot"] for s in result}, {"medium","speaker","studio"})
        for i,s in enumerate(result):
            self.assertGreaterEqual(s["camera_duration"],8)
            if i and s["camera_offset"]:
                self.assertEqual(s["shot"],result[i-1]["shot"])
                self.assertEqual(s["camera_offset"],result[i-1]["camera_offset"]+4)

    def test_phone_caption_geometry_and_highlight(self):
        fr = "Demain, nous allons prendre le train et retrouver nos amis devant la bibliothèque, puis nous irons au café ensemble."
        en = "Tomorrow we will take the train and meet our friends outside the library, then we will go to the café together."
        fs,es,french,english,height = layout(fr,en)
        self.assertGreaterEqual(fs,68)
        self.assertGreaterEqual(es,58)
        self.assertGreater(len(french),1)
        for lines,size,weight in ((french,fs,"Heavy"),(english,es,"Medium")):
            self.assertEqual([i for row in lines for _,i in row],list(range(len(words(fr if weight=="Heavy" else en)))))
            for row in lines:
                self.assertLessEqual(font(size,weight).getlength(" ".join(t for t,_ in row)),1728)
        first=caption(fr,en,-1)
        active=caption(fr,en,french[-1][0][1])
        box=ImageChops.difference(first,active).getbbox()
        self.assertIsNotNone(box)
        self.assertGreaterEqual(box[0],96)
        self.assertLessEqual(box[2],1824)
        self.assertLess(box[3],height-22)
        # All ink stays inside safe edges and above the progress bar.
        background=first.copy(); background.paste(ImageColor.getrgb("#191c2c"),(0,0,1920,height))
        bounds=ImageChops.difference(first,background).getbbox()
        self.assertGreaterEqual(bounds[0],96)
        self.assertLessEqual(bounds[2],1824)
        self.assertGreater(bounds[1],20)
        self.assertLess(bounds[3],height-22)
        self.assertLessEqual(height,529)

    def test_typography_and_long_tokens(self):
        self.assertEqual(words("Oui ! Pourquoi ?"),["Oui !","Pourquoi ?"])
        rows=wrap("é"*120,74,1728)
        self.assertGreater(len(rows),1)
        self.assertEqual("".join(t for row in rows for t,_ in row),"é"*120)
        self.assertEqual({i for row in rows for _,i in row},{0})
        with self.assertRaisesRegex(ValueError,"split"):
            layout("beaucoup "*200,"many "*200)

    def test_reactions_and_caption_reserve(self):
        scenes = direct([line("Merci, c’est parfait !",duration=4),
                         line("Je regarde ce carton fermé, mais je préfère attendre encore un peu avant de savoir ce qu’il contient.", duration=4),
                         line("Tu es prêt ?",duration=4)])
        self.assertEqual(scenes[0]["reaction"],"warm")
        self.assertEqual(scenes[1]["reaction"],"attentive")
        self.assertEqual(scenes[0]["caption_height"],scenes[1]["caption_height"])
        self.assertEqual(caption(scenes[0]["fr"],scenes[0]["en"],0,scenes[0]["caption_height"]).height,
                         caption(scenes[1]["fr"],scenes[1]["en"],0,scenes[1]["caption_height"]).height)

    def test_all_cutaways_and_old_cameras_render(self):
        for kind in LABELS:
            scene=line(shot="illustrated",illustration=kind,example=True,card={"fr":"","en":""})
            frame=render_frame(scene,1,1,.2,.3)
            self.assertEqual(frame.size,(1920,1080))
        for shot in ("studio","medium","portrait","speaker","focus","illustrated"):
            scene=line(shot=shot,illustration="phone",card={"fr":"Un téléphone","en":"A phone"})
            self.assertEqual(render_frame(scene,1,1,.2,.3).size,(1920,1080))

    def test_long_exercises_and_closing_text(self):
        for kind in ("title","end","practice","recall"):
            scene=line(type=kind,level="A1",chapter=1,show=True,
                       fr="Demain, nous allons prendre le train et retrouver nos amis devant la bibliothèque, puis nous irons au café ensemble.",
                       en="Tomorrow we will take the train and meet our friends outside the library, then we will go to the café together.")
            frame=render_frame(scene,1,1,.2,.3)
            self.assertEqual(frame.size,(1920,1080))
            # The last 11 pixels are exclusively the progress bar.
            self.assertEqual(len(frame.crop((0,1069,1920,1080)).getcolors()),2)

    def test_quiz_panel_and_host_share_one_bottom_edge(self):
        scene=dict(type="quiz",podcast=True,duration=8,reveal=5,
                   question="A coffee",options=["Un café","Un livre","Un train"],
                   answer=0,meaning="A coffee")
        for t in (1,6):
            frame=render_frame(scene,t,t,.2,.5)
            # The answer area starts below both the 794px host view and board.
            # The old board protruded 38px into only its half of this strip.
            strip=frame.crop((0,794,1920,832))
            self.assertEqual(strip.getcolors(),[(1920*38,ImageColor.getrgb("#191c2c"))])


main()
