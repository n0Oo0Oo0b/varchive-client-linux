import logging
import time
from collections.abc import Callable
from pathlib import Path

from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer


SubmitPath = Callable[[Path], bool]
logger = logging.getLogger(__name__)


class VArchiveEventHandler(FileSystemEventHandler):
    def __init__(self, submit_path: SubmitPath) -> None:
        super().__init__()
        self.submit_path = submit_path

    def on_created(self, event):
        if event.is_directory:
            logger.debug("Ignoring created directory: %s", event.src_path)
            return

        path = Path(event.src_path)
        logger.info("New file detected: %s", path)
        time.sleep(0.5)
        if not self.submit_path(path):
            logger.warning("Processing failed for detected file: %s", path)


def watch(watch_dir: Path, submit_path: SubmitPath) -> None:
    if not watch_dir.is_dir():
        logger.error("Watch directory does not exist: %s", watch_dir)
        raise SystemExit(f"varchive_client: watch directory does not exist: {watch_dir}")

    event_handler = VArchiveEventHandler(submit_path)
    observer = Observer()
    observer.schedule(event_handler, path=str(watch_dir), recursive=False)
    observer.start()

    logger.info("Watching %s", watch_dir)
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        logger.info("Stopping watcher after keyboard interrupt")
    finally:
        observer.stop()
        observer.join()
        logger.info("Watcher stopped")
