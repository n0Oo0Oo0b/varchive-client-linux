import argparse
import logging
import os
import sys
from collections.abc import Iterable, Sequence
from functools import partial
from pathlib import Path

from PIL import Image, UnidentifiedImageError

from varchive_client.model import AccountAuth, submit_result
from varchive_client.ocr import extract_result
from varchive_client.song_data import ignore_cached_song_data
from varchive_client.watch import watch


logger = logging.getLogger(__name__)

config_base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
DEFAULT_ACCOUNT_PATH = config_base / "varchive_client" / "account.txt"

DEFAULT_ACCOUNT_PATH.parent.mkdir(parents=True, exist_ok=True)

DEFAULT_WATCH_DIR = Path.home() / ".local/share/Steam/userdata/1261357077/760/remote/960170/screenshots"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="varchive_client",
        description="Extract and submit DJMAX RESPECT V screenshots to v-archive.",
    )
    parser.add_argument(
        "--account",
        type=Path,
        default=DEFAULT_ACCOUNT_PATH,
        help=f"path to account.txt (default: {DEFAULT_ACCOUNT_PATH})",
    )
    parser.add_argument(
        "--watch",
        action="store_true",
        help="watch and autosubmit files from the Steam screenshot library",
    )
    parser.add_argument(
        "--watch-dir",
        type=Path,
        help="watch and autosubmit files from a custom directory",
    )
    parser.add_argument(
        "--ignore-cache",
        "--ignore-cached-songs",
        action="store_true",
        help="ignore cached songs.json and fetch fresh song data",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="detect scores without submitting them",
    )
    parser.add_argument(
        "--log-level",
        choices=("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"),
        default="WARNING",
        help="logging verbosity (default: WARNING)",
    )
    parser.add_argument(
        "files",
        metavar="FILE",
        nargs="*",
        help="screenshot files to submit, or '-' to read file paths from stdin",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    # CLI usage:
    # varchive_client [--account account.txt] [--watch-dir screenshots/] [...FILE | -]
    #   --account [file] : specify a path to an account file (default: ~/.config/varchive/account.txt)
    #   --watch : watch and autosubmit files from Steam screenshot library
    #   --watch-dir [directory] : watch and autosubmit files from a custom directory
    #   ...FILE : screenshot files to submit
    #   - : read file paths from stdin
    parser = build_parser()
    args = parser.parse_args(argv)
    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(levelname)s:%(name)s:%(message)s",
    )
    logger.debug("Parsed CLI arguments: %s", args)

    if args.watch_dir is not None:
        args.watch = True

    if args.watch and args.files:
        parser.error("FILE arguments cannot be used with --watch or --watch-dir")
    if not args.watch and not args.files:
        parser.error("provide at least one FILE, '-', --watch, or --watch-dir")

    ignore_cached_song_data(args.ignore_cache)
    if args.ignore_cache:
        logger.info("Ignoring cached songs.json for this run")

    auth = None
    if not args.dry_run:
        logger.debug("Loading account from %s", args.account.expanduser())
        try:
            auth = AccountAuth.from_file(args.account.expanduser())
        except OSError as exc:
            logger.error("Failed to read account file: %s", exc)
            parser.exit(1, f"varchive_client: failed to read account file: {exc}\n")
        except ValueError as exc:
            logger.error("Invalid account file: %s", exc)
            parser.exit(1, f"varchive_client: invalid account file: {exc}\n")
    else:
        logger.info("Dry-run mode enabled; scores will not be submitted")

    if args.watch:
        watch_dir = args.watch_dir or DEFAULT_WATCH_DIR
        if watch_dir is None:
            parser.exit(
                1,
                "varchive_client: could not find Steam screenshot directory; "
                "pass --watch-dir\n",
            )
        logger.info("Starting watch mode for %s", watch_dir)
        watch(watch_dir, partial(_submit_path, auth=auth, dry_run=args.dry_run))
        return 0

    logger.info("Processing %d input path(s)", len(args.files))
    return _submit_paths(auth, _iter_input_paths(args.files), dry_run=args.dry_run)


def _iter_input_paths(files: Iterable[str]) -> Iterable[Path]:
    for file in files:
        if file == "-":
            for line in sys.stdin:
                line = line.strip()
                if line:
                    yield Path(line).expanduser()
        else:
            yield Path(file).expanduser()


def _submit_paths(
    auth: AccountAuth | None,
    paths: Iterable[Path],
    *,
    dry_run: bool = False,
) -> int:
    failures = 0
    processed = 0
    for path in paths:
        processed += 1
        if not _submit_path(path, auth=auth, dry_run=dry_run):
            failures += 1
    logger.info("Finished processing %d path(s), %d failure(s)", processed, failures)
    return 1 if failures else 0


def _submit_path(
    path: Path,
    *,
    auth: AccountAuth | None,
    dry_run: bool = False,
) -> bool:
    logger.debug("Processing screenshot %s", path)
    try:
        with Image.open(path) as img:
            result = extract_result(img)
    except FileNotFoundError:
        logger.debug("Screenshot file not found: %s", path)
        print(f"{path.name}: file not found", file=sys.stderr)
        return False
    except (OSError, UnidentifiedImageError) as exc:
        logger.debug("Failed to open screenshot %s: %s", path, exc)
        print(f"{path.name}: failed to open image: {exc}", file=sys.stderr)
        return False

    if result is None:
        logger.info("No score detected in %s", path)
        print(f"{path.name}: no score found", file=sys.stderr)
        return False

    logger.info("Detected score in %s: %s", path, result)

    if validation_error := result.validate():
        logger.debug("Validation failed for %s: %s", path, validation_error)
        print(f"{path.name}: skipped {result}: {validation_error}", file=sys.stderr)
        return False

    if dry_run:
        logger.info("Dry run; skipping submission for %s", path)
        print(f"{path.name}: detected {result}")
        return True

    if auth is None:
        raise ValueError("auth is required unless dry_run is enabled")

    try:
        updated = submit_result(auth, result)
    except ValueError as e:
        logger.debug("Submission failed for %s: %s", path, e)
        print(e)
        return False

    action = "updated" if updated else "unchanged"
    logger.info("Submission complete for %s: %s", path, action)
    print(f"{path.name}: {action} {result}")
    return True


if __name__ == "__main__":
    # Add screenshot path to PATH for convenience
    os.environ["PATH"] = str(DEFAULT_WATCH_DIR) + os.pathsep + os.environ["PATH"]

    raise SystemExit(main())
