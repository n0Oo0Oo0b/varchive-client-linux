# V-Archive linux client

> Disclaimer: this project is not affiliated with nor endorsed by the original creator of V-Archive.

Linux client for [https://v-archive.net/](https://v-archive.net/)

## Requirements

- [Tesseract](https://tesseract-ocr.github.io/tessdoc/Installation.html), including the Korean language pack (`tesseract-ocr-kor`)

## How to use

> NOTE: currently only 1440p screenshots from the following are supported:
> - Song select menu in freestyle
> - Freestyle result screen
> - Ladder game end screen
> - Ladder history screen

- Install with `pip install varchive-client-linux`
- Download your account.txt file to: `~/.config/varchive_client/account.txt`
- To upload specific screenshot(s): `varchive_client screenshot1.jpg screenshot2.jpg ...`
- To automatically submit screenshots from Steam: `varchive_client --watch`
    - If you want to watch a different path, use `varchive_client --watch-dir DIRECTORY`

## Command-line arguments

```
usage: varchive_client [-h] [--account ACCOUNT] [--watch] [--watch-dir WATCH_DIR] [--ignore-cache] [--dry-run]
                       [--log-level {DEBUG,INFO,WARNING,ERROR,CRITICAL}]
                       [FILE ...]

Extract and submit DJMAX RESPECT V screenshots to v-archive.

positional arguments:
  FILE                  screenshot files to submit, or '-' to read file paths from stdin

options:
  -h, --help            show this help message and exit
  --account ACCOUNT     path to account.txt (default: /home/danielgu/.config/varchive_client/account.txt)
  --watch               watch and autosubmit files from the Steam screenshot library
  --watch-dir WATCH_DIR
                        watch and autosubmit files from a custom directory
  --ignore-cache, --ignore-cached-songs
                        ignore cached songs.json and fetch fresh song data
  --dry-run             detect scores without submitting them
  --log-level {DEBUG,INFO,WARNING,ERROR,CRITICAL}
                        logging verbosity (default: WARNING)
```
