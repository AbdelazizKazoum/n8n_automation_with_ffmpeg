"""Draw the approved 2D host motion using the existing Pillow/SVG artwork."""
from functools import lru_cache
from math import floor
from PIL import Image

from .hosts import arm, body, expression, place, portrait
from .motion import clamp, conversation_pose, mouth_at, smooth


def opacity(part, amount):
    result = part.copy()
    result.putalpha(result.getchannel("A").point(lambda alpha: round(alpha*clamp(amount))))
    return result


def position(im, part, x, y, right):
    """Retain subpixel breathing/gaze translation with mirrored host placement."""
    left, top = floor(x), floor(y)
    dx, dy = x-left, y-top
    if dx or dy:
        part = part.transform(part.size, Image.Transform.AFFINE, (1, 0, -dx, 0, 1, -dy),
                              resample=Image.Resampling.BICUBIC)
    place(im, part, left, top, right)


@lru_cache(32)
def shoulders(right, outfit, color, angle):
    return body(right, outfit, color).rotate(-angle, Image.Resampling.BICUBIC, center=(350, 330))


@lru_cache(32)
def forearm(right, color, watch, angle):
    return arm(right, False, color, watch).rotate(angle, Image.Resampling.BICUBIC, center=(95, 213))


def act(im, right, scene, t, now, volume, cafe, close):
    # Imported here to keep the legacy performer independent and avoid a cycle.
    from .performance import mouth
    style = scene.get("visuals", {}).get("lucas" if right else "emma", {})
    outfit, color = style.get("outfit"), style.get("color")
    if (outfit, color) == (("knit", "#288989") if right else ("blazer", "#f36954")):
        outfit = color = None
    levels = scene.get("_animation_levels")
    if levels:
        volume = levels[min(len(levels)-1, max(0, round(t*scene["_animation_fps"])))]
    info = scene.get("_animation_info")
    if info is None:
        start = now-t
        info = dict(start=start, scene=scene, teaching=close,
                    turn=dict(start=start, end=start+scene["duration"],
                              beats=[start+beat for beat in scene.get("beats", [])]))
    pose = conversation_pose(now, volume, info, right, scene.get("_animation_previous"))
    face = portrait(right, style.get("headphones", not cafe), style.get("hair"), style.get("earrings", True)).copy()
    eyes = expression(right, False, round(pose["brow"]*4)/4, round(pose["gaze"]*4)/4,
                      style.get("glasses"), round(pose["eyeOpen"]*24)/24, True)
    face.alpha_composite(eyes, (127, 161))
    previous, shape, mix = mouth_at(scene, t)
    speaking = smooth(.018, .10, volume) if pose["active"] else 0
    stress = smooth(.45, .72, volume)
    lips = Image.new("RGBA", (110, 66))
    lips.alpha_composite(opacity(mouth(right, "rest", 0), (1-speaking)*(1-pose["smile"])))
    if pose["smile"]:
        lips.alpha_composite(opacity(mouth(right, "smile", 0), (1-speaking)*pose["smile"]))
    talking = Image.new("RGBA", (110, 66))
    talking.alpha_composite(opacity(mouth(right, previous, 0), 1-mix))
    talking.alpha_composite(opacity(mouth(right, shape, 0), (1-stress)*mix))
    talking.alpha_composite(opacity(mouth(right, shape, 1), stress*mix))
    lips.alpha_composite(opacity(talking, speaking))
    lips = lips.transform(lips.size, Image.Transform.AFFINE, (1, 0, 0, 0, 1/.88, 22-22/.88),
                          resample=Image.Resampling.BICUBIC)
    face.alpha_composite(lips, (237, 307))
    scale = pose["headScaleX"]
    face = face.transform(face.size, Image.Transform.AFFINE, (1/scale, 0, 244-244/scale, 0, 1, 0),
                          resample=Image.Resampling.BICUBIC)
    face = face.rotate(pose["headAngle"], Image.Resampling.BICUBIC, center=(244, 375))
    y = 43+pose["bodyY"]
    position(im, shoulders(right, outfit, color, round(pose["shoulderAngle"], 2)), 74, y+300, right)
    position(im, face, 189+pose["headX"], y+pose["headY"], right)
    position(im, forearm(right, color, style.get("watch", False), round(pose["armAngle"]*4)/4), 132, 510, right)
