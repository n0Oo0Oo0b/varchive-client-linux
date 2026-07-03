import marimo

__generated_with = "0.23.10"
app = marimo.App(width="medium")

with app.setup:
    import marimo as mo

    import json
    from pathlib import Path
    import difflib

    import polars as pl
    import numpy as np
    import requests
    import pytesseract
    from PIL import Image, ImageEnhance, ImageFilter, ImageOps, ImageStat

    songs_path = Path(__file__).parent / "songs.json"
    songs = pl.from_dicts(json.load(songs_path.open()))

    asset_path = Path(__file__).parent / "assets"
    btn_assets = {b: np.array(Image.open(asset_path / f"{b}b.png")) for b in (4,5,6,8)}


@app.cell
def _():
    script_mode = False
    return (script_mode,)


@app.cell
def _():
    songs
    return


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    # OCR
    """)
    return


@app.cell
def _(script_mode):
    screenshot_path = Path("/home/danielgu/.local/share/Steam/userdata/1261357077/760/remote/960170/screenshots")

    get_img, set_img = mo.state("")

    if not script_mode:
        image_paths = [p for p in screenshot_path.iterdir() if not p.is_dir()]
        image_paths.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        image_paths = image_paths[:100]

        gallery = mo.hstack([
            mo.md(f"{mo.image(p, width=250)} {{button}}").batch(
                button=mo.ui.button(label="Select", on_click=lambda _, p=p: set_img(p))
            )
            for p in image_paths
        ], wrap=True, justify="start", align="start")

        mo.output.append(gallery)
    else:
        image_paths = []
    return (get_img,)


@app.cell
def _(get_img):
    mo.stop(get_img() == "")

    img = Image.open(get_img())
    print(img.size)
    img
    return (img,)


@app.cell
def _(img):
    def _cmp_img(a, b):
        diff = np.array(a).astype(float) - np.array(b).astype(float)
        return np.abs(diff).mean()

    r_btn = img.crop((110, 175, 800, 285))
    _comps = [(b, _cmp_img(r_btn, btn_assets[b])) for b in (4, 5, 6, 8)]
    button, _diff = min(_comps, key=lambda x: x[1])

    ok = _diff < 10
    mo.stop(not ok, mo.md("No button detected; Only song select images are supported"))

    mo.vstack([
        mo.image(r_btn, width=500),
        mo.md(f"Detected button: `{button}`"),
    ])
    return button, ok


@app.cell
def _(img, ok):
    mo.stop(not ok)

    _xranges = [(130, 280), (290, 440), (450, 600), (610, 760)]

    r_diff = [img.crop((a, 648, b, 690)) for a, b in _xranges]
    diff = max(range(4), key=lambda i: ImageStat.Stat(r_diff[i].convert("L")).mean[0])
    diff = ["NORMAL", "HARD", "MAXIMUM", "SC"][diff]

    mo.vstack([
        mo.hstack(r_diff, justify="start"),
        mo.md(f"Detected difficulty: `{diff}`")
    ])
    return (diff,)


@app.function
def preprocess_image(img, threshold=150, autocontrast=True):
    img = img.convert("L")
    if autocontrast:
        img = ImageOps.autocontrast(img)
    if threshold is not None:
        img = img.point(lambda x: 255 if x > threshold else 0)
    img = img.filter(ImageFilter.SHARPEN)
    return img


@app.cell
def _(img, ok):
    mo.stop(not ok)

    name = []
    _x = 2050
    while len(name) != 1:
        r_name = preprocess_image(img.crop((1032,712,_x,788)))

        ocr_name = pytesseract.image_to_string(r_name, lang="eng+kor", config="--psm 7").strip()
        name = difflib.get_close_matches(ocr_name, songs["name"], n=1, cutoff=0.6)
        _x -= 200

    name = name[0]
    mo.vstack([r_name, mo.md(f"Detected name: `{name}`")])
    return (name,)


@app.cell
def _(img, ok):
    mo.stop(not ok)

    r_score = preprocess_image(img.crop((220,775,400,810)))

    score = pytesseract.image_to_string(r_score, lang="eng", config="--psm 7").strip()
    score = float(score.removesuffix("%"))

    mo.vstack([
        mo.image(r_score, width=200),
        mo.md(f"Detected score: `{score:.2f}%`"),
    ])
    return (score,)


@app.cell
def _(img, ok):
    mo.stop(not ok)

    r_maxcombo = img.crop((530, 760, 615, 850)).convert("L")

    maxcombo = int((np.array(r_maxcombo) > 150).sum() > 50)

    mo.vstack([
        mo.image(r_maxcombo, width=150),
        mo.md(f"Detected max combo: `{"Yes" if maxcombo else "No"}`"),
    ])
    return (maxcombo,)


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    # Submission
    """)
    return


@app.cell
def _():
    duplicate_songs = songs["name"].filter(songs["name"].is_duplicated()).unique()
    return (duplicate_songs,)


@app.cell
def _():
    # Dev user: 1 95d6c422-52b4-4016-8587-38c46a2e7917

    auth_text = mo.ui.text(placeholder="account.txt contents")
    auth_text
    return (auth_text,)


@app.cell
def _(auth_text, button, diff, duplicate_songs, maxcombo, name, score):
    try:
        userNo, token = auth_text.value.split()
        userNo = int(userNo)
        acc_ok = True
    except ValueError:
        acc_ok = False

    error = []
    if not acc_ok:
        error.append(mo.md("Invalid credentials"))
    if name in duplicate_songs:
        error.append(mo.md("Duplicated song names not supported"))

    submit_btn = mo.ui.run_button(label="Submit score", disabled=bool(error))

    score_summary = {
        "name": name,
        "button": button,
        "pattern": diff,
        "score": score,
        "maxCombo": maxcombo,
    }

    score_summary = f"{name} {button}B {diff} {score:.2f}%{" +MC" * maxcombo}"

    mo.vstack([mo.md(score_summary), submit_btn, *error])
    return submit_btn, token, userNo


@app.function
# name, button, pattern, score, maxCombo [, dlc, composer]

def post_score(
    userNo: int,
    authorization_token: str,
    name: str,
    button: int,
    pattern: str,
    score: float,
    max_combo: int,
) -> dict:
    url = f"https://v-archive.net/client/open/{userNo}/score"

    headers = {
        "Authorization": authorization_token,
        "Content-Type": "application/json",
    }

    payload = {
        "name": name,
        "button": button,
        "pattern": pattern,
        "score": score,
        "maxCombo": max_combo,
    }

    response = requests.post(url, headers=headers, json=payload)

    # Raise an exception for HTTP errors (4xx, 5xx)
    #response.raise_for_status()

    return response.json()


@app.cell
def _(button, diff, maxcombo, name, score, submit_btn, token, userNo):
    mo.stop(not submit_btn.value)

    post_score(userNo, token, name=name, button=button, pattern=diff, score=score, max_combo=maxcombo)
    return


@app.cell
def _():
    return


if __name__ == "__main__":
    app.run()
