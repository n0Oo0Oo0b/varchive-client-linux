from difflib import get_close_matches
import logging
from pathlib import Path
from typing import Literal, cast

from PIL import ImageOps, Image, ImageFilter, ImageStat
from pytesseract import image_to_string
import numpy as np
import polars as pl

from varchive_client.model import PatternKind, PlayResult
from varchive_client.song_data import get_song_data


PATTERN_NAMES = ["NORMAL", "HARD", "MAXIMUM", "SC"]
PATTERN_CHARS = "".join(set("".join(PATTERN_NAMES)))


logger = logging.getLogger(__name__)

asset_path = Path(__file__).parent / "assets"
btn_assets = {b: Image.open(asset_path / f"{b}b.png") for b in (4,5,6,8)}
mc_asset = Image.open(asset_path / "maxcombo.png")


def extract_result(img: Image.Image) -> PlayResult | None:
    logger.debug("Attempting song select extraction")
    if res := _extract_song_select(img):
        logger.debug("Extracted result from song select screen: %s", res)
        return res
    logger.debug("Attempting result screen extraction")
    if res := _extract_result_screen(img):
        logger.debug("Extracted result from result screen: %s", res)
        return res
    logger.debug("Attempting ladder end extraction")
    if res := _extract_ladder_end(img):
        logger.debug("Extracted result from ladder match: %s", res)
        return res
    logger.debug("Attempting ladder history extraction")
    if res := _extract_ladder_history(img):
        logger.debug("Extracted result from ladder history: %s", res)
        return res
    return None


def ocr_text(img: Image.Image, lang: str = "eng", char_whitelist: str | None = None) -> str:
    img = img.convert("L")
    img = ImageOps.autocontrast(img)
    img = img.point(lambda x: 255 if x > 150 else 0)
    img = img.filter(ImageFilter.SHARPEN)
    cfg = f"--psm 7"
    if char_whitelist is not None:
        cfg += f" -c tessedit_char_whitelist={char_whitelist}"
    return image_to_string(img, lang, cfg).strip()


def ocr_percentage(img: Image.Image) -> float | None:
    raw = ocr_text(img, char_whitelist="0123456789.%")
    try:
        return float(raw.removesuffix("%"))
    except ValueError:
        logger.debug("Failed to parse percentage: %r", raw)
    return None


def ocr_integer(img: Image.Image) -> int | None:
    raw = ocr_text(img, char_whitelist="0123456789.%")
    try:
        return int(raw)
    except ValueError:
        logger.debug("Failed to parse integer: %r", raw)
    return None


def ocr_button(img: Image.Image) -> Literal[4, 5, 6, 8] | None:
    raw = ocr_text(img, char_whitelist="4568B")
    try:
        value = int(raw.removesuffix("B"))
    except ValueError:
        logger.debug("Button extraction rejected; OCR result %r", raw)
        return None
    if value not in (4, 5, 6, 8):
        logger.debug("Invalid button detected; OCR result %r", raw)
        return None
    return value


def ocr_pattern(img: Image.Image) -> PatternKind | None:
    ocr_pattern = ocr_text(img, char_whitelist=PATTERN_CHARS)
    p = get_close_matches(ocr_pattern, PATTERN_NAMES, n=1, cutoff=0.6)
    if len(p) != 1:
        logger.debug("Pattern extraction rejected; pattern OCR text %r", ocr_pattern)
        return None
    return cast(PatternKind, p[0])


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
    p: dict[PatternKind, tuple[int, int]] = {"NORMAL": (130, 280), "HARD": (290, 440), "MAXIMUM": (450, 600), "SC": (610, 760)}
    r_pattern = {k: img.crop((a, 648, b, 690)) for k, (a, b) in p.items()}
    pattern = max(p, key=lambda x: img_brightness(r_pattern[x]))

    valid_songs = get_song_data()["name"].unique()
    name = ocr_from_list(img.crop((1032, 712, 2050, 788)), valid_songs)

    score = ocr_percentage(img.crop((220,775,400,810))) or -1

    r_combo = img.crop((530, 760, 615, 850)).convert("L")
    max_combo = bool((np.array(r_combo) > 150).sum() > 50)

    return PlayResult(name, button, pattern, score, max_combo)


def _extract_result_screen(img: Image.Image) -> PlayResult | None:
    pattern = ocr_pattern(img.crop((945, 114, 1066, 139)))
    if pattern is None:
        return None

    cropped = img.resize([218, 40], box=(964, 948, 1619, 1068))
    score_img = ImageOps.expand(cropped, (0, 10, 0, 10))
    if raw_score := ocr_integer(score_img):
        score = (raw_score // 100) / 100
    else:
        return None

    songs = get_song_data()
    name = ocr_from_list(img.crop((1030, 15, 1640, 65)), songs["name"].unique()) or ""
    composer = ocr_from_list(img.crop((1032, 63, 1628, 98)), songs["composer"].unique())

    button = ocr_button(img.crop((100, 30, 175, 135)))
    if button is None:
        return None

    r_combo = img.crop((1365, 690, 1471, 794))
    max_combo = score == 100 or img_diff(r_combo, mc_asset) < 10

    return PlayResult(name, button, pattern, score, max_combo, composer=composer)


def _extract_ladder_end(img: Image.Image) -> PlayResult | None:
    pattern = ocr_pattern(img.crop((539, 360, 672, 387)))
    if pattern is None:
        return None

    button = ocr_button(img.crop((118, 347, 173, 395)))
    if button is None:
        return None

    score = ocr_percentage(img.crop((140, 1019, 338, 1096))) or -1

    breaks = ocr_integer(img.crop((161, 1126, 321, 1175))) or 1
    max_combo = breaks == 0

    songs = get_song_data()
    name = ocr_from_list(img.crop((236, 216, 678, 265)), songs["name"].unique()) or ""
    composer = ocr_from_list(img.crop((236, 261, 678, 300)), songs["composer"].unique())

    return PlayResult(name, button, pattern, score, max_combo, composer=composer)


def _extract_ladder_history(img: Image.Image) -> PlayResult | None:
    button = ocr_button(img.crop((1714, 913, 1772, 940)))
    if button is None:
        return None

    pattern = ocr_pattern(img.crop((1779, 906, 1941, 944)))
    if pattern is None:
        return None

    if raw_score := ocr_integer(img.crop((1709, 989, 1849, 1020))):
        score = (raw_score // 100) / 100
    else:
        return None

    valid_songs = get_song_data()["name"].unique()
    name = ocr_from_list(img.crop((1702, 858, 2320, 909)), valid_songs) or ""

    max_combo = score == 100.0  # Cannot detect max combo from given screenshot

    return PlayResult(name, button, pattern, score, max_combo)
