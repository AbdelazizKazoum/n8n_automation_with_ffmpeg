"""Approved prototype motion, evaluated from time rather than mutable frame state.

Keep these curves in parity with prototypes/host-motion/motion.mjs. Metadata is
attached to disposable render scenes only; saved timelines need no new fields.
"""
from math import floor, pi, sin


def clamp(value, low=0, high=1):
    return max(low, min(high, value))


def smooth(a, b, value):
    k = clamp((value-a)/(b-a))
    return k*k*(3-2*k)


def bump(t, at, length):
    k = (t-at)/length
    return sin(pi*k)**2 if 0 < k < 1 else 0


def blink_at(now, right):
    cycle = 4.3+right*.63
    k = floor(now/cycle)
    closed = 0
    for n in range(k-1, k+2):
        at = n*cycle+1.16+.43*sin(n*2.31+right)
        closed = max(closed, smooth(at, at+.08, now)*(1-smooth(at+.115, at+.24, now)))
    return 1-closed


def pose_at(now, level, info, right):
    scene, turn = info["scene"], info["turn"]
    active = scene.get("speaker") == right
    age = now-turn["start"]
    speaking = smooth(0, .6, age)*(1-smooth(turn["end"]-.6, turn["end"], now)) if active else 0
    response = 0 if active else max(bump(now, turn["end"]-.85, 1.05), .45*bump(age, 3.15, 1.3))
    question = "?" in scene.get("fr", "")
    phase = now+right*2.32
    accent = max((bump(now, beat-.24, 1.8) for beat in turn.get("beats", [])[3::9]), default=0)
    audience = smooth(0, .65, age) if info.get("teaching") else .75*bump(age, .8, 3.8) if active and not question else 0
    breathe = sin(phase*1.13)
    return dict(
        active=active,
        headAngle=.65*sin(phase*.82)+(1.4 if question else -.65)*speaking-2.7*response-.5*accent*speaking,
        headX=1.3*sin(phase*.51)+2.4*speaking,
        headY=.8*breathe+3.1*response+.6*speaking*level,
        headScaleX=1-.009*(1-audience),
        bodyY=1.15*breathe,
        shoulderAngle=.22*sin(phase*.64)-.24*speaking,
        armAngle=1.1+speaking*(2.4+6.2*accent)+1.6*response,
        gaze=6.5*(1-audience)+.45*sin(phase*.4),
        eyeOpen=blink_at(now, right),
        brow=(3.5 if question else 1.2)*speaking+2.6*response,
        smile=0 if active else response*.42)


def conversation_pose(now, level, info, right, previous=None):
    current = pose_at(now, level, info, right)
    mix = smooth(info["start"], info["start"]+.3, now)
    if previous is None or mix == 1:
        return current
    old = pose_at(now, level, previous, right)
    # bool is a subclass of int in Python; speaker ownership must switch now.
    return {key: value if isinstance(value, bool) else old[key]+(value-old[key])*mix
            for key, value in current.items()}


def mouth_at(scene, t):
    previous = shape = "rest"
    at = -1
    for time, cue in scene.get("mouth", []):
        if time > t+.025:
            break
        previous, shape, at = shape, cue, time
    return previous, shape, smooth(at-.025, at+.065, t)


def prepare(parts, mode, fps=30):
    """Compile global turn context, including across encoder worker boundaries.

    The caller supplies the raw visual RMS envelope on copied scene dictionaries.
    Audio/word/mouth timing and arrays consumed by the encoder are untouched.
    """
    if mode not in ("natural", "classic"):
        raise ValueError("PODCAST_ANIMATION must be natural or classic")
    result = [(dict(scene), levels) for scene, levels in parts]
    if mode == "classic":
        for scene, _ in result:
            for key in ("_animation", "_animation_raw_levels", "_animation_info", "_animation_previous",
                        "_animation_levels", "_animation_fps"):
                scene.pop(key, None)
        return result
    raw = [float(level) for scene, levels in result for level in scene.get("_animation_raw_levels", levels)]
    smoothed = [sum(weight*raw[int(clamp(f+j-2, 0, len(raw)-1))]
                    for j, weight in enumerate((1, 2, 3, 2, 1)))/9 for f in range(len(raw))]
    infos = []
    offset = 0
    for scene, levels in result:
        start, end = offset/fps, (offset+len(levels))/fps
        scene.pop("_animation_raw_levels", None)
        previous = infos[-1] if infos else None
        info = None
        if scene.get("podcast") and scene["type"] == "listen":
            if previous and previous["scene"].get("speaker") == scene.get("speaker"):
                turn = previous["turn"]
                turn["end"] = end
            else:
                turn = dict(start=start, end=end, beats=[])
            turn["beats"].extend(start+beat for beat in scene.get("beats", []))
            info = dict(start=start, turn=turn,
                        scene={"speaker": scene.get("speaker"), "fr": scene.get("fr", "")},
                        teaching=scene.get("shot") not in ("studio", "cafe", "medium", "portrait", "speaker"))
            scene.update(_animation="natural", _animation_info=info,
                         _animation_previous=previous,
                         _animation_levels=smoothed[offset:offset+len(levels)], _animation_fps=fps)
        infos.append(info)
        offset += len(levels)
    return result
