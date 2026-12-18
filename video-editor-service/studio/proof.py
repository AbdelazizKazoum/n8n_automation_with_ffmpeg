"""Export a review sheet without encoding a movie. Run with python3 -m studio.proof."""
from pathlib import Path
from PIL import Image
from editor import read_lesson
from .renderer import draw_frame


def main():
    lesson = read_lesson(Path("/lessons/paris-a1.json"))
    sheet = Image.new("RGB",(1600,1350))
    for j,(idx,t) in enumerate([(0,1.7),(1,1.2),(7,1.15),(10,1.8),(15,2),(15,6)]):
        now = t + sum(s["duration"] for s in lesson["scenes"][:idx])
        frame = draw_frame(lesson,lesson["scenes"][idx],t,now,.66,now/44.8)
        sheet.paste(frame.resize((800,450),Image.Resampling.LANCZOS),(800*(j%2),450*(j//2)))
    sheet.save("/videos/paris-a1-preview.jpg",quality=95)


if __name__ == "__main__":
    main()
