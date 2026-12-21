"""Measure the original Gemini recording; never modify its speed or silence."""


def assess_voice(script, seconds, timeline=None):
    target = script["target_seconds"]
    words = sum(len(turn["fr"].split()) for turn in script["turns"])
    overall = words * 60 / max(seconds, .001)
    report = dict(status="measured", blocking=False, timingPolicy="prompt_guided",
                  targetSeconds=target, recordingSeconds=round(seconds, 3),
                  words=words, overallWordsPerMinute=round(overall, 1),
                  audioSpeedChanged=False)
    if timeline is not None:
        # These are descriptive measurements, never acceptance thresholds.
        spoken = sum(max(.025, turn["words"][-1]["end"] - turn["words"][0]["start"])
                     for turn in timeline["turns"])
        within_turn = words * 60 / max(spoken, .001)
        report.update(withinTurnWordsPerMinute=round(within_turn, 1))
    return report
