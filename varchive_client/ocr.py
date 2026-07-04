from difflib import get_close_matches
import logging
from pathlib import Path

from PIL import ImageOps, Image, ImageFilter, ImageStat
from pytesseract import image_to_string
import numpy as np
import polars as pl

from varchive_client.model import PlayResult
from varchive_client.song_data import get_song_data


logger = logging.getLogger(__name__)

asset_path = Path(__file__).parent / "assets"
btn_assets = {b: Image.open(asset_path / f"{b}b.png") for b in (4,5,6,8)}
mc_asset = Image.open(asset_path / "maxcombo.png")


def extract_result(img: Image.Image) -> PlayResult | None:
    if res := _extract_song_select(img):
        logger.debug("Extracted result from song select screen: %s", res)
        return res
    if res := _extract_result_screen(img):
        logger.debug("Extracted result from result screen: %s", res)
        return res
    logger.debug("No result found in image")
    return None


def ocr_text(img: Image.Image, lang: str = "eng", extra_config: str = "") -> str:
    img = img.convert("L")
    img = ImageOps.autocontrast(img)
    img = img.point(lambda x: 255 if x > 150 else 0)
    img = img.filter(ImageFilter.SHARPEN)
    cfg = f"--psm 7 {extra_config}"
    return image_to_string(img, lang, cfg).strip()


def ocr_from_list(img: Image.Image, valid: pl.Series) -> str | None:
    for x in range(img.width, 0, -img.width // 5):
        ocr_name = ocr_text(img.crop((0, 0, x, img.height)), lang="eng+kor")
        matches = get_close_matches(ocr_name, valid, n=1, cutoff=0.6)
        if len(matches) == 1:
            logger.debug("Matched OCR text %r to %r", ocr_name, matches[0])
            return matches[0]
    logger.debug("No close OCR match found")
    return None


def img_diff(a: Image.Image, b: Image.Image) -> float:
    diff = np.array(a).astype(float) - np.array(b).astype(float)
    return float(np.abs(diff).mean())


def img_brightness(img: Image.Image) -> float:
    return ImageStat.Stat(img.convert("L")).mean[0]


def _extract_song_select(img: Image.Image) -> PlayResult | None:
    # Extract button
    r_btn = img.crop((110, 175, 800, 285))
    _comps = [(b, img_diff(r_btn, btn_assets[b])) for b in (4, 5, 6, 8)]
    button, _diff = min(_comps, key=lambda x: x[1])

    # Not close match, invalid screenshot
    if _diff > 10:
        logger.debug("Song select extraction rejected; button asset diff %.2f", _diff)
        return None

    # Extract pattern
    p = {"NORMAL": (130, 280), "HARD": (290, 440), "MAXIMUM": (450, 600), "SC": (610, 760)}
    r_pattern = {k: img.crop((a, 648, b, 690)) for k, (a, b) in p.items()}
    pattern = max(p, key=lambda x: img_brightness(r_pattern[x]))

    # Extract name
    valid_songs = get_song_data()["name"].unique()
    name = ocr_from_list(img.crop((1032, 712, 2050, 788)), valid_songs)

    # Extract score
    ocr_score = ocr_text(img.crop((220,775,400,810)))
    try:
        score = float(ocr_score.removesuffix("%"))
    except ValueError:
        logger.debug("Failed to parse song select score OCR text %r", ocr_score)
        score = -1

    # Extract max_combo
    r_combo = img.crop((530, 760, 615, 850)).convert("L")
    max_combo = bool((np.array(r_combo) > 150).sum() > 50)

    return PlayResult(name, button, pattern, score, max_combo)


def _extract_result_screen(img: Image.Image) -> PlayResult | None:
    ocr_pattern = ocr_text(img.crop((945, 114, 1066, 139)))
    p = get_close_matches(ocr_pattern, ["NORMAL", "HARD", "MAXIMUM", "SC"], n=1, cutoff=0.6)
    if len(p) != 1:
        logger.debug("Result screen extraction rejected; pattern OCR text %r", ocr_pattern)
        return None
    pattern = p[0]

    cropped = img.resize([218, 40], box=(964, 948, 1619, 1068))
    score_img = ImageOps.expand(cropped, (0, 10, 0, 10))
    ocr_score = ocr_text(score_img, extra_config="-c tessedit_char_whitelist=0123456789")
    try:
        score = (int(ocr_score) // 100) / 100
    except ValueError:
        logger.debug("Result screen extraction rejected; score OCR text %r", ocr_score)
        return None
    if score > 100:
        logger.debug("Result screen extraction rejected; score %.2f > 100", score)
        return None

    songs = get_song_data()
    name = ocr_from_list(img.crop((1030, 15, 1640, 65)), songs["name"].unique()) or ""
    composer = ocr_from_list(img.crop((1032, 63, 1628, 98)), songs["composer"].unique())

    ocr_button = ocr_text(
        img.crop((100, 30, 175, 135)),
        extra_config="-c tessedit_char_whitelist=4568",
    )
    try:
        button = int(ocr_button)
    except ValueError:
        logger.debug("Result screen extraction rejected; button OCR text %r", ocr_button)
        return None

    r_combo = img.crop((1365, 690, 1471, 794))
    max_combo = score == 100 or img_diff(r_combo, mc_asset) < 10

    return PlayResult(name, button, pattern, score, max_combo, composer=composer)
