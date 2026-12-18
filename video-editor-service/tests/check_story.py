"""Run inside the editor, optionally writing a contact sheet to standard output."""
from io import BytesIO
import json
from pathlib import Path
import sys
from PIL import Image, ImageChops
from studio.episode import render_frame

visuals={}
if len(sys.argv)>1:
    visuals=json.loads((Path("/episodes")/sys.argv[1]/"job.json").read_text())["visuals"]
sheet=Image.new("RGB",(1000,1124))
for i,kind in enumerate(("phone","clock","city","coffee","book","medium","portrait","recall")):
    scene=dict(type="listen",podcast=True,role="memory",illustration=kind,
               speaker=i%2,shot=kind if i>=5 else "illustrated",visuals=visuals,
               card=dict(fr="Un soir à Paris",en="An evening in Paris"),
               fr="Qu'avez-vous entendu ?",en="What did you hear?",mouth=[[0,"soft"]],
               beats=[.1,.25,.5],duration=5,camera_duration=6,camera_offset=.1)
    if kind=="recall":
        scene.update(type="recall")
    first=render_frame(scene,.3,1,.2,.4)
    second=render_frame(scene,1.7,2.4,.2,.4)
    if i<5:
        x=(1-i%2)*960
        crop=(x,0,x+960,740)
        assert ImageChops.difference(first.crop(crop),second.crop(crop)).getbbox(),kind
    assert first.size==second.size==(1920,1080)
    sheet.paste(second.resize((500,281)),(500*(i%2),281*(i//2)))
if len(sys.argv)>1:
    out=BytesIO()
    sheet.save(out,"JPEG",quality=92)
    sys.stdout.buffer.write(out.getvalue())
else:
    print("Story cameras, illustrations and listening challenge OK")
