import marimo

__generated_with = "0.23.13"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo
    from PIL import Image, ImageOps, ImageFilter
    from pytesseract import image_to_string
    import polars as pl

    from varchive_client.ocr import extract_result, ocr_text
    from varchive_client.model import PlayResult
    from varchive_client.song_data import get_song_data

    return (
        Image,
        ImageFilter,
        ImageOps,
        extract_result,
        get_song_data,
        image_to_string,
        mo,
        ocr_text,
        pl,
    )


@app.cell
def _(extract_result, img_result):
    extract_result(img_result)
    return


@app.cell
def _(Image):
    img_result = Image.open("/home/danielgu/.local/share/Steam/userdata/1261357077/760/remote/960170/screenshots/20260414124830_1.jpg")
    img_result
    return (img_result,)


@app.cell
def _(Image):
    img_result2 = Image.open("/home/danielgu/.local/share/Steam/userdata/1261357077/760/remote/960170/screenshots/20251109155142_1.jpg")
    img_result2
    return (img_result2,)


@app.cell
def _(extract_result, img_result2):
    result = extract_result(img_result2)
    result
    return (result,)


@app.cell
def _(ImageFilter, ImageOps, image_to_string, img_result2):
    img = img_result2.resize([218, 40], box=(964, 948, 1619, 1068))
    img = ImageOps.expand(
        img,
        border=(0, 10, 0, 10),
        fill="black"
    )
    img = img.convert("L")
    img = ImageOps.autocontrast(img)
    img = img.point(lambda x: 255 if x > 150 else 0)
    img = img.filter(ImageFilter.SHARPEN)


    image_to_string(img, "eng")
    #img
    return


@app.cell
def _(Image):
    img_ss = Image.open("/home/danielgu/.local/share/Steam/userdata/1261357077/760/remote/960170/screenshots/20260701193620_1.jpg")
    img_ss
    return


@app.cell
def _(mo):
    a = mo.ui.slider(start=0, stop=2560, full_width=True)
    b = mo.ui.slider(start=0, stop=2560, full_width=True)
    c = mo.ui.slider(start=0, stop=1440, full_width=True)
    d = mo.ui.slider(start=0, stop=1440, full_width=True)
    mo.vstack([a,b,c,d])
    return a, b, c, d


@app.cell
def _(a, b, c, d, img_result):
    rect = (a.value, c.value, b.value, d.value)
    im = img_result.crop(rect)
    print(rect)

    im
    return (im,)


@app.cell
def _(mo):
    run = mo.ui.run_button()
    run
    return (run,)


@app.cell
def _(im, mo, ocr_text, run):
    mo.stop(not run.value)

    # im.save("maxcombo.png")
    ocr_text(im)
    return


@app.cell
def _():
    return


@app.cell
def _(get_song_data, pl, result):
    get_song_data().filter(
        pl.col("name") == result.name,
        pl.col("composer") == result.composer if result.composer else True,
        pl.col("dlcCode") == result.dlc if result.dlc else True,
    )
    return


@app.cell
def _():
    return


if __name__ == "__main__":
    app.run()
