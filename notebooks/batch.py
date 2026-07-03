import marimo

__generated_with = "0.23.10"
app = marimo.App(width="medium")

with app.setup:
    import marimo as mo

    from pathlib import Path

    from PIL import Image
    import polars as pl

    from notebook import app as notebook_app, post_score


@app.cell
def _():
    screenshot_path = Path("/home/danielgu/.local/share/Steam/userdata/1261357077/760/remote/960170/screenshots")

    image_paths = [p for p in screenshot_path.iterdir() if not p.is_dir()]
    image_paths.sort(key=lambda p: p.stat().st_mtime, reverse=True)

    gallery = mo.hstack([
        mo.Html(f"{mo.image(p, width=300, caption=str(i))}")
        for i, p in enumerate(image_paths)
    ], wrap=True, justify="start", align="start").style(max_height="500px", overflow="scroll")

    gallery
    return (image_paths,)


@app.cell
def _(image_paths):
    slider = mo.ui.range_slider(0, len(image_paths), 1, full_width=True)
    slider
    return (slider,)


@app.cell
def _(slider):
    # Dev user: 1 95d6c422-52b4-4016-8587-38c46a2e7917

    auth_text = mo.ui.text(placeholder="account.txt contents")
    submit_btn = mo.ui.run_button(label="Submit scores")

    _a, _b = slider.value
    selection = range(_a, _b + 1)

    mo.hstack([mo.md(f"{len(selection)} files selected"), auth_text, submit_btn], justify="start")
    return auth_text, selection, submit_btn


@app.cell
def _(auth_text, image_paths, selection, submit_btn):
    mo.stop(not submit_btn.value)

    userNo, token = auth_text.value.split()
    userNo = int(userNo)

    _filter_keys = ["name", "button", "diff", "score", "maxcombo"]
    _key_mapping = {"diff": "pattern", "maxcombo": "max_combo"}

    for i in mo.status.progress_bar(selection):
        try:
            _, _vars = notebook_app.run(defs={"img": Image.open(image_paths[i])})
        except Exception as e:
            print(f"File {image_paths[i]} skipped due to processing failure")
            continue
        score = {_key_mapping.get(k, k): _vars[k] for k in _filter_keys}
        print(_vars["score_summary"])
        if score["score"] == 0:
            print("skipped")
            continue
        print(post_score(userNo, token, **score))
    return


@app.cell
def _():
    return


if __name__ == "__main__":
    app.run()
