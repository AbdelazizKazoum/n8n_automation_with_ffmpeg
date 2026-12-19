"""Offline visual direction on disposable scene copies, including legacy timelines."""
from copy import deepcopy
import re
import unicodedata
from .captions import layout


def terms(text):
    text = unicodedata.normalize("NFKD", text.casefold())
    return set(re.findall(r"[a-z]+", "".join(c for c in text if not unicodedata.combining(c))))


# Concrete nouns only. No substring matches, abstract mood guesses or network assets.
EXAMPLES = (
    ("pizza", "pizza pizzas"),
    ("parcel", "carton cartons colis parcel parcels cardboard"),
    ("remote", "telecommande remote"),
    ("phone", "telephone telephones portable portables smartphone smartphones phone phones notification notifications message messages"),
    ("screen", "ecran ecrans television televison tv screen screens"),
    ("train", "train trains gare metro railway"),
    ("shop", "magasin magasins courses panier shopping supermarket"),
    ("weather", "pluie pleut soleil meteo rain raining sunny weather"),
    ("map", "carrefour avenue rue rues adresse direction directions gauche droite map"),
    ("coffee", "cafe cafes coffee coffees tasse tasses the tea"),
    ("book", "livre livres bouquin roman book books library bibliotheque"),
    ("clock", "heure heures minute minutes horloge clock"),
)


def example(text):
    tokens = terms(text)
    return next((kind for kind, vocabulary in EXAMPLES if tokens.intersection(vocabulary.split())), None)


PROTECTED = {"welcome", "invite", "subscribe", "thanks", "goodbye", "recall", "question"}


def direct(scenes):
    """Aim for 8–16 second compositions, cutting only at caption boundaries.

    Explicit teaching/exercise shots stay intact. Recognised examples replace repeated
    story boards; unmatched story art remains supported. No audio or persisted fields
    are changed. Optional direction fields exist only in these in-memory copies.
    """
    out = deepcopy(scenes)
    block, elapsed, sequence = [], 0, 0

    def finish():
        nonlocal elapsed, sequence, block
        if not block:
            return
        duration = sum(s["duration"] for s in block)
        # Illustrate the concrete example actually spoken in this thought.
        chosen = next((example(s.get("fr", "")) for s in block if example(s.get("fr", ""))), None)
        mode = "illustrated" if chosen and sequence % 3 != 2 else ("medium", "speaker", "studio")[sequence % 3]
        if mode == "speaker" and len({s.get("speaker") for s in block}) > 1:
            mode = "medium"
        # Keep the set and badge stationary when a held shot crosses caption changes.
        reserve = max(layout(s["fr"], s["en"])[-1] for s in block)
        offset = 0
        for s in block:
            s.update(shot=mode, camera_offset=offset, camera_duration=duration, caption_height=reserve)
            if mode == "illustrated":
                s.update(illustration=chosen, example=True, card={"fr": "", "en": ""})
            positive = terms(s.get("fr", "")).intersection({"merci", "super", "parfait", "plaisir", "adore"})
            s["reaction"] = "curious" if "?" in s.get("fr", "") else "warm" if positive else "attentive"
            offset += s["duration"]
        sequence += 1
        block, elapsed = [], 0

    for s in out:
        eligible = (s["type"] == "listen" and s.get("role") not in PROTECTED
                    and s.get("shot", "studio") in {"studio", "medium", "portrait", "illustrated"})
        if s.get("shot")=="illustrated" and not example(s.get("fr", "")):
            eligible = False  # Keep an explicit legacy illustration when no replacement fits.
        if not eligible:
            finish()
            continue
        # A new thought/speaker or concrete object can start the next held shot.
        change = block and (s.get("speaker") != block[-1].get("speaker")
                            or example(s.get("fr", "")) != example(block[-1].get("fr", "")))
        if block and (elapsed >= 16 or elapsed >= 8 and change):
            finish()
        block.append(s)
        elapsed += s["duration"]
    finish()
    return out
