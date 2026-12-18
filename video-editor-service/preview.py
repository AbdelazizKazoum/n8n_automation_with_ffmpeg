"""Generate a contact sheet without encoding the whole video."""
import json
from pathlib import Path
from PIL import Image
from art import draw_frame

lesson = json.loads(Path("/lessons/etre-a1.json").read_text())
sheet = Image.new("RGB", (1440,1215))
for j,(index,t) in enumerate([(0,1),(2,1.2),(9,1.1),(10,2),(15,2),(15,6)]):
    frame = draw_frame(lesson,lesson["scenes"][index],t,t,.67,(j+1)/6)
    sheet.paste(frame.resize((720,405),Image.Resampling.LANCZOS), (720*(j%2),405*(j//2)))
sheet.save("/videos/etre-a1-preview.jpg", quality=93)
