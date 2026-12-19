"""Offline checks for typography, audio-driven emphasis and exercise readability."""
from copy import deepcopy
import unittest
from PIL import ImageChops
from art import font
from studio.learning_layout import pair_layout
from studio.teaching import aligned_word, flashcard, word_card, sentence_build, exercise, choice


class Teaching(unittest.TestCase):
    def test_highlight_follows_recorded_phrase_including_repetitions(self):
        scene=dict(fr="Oui, je voudrais un café. Je voudrais un café !",
                   card={"fr":"Je voudrais un café","en":"I’d like a coffee"},beats=list(range(10)))
        self.assertEqual(aligned_word(scene,0),-1)
        self.assertEqual(aligned_word(scene,2),1)
        self.assertEqual(aligned_word(scene,7),2)
        scene["card"]["fr"]="Un chocolat"
        self.assertEqual(aligned_word(scene,2),-1)

    def test_complete_text_fits_inside_reading_surface(self):
        pairs=[("Je voudrais un café, s’il vous plaît.","I’d like a coffee, please."),
               ("Une expression française assez longue à utiliser chaque jour", "A fairly long French expression you can use every day with your friends.")]
        for fr,en in pairs:
            fs,es,french,english,used=pair_layout(fr,en,774,454)
            self.assertGreaterEqual(fs,64)
            self.assertGreaterEqual(es,48)
            self.assertLessEqual(used,454)
            for text,rows,size,weight in ((fr,french,fs,"Black"),(en,english,es,"Medium")):
                self.assertEqual([i for row in rows for _,i in row],list(range(len(text.split()))))
                self.assertEqual(" ".join(t for row in rows for t,_ in row),text)
                self.assertTrue(all(font(size,weight).getlength(" ".join(t for t,_ in row))<=774 for row in rows))

    def test_highlight_stays_in_french_block_and_does_not_mutate_scene(self):
        scene=dict(fr="Un café",en="A coffee",beats=[0,.5],card={"fr":"Un café","en":"A coffee"})
        snapshot=deepcopy(scene)
        early=flashcard(scene,.1)
        late=flashcard(scene,.7)
        self.assertEqual(scene,snapshot)
        bounds=ImageChops.difference(early,late).getbbox()
        self.assertTrue(80<bounds[0]<bounds[2]<880)
        self.assertTrue(290<bounds[1]<bounds[3]<610)
        early.paste("red",(0,0,960,794))
        self.assertNotEqual(flashcard(scene,.1).getpixel((0,0)),early.getpixel((0,0)))

    def test_silent_letter_mark_is_local(self):
        plain=word_card("vous","you",silent=False)
        marked=word_card("vous","you",silent=True)
        bounds=ImageChops.difference(plain,marked).getbbox()
        self.assertIsNotNone(bounds)
        self.assertLess(bounds[2]-bounds[0],90)
        self.assertLess(bounds[3]-bounds[1],125)

    def test_only_timer_moves_while_learner_reads(self):
        scene=dict(fr="Je voudrais un café, s’il vous plaît.",en="I’d like a coffee, please.",duration=8)
        for recall in (False,True):
            first=exercise(scene,1,recall)
            second=exercise(scene,2,recall)
            bounds=ImageChops.difference(first,second).getbbox()
            self.assertGreaterEqual(bounds[0],1050)
            self.assertGreaterEqual(bounds[1],880)
            self.assertLessEqual(bounds[3],1006)

    def test_sentence_reveal_and_quiz_answer(self):
        first=sentence_build(False,0)
        final=sentence_build(False,2)
        self.assertTrue(ImageChops.difference(first,final).getbbox())
        quiz=dict(question="I’d like…",options=["Bonjour !","Je voudrais…","Au revoir !"],answer=1,reveal=5)
        before,after=choice(quiz,2),choice(quiz,6)
        self.assertEqual(before.getpixel((620,385)),after.getpixel((620,385)))
        self.assertNotEqual(before.getpixel((620,530)),after.getpixel((620,530)))


unittest.main()
