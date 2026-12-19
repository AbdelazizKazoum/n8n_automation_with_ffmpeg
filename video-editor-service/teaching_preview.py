"""Create teaching-design proofs in a new directory, without voices or episode writes."""
import argparse
from pathlib import Path
import subprocess
from PIL import Image, ImageDraw
from art import font
from studio.episode import render_frame


def samples():
    def scene(fr, en, **kwargs):
        row = dict(type="listen", podcast=True, speaker=0, shot="focus", role="explanation",
                   duration=8, mouth=[[0,"soft"]], beats=[i*.35 for i in range(len(fr.split()))],
                   fr=fr, en=en, card=dict(fr=fr,en=en))
        row.update(kwargs)
        return row
    return [
        ("word",scene("Un croissant", "A croissant"),1),
        ("sentence",scene("Je voudrais un café, s’il vous plaît.", "I’d like a coffee, please."),1.4),
        ("repeat",scene("Je ne comprends pas.", "I don’t understand.", slow=True),.8),
        ("build",scene("Je voudrais un café, s’il vous plaît.", "I’d like a coffee, please.", shot="build",podcast=False),1.2),
        ("practice",scene("Je voudrais un café, s’il vous plaît.", "I’d like a coffee, please.", type="practice"),2),
        ("quiz",scene("Quelle expression choisir ?", "Which expression?", type="quiz", answer=1,
                      reveal=5, question="“I’d like…”",options=["Bonjour !","Je voudrais…","Au revoir !"],
                      meaning="I’d like…"),6),
    ]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    parser.add_argument("--before",type=Path)
    parser.add_argument("--motion",action="store_true",help="Also render an 18-second silent style preview")
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=False)
    sheet=Image.new("RGB",(1920,6*590),"#191c2c")
    for i,(name,scene,t) in enumerate(samples()):
        frame=render_frame(scene,t,t,.3,.4)
        frame.save(args.output/(name+".png"))
        left=Image.open(args.before/(name+".png")) if args.before else frame
        row=Image.new("RGB",(1920,590),"#191c2c")
        for column,picture in enumerate((left,frame)):
            x=960*column
            row.paste(picture.resize((960,540),Image.Resampling.LANCZOS),(x,50))
            d=ImageDraw.Draw(row)
            d.text((x+24,12),f'{"BEFORE" if column==0 and args.before else "AFTER"} · {name}',
                   font=font(26),fill="#ffd18b")
        row.save(args.output/(name+"-comparison.jpg"),quality=94)
        sheet.paste(row,(0,590*i))
    sheet.save(args.output/"comparison.jpg",quality=94)
    if args.motion:
        command=["ffmpeg","-nostdin","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24",
                 "-s","1920x1080","-r","15","-i","pipe:0","-an","-c:v","libx264",
                 "-preset","veryfast","-crf","20","-pix_fmt","yuv420p","-movflags","+faststart",
                 str(args.output/"modern-graphics.mp4")]
        with subprocess.Popen(command,stdin=subprocess.PIPE) as proc:
            for name,scene,_ in samples():
                for i in range(45):
                    t=i/15+(4 if name=="quiz" else 0)
                    proc.stdin.write(render_frame(scene,t,t,.3,.4).tobytes())
            proc.stdin.close()
            if proc.wait():
                raise RuntimeError("Teaching preview encode failed")
    print("Teaching proofs written to",args.output)


if __name__=="__main__":
    main()
