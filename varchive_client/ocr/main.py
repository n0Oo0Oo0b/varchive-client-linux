from PIL import ImageOps, Image, ImageFilter
from pytesseract import image_to_string

from varchive_client.model import PlayResult

type ExtractResult = tuple[float, PlayResult | None]


def ocr_text(img: Image.Image):
    img = img.convert("L")
    img = ImageOps.autocontrast(img)
    img = img.point(lambda x: 255 if x > 150 else 0)
    img = img.filter(ImageFilter.SHARPEN)
    return image_to_string(img, "eng+kor", "--psm 7").strip()


def _extract_song_select():
    pass


def _extract_song_select():
    pass
