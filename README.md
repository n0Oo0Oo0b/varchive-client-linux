# varchive-client-linux

Linux client for [https://v-archive.net/](https://v-archive.net/)

## Requirements

- uv with python >= 3.14
- [Tesseract](https://tesseract-ocr.github.io/tessdoc/Installation.html), including the Korean language pack (`tesseract-ocr-kor`)

## How to run

Save your `account.txt` file from [v-archive](https://v-archive.net/mypage) to the project directory.

Install dependencies:

```sh
> uv sync
```

Run the file watcher:

```sh
> uv run python varchive-client/autosubmit.py
```

You're ready to go! Take screenshots in-game and they will be automatically uploaded.
