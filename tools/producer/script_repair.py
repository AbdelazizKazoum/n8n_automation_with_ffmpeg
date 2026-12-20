"""Manual, resumable section repairs for rejected complete Gemini scripts."""
import json
import math
from copy import deepcopy

import full_script as full
from planning import clean, norm, save
from pacing import word_count


def load(folder):
    data = json.loads((folder / "full-script.json").read_text())
    if [s["section_number"] for s in data["sections"]] != list(range(1, 6)):
        raise ValueError("Expected five saved sections")
    clean(data["title"], 110)
    clean(data["englishTitle"], 120)
    return data


def budget(job):
    low, high = full.word_budget(job)
    return math.ceil(low / 5), math.floor(high / 5)


def validate_content(job, section, number):
    if not isinstance(section, dict) or section.get("section_number") != number:
        raise ValueError(f"Expected repaired section {number}")
    rows, _ = full.section_scenes(section, number, full.recording_count(job["minutes"]))
    if number == 1 and "speak french easy" not in norm(" ".join(row["fr"] for row in rows)):
        raise ValueError("Missing Speak French Easy welcome")
    return sum(word_count(row["fr"]) for row in rows)


def validate(job, section, number):
    # Word counts guide the writer; only content/structure can stop production.
    validate_content(job, section, number)


def working_section(job, folder, data, number):
    """Reuse structurally valid progress, including rejections from older versions."""
    best = data["sections"][number - 1]
    score = -1
    for candidate in [best, *[path for path in (
            folder / f"working-script-section-{number:02}.json",
            folder / f"rejected-script-section-{number:02}.json") if path.is_file()]]:
        try:
            section = json.loads(candidate.read_text()) if hasattr(candidate, "read_text") else candidate
            words = validate_content(job, section, number)
            if score < words:
                best, score = section, words
        except (KeyError, TypeError, ValueError):
            continue
    return best


def insertion_points(section):
    rows = section["description"]
    return [at for at in range(1, len(rows))
            if rows[at-1]["speaker"] != rows[at]["speaker"]
            or rows[at-1]["fr"].rstrip().rstrip('»"”').rstrip().endswith((".", "!", "?", "…"))]


def next_section(job, data):
    for number, section in enumerate(data["sections"], 1):
        try:
            validate(job, section, number)
        except (KeyError, TypeError, ValueError):
            return number
    return None


def resume(job, folder):
    # Recover a restart between saving the last repaired section and job status.
    try:
        data = load(folder)
    except (OSError, KeyError, TypeError, ValueError):
        return False
    original = deepcopy(data)
    data["sections"] = [working_section(job, folder, data, number) for number in range(1, 6)]
    if next_section(job, data) is not None:
        return False
    if data != original:
        backup = folder / "full-script-original.json"
        if not backup.exists():
            save(backup, original)
        save(folder / "full-script.json", data)
    full.compile_show(job, folder, data)
    return True


