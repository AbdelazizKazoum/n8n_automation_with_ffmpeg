"""Rasterize our trusted SVG layers once, then animate in memory."""
from io import BytesIO
import subprocess
from PIL import Image


def gradient(name, colors, vertical=False, radial=False):
    stops = ''.join(f'<stop offset="{i/(len(colors)-1)}" stop-color="#{v}"/>' for i,v in enumerate(colors))
    if radial:
        return f'<radialGradient id="{name}">{stops}</radialGradient>'
    axis = 'x2="0%" y2="100%"' if vertical else 'x2="100%" y2="25%"'
    return f'<linearGradient id="{name}" {axis}>{stops}</linearGradient>'


def layer(w, h, svg, defs="", origin=(0,0)):
    source = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}"
        viewBox="{origin[0]} {origin[1]} {w} {h}" stroke-linecap="round" stroke-linejoin="round">
        <defs>{defs}</defs>{svg}</svg>'''
    png = subprocess.run(["rsvg-convert"], input=source.encode(), check=True, stdout=subprocess.PIPE)
    return Image.open(BytesIO(png.stdout)).convert("RGBA")
