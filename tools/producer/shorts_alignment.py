"""French spelling equivalences for word alignment; visible dialogue stays intact."""
import re
import unicodedata

SMALL = ("zéro", "un", "deux", "trois", "quatre", "cinq", "six", "sept", "huit",
         "neuf", "dix", "onze", "douze", "treize", "quatorze", "quinze", "seize")


def number(n):
    if n < 17:
        return SMALL[n]
    if n < 20:
        return "dix " + SMALL[n-10]
    if n < 70:
        ten, unit = divmod(n, 10)
        stem = ("", "", "vingt", "trente", "quarante", "cinquante", "soixante")[ten]
        return stem + ((" et " if unit == 1 else " ") + SMALL[unit] if unit else "")
    if n < 80:
        return "soixante " + ("et " if n == 71 else "") + number(n-60)
    return "quatre vingts" if n == 80 else "quatre vingt " + number(n-80)


def spoken_letters(value):
    token = value.strip().strip(".,!?; ").lower()
    time = re.fullmatch(r"(\d{1,2})(?:h|:)(\d{2})?", token)
    if time and int(time[1]) < 24 and (not time[2] or int(time[2]) < 60):
        hour, minute = int(time[1]), int(time[2] or 0)
        token = "une heure" if hour == 1 else number(hour) + " heures"
        if minute:
            token += " " + number(minute)
    elif re.fullmatch(r"\d{1,2}", token):
        token = number(int(token))
    letters = "".join(c for c in unicodedata.normalize("NFKD", token.casefold()) if c.isalnum())
    # Whisper spelling ambiguity in identical French sounds, not missing speech.
    return {"se": "ce", "saitelle": "cestelle", "saitil": "cestil"}.get(letters, letters)