def request(job, folder):
    # A deliberate manual retry authorizes one pass over the failing sections.
    # An invalid response stops the job; it is never automatically requested again.
    if not job.get("retry") or not (folder / "full-script.json").is_file():
        return None
    try:
        data = load(folder)
        number = next_section(job, data)
        counts = [sum(word_count(row["fr"]) for row in s["description"]) for s in data["sections"]]
    except (KeyError, TypeError, ValueError):
        return None  # Malformed global structure requires another complete script.
    if number is None:
        return None
    low, high = budget(job)
    working = working_section(job, folder, data, number)
    current = sum(word_count(row["fr"]) for row in working["description"])
    brief = dict(topic=job["topic"], level=job["level"], minutes=job["minutes"],
                 section_number=number, french_word_minimum=low, french_word_maximum=high,
                 target_french_words=(low + high) // 2,
                 previous_french_words=sum(counts), previous_section_words=counts,
                 episode_title=data["title"], draft=working, working_section_words=current,
                 sections=[{key: s.get(key) for key in ("section_number", "title", "phrase")}
                           for s in data["sections"]],
                 previous_ending=data["sections"][number - 2]["description"][-8:] if number > 1 else [],
                 next_opening=data["sections"][number]["description"][:8] if number < 5 else [])
    prompt = (f"{full.PROMPT}\nNiveau {job['level']}. {full.LEVELS[job['level']]}\n\n"
              f"CORRECTION CIBLÉE : les cinq sections existent déjà. Pour CETTE demande, "
              f"renvoie UNIQUEMENT la section {number} complète au format imposé, sans objet "
              f"global ni tableau sections. Les autres sections seront conservées telles quelles. "
              f"Cette section contient actuellement {current} mots français. Le repère de durée "
              f"est {low} à {high} mots français prononcés, hors traduction et titres. "
              "Corrige les problèmes de structure et de sous-titres sans imposer un nombre exact de mots. "
              "Travaille sur le brouillon fourni et garde le fil avec la fin précédente et le "
              "début suivant. Si elle est trop courte, conserve ses idées et développe de vrais "
              "échanges avec des situations concrètes, des exemples différents et des explications "
              "utiles au niveau demandé. Pas de répétitions ni de bavardage pour remplir. Si elle "
              "est trop longue, resserre les échanges sans perdre le sens ni la progression. "
              "Garde l'accueil et les invitations brefs ; développe le sujet ou l'exercice concret. "
              "N'ajoute pas d'accueil en milieu d'épisode ni d'au revoir avant la dernière section. "
              "Conserve l'expression pédagogique si possible et rends-la distincte des autres. "
              "Préserve les sous-titres bilingues courts et fidèles, avec autant d'éléments que "
              "nécessaire. Chaque hôte peut continuer sur plusieurs éléments. Vérifie le budget "
              "de mots français de CETTE section avant de répondre.")
    return number, prompt, brief, full.SECTION, "replace"


def accept(job, folder, number, section, operation="replace", source_words=None):
    data = load(folder)
    expected = next_section(job, data)
    if number not in range(1, 6) or (expected is not None and number != expected):
        raise ValueError("Section repair no longer matches the saved draft")
    working = working_section(job, folder, data, number)
    working_path = folder / f"working-script-section-{number:02}.json"
    try:
        current = validate_content(job, working, number)
        if working != data["sections"][number - 1]:
            # Keep an older useful rejection even if this response is unusable.
            save(working_path, working)
    except (KeyError, TypeError, ValueError):
        current = -1
    if operation == "insert":
        try:
            if not isinstance(section, dict) or current != source_words or section.get("section_number") != number:
                raise ValueError("Insertion no longer matches the saved section")
            at = section["after_caption"]
            if type(at) is not int or at not in insertion_points(working):
                raise ValueError("Insert dialogue at a complete thought or speaker boundary")
            added = section["description"]
            if not isinstance(added, list) or not added:
                raise ValueError("Expected new bilingual dialogue")
            seen = {norm(row["fr"]) for row in working["description"]}
            for row in added:
                key = norm(row["fr"])
                if word_count(row["fr"]) >= 5 and key in seen:
                    raise ValueError("Added dialogue repeats an existing sentence")
                seen.add(key)
            merged = deepcopy(working)
            merged["description"][at:at] = added
            words = validate_content(job, merged, number)
            if words <= current:
                raise ValueError("Added dialogue makes no progress")
        except (KeyError, TypeError, ValueError):
            save(folder / f"rejected-script-insertion-{number:02}.json", section)
            raise
        section = merged
    try:
        validate(job, section, number)
    except (KeyError, TypeError, ValueError):
        save(folder / f"rejected-script-section-{number:02}.json", section)
        raise
    original = folder / "full-script-original.json"
    if not original.exists():
        save(original, data)
    data["sections"][number - 1] = section
    save(folder / "full-script.json", data)
    if next_section(job, data) is None:
        full.compile_show(job, folder, data)
