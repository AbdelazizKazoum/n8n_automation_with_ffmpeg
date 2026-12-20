"""Check that AAC encoding preserved the original proof recording's timing."""
import argparse
import json
from pathlib import Path
import wave

import numpy as np
from scipy.signal import correlate


def read(path):
    with wave.open(str(path)) as source:
        assert (source.getframerate(), source.getnchannels(), source.getsampwidth()) == (24000, 1, 2)
        return np.frombuffer(source.readframes(source.getnframes()), "<i2").astype(float)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    folder = parser.parse_args().folder
    original = read(folder/"dialogue.wav")
    decoded = read(folder/"decoded-audio-check.wav")
    length = min(len(original), len(decoded))
    a, b = original[:length], decoded[:length]
    correlation = correlate(b, a, mode="full", method="fft")
    left, right = length-1-240, length+240
    lag = int(np.argmax(correlation[left:right])+left-(length-1))
    score = float(np.corrcoef(a, b)[0, 1])
    assert abs(lag) <= 2, (lag, score)
    assert score > .98, score
    assert abs(len(decoded)-len(original)) <= 1024
    report = {"decodedCorrelation":score,"lagSamplesAt24kHz":lag,
              "sampleCountDifference":len(decoded)-len(original),"speakingSpeedPreserved":True}
    (folder/"audio-verification.json").write_text(json.dumps(report, indent=2)+"\n")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
