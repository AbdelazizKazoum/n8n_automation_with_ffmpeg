"""Create a human-friendly copy of a finished episode beside the production files."""
from datetime import datetime
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

import imageio_ffmpeg

EXPORT_ROOT = Path('/exports')
AUDIO_ROOT = Path('/audio/episodes')
VIDEO_ROOT = Path('/videos')


def episode_name(job):
    date = datetime.fromisoformat(job['created'].replace('Z', '+00:00')).date().isoformat()
    title = re.sub(r'[\\/<>:"|?*\x00-\x1f]+', ' ', job.get('title') or job['topic'])
    title = ' '.join(title.split()).strip('. ')[:70].rstrip('. ')
    return f"{date} - {title or 'Episode'} - {job['id']}"


def transcript(scenes):
    return '\n'.join(f"{('Emma', 'Lucas')[s['speaker']]}  {s['fr']}" for s in scenes
                     if s['type'] == 'listen') + '\n'


def metadata(job, scenes):
    spoken = [s for s in scenes if s['type'] == 'listen']
    questions = [s['fr'] for s in spoken if '?' in s['fr']]
    title = f"{job['title']} | French Podcast {job['level']} | Speak French Easy"[:100]
    description = (f"Apprenez le français avec Emma et Lucas. Dans cet épisode de Speak French Easy, "
                   f"ils parlent de {job['topic'].rstrip('.?!')}.\n\n"
                   "Écoutez la conversation et suivez les sous-titres en français et en anglais.\n")
    if questions:
        description += f"\nQuestion pour vous : {questions[-1]}\n"
    description += "\nAbonnez-vous pour d'autres conversations en français.\n"
    return title + '\n\n' + description


def copy_required(source, destination):
    if not source.is_file() or source.is_symlink():
        raise FileNotFoundError(f'Missing episode file: {source.name}')
    shutil.copy2(source, destination)


def export_episode(job, folder, export_root=EXPORT_ROOT):
    """Copy a verified job into an atomic, repeatable folder for editing or upload."""
    name = episode_name(job)
    target = export_root / name
    if target.exists():
        if (target / 'package.json').is_file():
            return target
        raise FileExistsError(f'Incomplete export already exists: {target.name}')
    scenes = json.loads((folder / 'script.json').read_text())['scenes']
    export_root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.assembling-', dir=export_root) as temporary:
        root = Path(temporary)
        for part in ('Video', 'Audio', 'Subtitles', 'Script', 'Thumbnail', 'YouTube Metadata'):
            (root / part).mkdir()
        copy_required(VIDEO_ROOT / (job['id'] + '.mp4'), root / 'Video' / (job['id'] + '.mp4'))
        copy_required(AUDIO_ROOT / (job['id'] + '.wav'), root / 'Audio' / 'complete-podcast.wav')
        for section in sorted(folder.glob('speech-*.wav')):
            copy_required(section, root / 'Audio' / section.name)
        for language in ('fr', 'en'):
            copy_required(folder / (language + '.srt'), root / 'Subtitles' / (language + '.srt'))
        copy_required(folder / 'script.json', root / 'Script' / 'production-script.json')
        if (folder / 'full-script.json').is_file():
            copy_required(folder / 'full-script.json', root / 'Script' / 'gemini-script.json')
        (root / 'Script' / 'spoken-french.txt').write_text(transcript(scenes), encoding='utf-8')
        (root / 'YouTube Metadata' / 'draft.txt').write_text(metadata(job, scenes), encoding='utf-8')
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        subprocess.run([ffmpeg, '-nostdin', '-v', 'error', '-ss', '5', '-i',
                        str(VIDEO_ROOT / (job['id'] + '.mp4')), '-frames:v', '1',
                        '-vf', 'scale=1280:720', '-q:v', '2',
                        str(root / 'Thumbnail' / 'thumbnail.jpg')], check=True, timeout=90)
        package = dict(id=job['id'], title=job.get('title'), created=job['created'],
                       duration=job.get('duration'), level=job.get('level'),
                       source='Speak French Easy episode studio')
        (root / 'package.json').write_text(json.dumps(package, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
        root.rename(target)
    return target
