"""Bounded image uploads and portable, frozen Reels appearance inputs."""
import base64
import hashlib
from io import BytesIO
import warnings

from shorts_store import save

MAX_UPLOAD = 10 * 1024 * 1024
MAX_PIXELS = 20_000_000


def store_image(root, content):
    # Only the separate Reels image needs Pillow; podcast imports stay lightweight.
    from PIL import Image, ImageOps, UnidentifiedImageError
    Image.MAX_IMAGE_PIXELS = MAX_PIXELS
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(content)) as source:
                if source.format not in {"PNG", "JPEG", "WEBP"}:
                    raise ValueError("Choose a PNG, JPEG or WebP image.")
                image = ImageOps.exif_transpose(source).convert("RGBA")
                image.thumbnail((2160, 3840))
                background = Image.new("RGB", image.size, "#f3e1c4")
                background.paste(image, mask=image.getchannel("A"))
                output = BytesIO()
                background.save(output, "JPEG", quality=92)
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError,
            Image.DecompressionBombWarning):
        raise ValueError("Choose a valid PNG, JPEG or WebP image, up to 20 megapixels.") from None
    data = output.getvalue()
    key = hashlib.sha256(data).hexdigest()
    folder = root / "backgrounds"
    folder.mkdir(exist_ok=True)
    path = folder / (key + ".jpg")
    if not path.exists():
        temporary = folder / (key + ".tmp")
        temporary.write_bytes(data)
        temporary.replace(path)
    return key


def save_appearance(folder, settings):
    image = folder / "background.jpg"
    save(folder / "appearance.json", {
        "leftCharacter": settings.get("left_character", "emma"),
        "rightCharacter": settings.get("right_character", "lucas"),
        "format": settings.get("format", "conversation"),
        "podcastSet": settings.get("podcast_set", "warm"),
        "showHeadphones": settings.get("show_headphones", True),
        "showMicrophones": settings.get("show_microphones", True),
        "showCharacters": settings.get("show_characters", True),
        "showDesk": settings.get("show_desk", settings.get("show_characters", True)),
        "backgroundImage": "data:image/jpeg;base64," + base64.b64encode(image.read_bytes()).decode()
        if image.is_file() else None,
    })
