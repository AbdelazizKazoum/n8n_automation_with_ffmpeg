"""Measure the original Gemini recording; never modify its speed or silence."""


def assess_voice(script, seconds, timeline=None):
    target = script["target_seconds"]
    words = sum(len(turn["fr"].split()) for turn in script["turns"])
    lower = target * .9
    upper = min(target * 1.1, 300 if script.get("format") == "podcast" else 180)
    overall = words * 60 / max(seconds, .001)
    report = dict(status="passed", targetSeconds=target, recordingSeconds=round(seconds, 3),
                  minimumSeconds=round(lower, 3), maximumSeconds=round(upper, 3),
                  words=words, overallWordsPerMinute=round(overall, 1), maximumOverallWpm=120,
                  audioSpeedChanged=False)
    problems = []
    if not lower <= seconds <= upper:
        problems.append(f"Recorded {seconds:.1f}s; target {target}s (accepted {lower:.0f}–{upper:.0f}s)")
    if overall > 120:
        problems.append(f"Overall delivery is {overall:.0f} words/min; maximum 120")
    if timeline is not None:
        # Exclude gaps between speakers so long pauses cannot hide rushed speech.
        spoken = sum(max(.025, turn["words"][-1]["end"] - turn["words"][0]["start"])
                     for turn in timeline["turns"])
        within_turn = words * 60 / max(spoken, .001)
        report.update(withinTurnWordsPerMinute=round(within_turn, 1), maximumWithinTurnWpm=130)
        if within_turn > 130:
            problems.append(f"Spoken turns are {within_turn:.0f} words/min; maximum 130")
    if problems:
        report.update(status="needs_rerecording", message=". ".join(problems) +
                      ". Original audio saved. Choose Record again with Gemini to request a corrected recording.")
    return report
