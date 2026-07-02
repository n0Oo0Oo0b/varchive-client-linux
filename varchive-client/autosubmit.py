import time

from PIL import Image
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

from notebook import app as notebook_app, post_score

notebook_app.run()


class VArchiveAutoSubmitter(FileSystemEventHandler):
    def __init__(self, userNo: int, token: str) -> None:
        super().__init__()
        self.userNo: int = userNo
        self.token: str = token

    def on_created(self, event):
        if event.is_directory:
            return
        print(f"New file detected: {event.src_path}")

        _filter_keys = ["name", "button", "diff", "score", "maxcombo"]
        _key_mapping = {"diff": "pattern", "maxcombo": "max_combo"}

        try:
            _, _vars = notebook_app.run(defs={"img": Image.open(event.src_path), "script_mode": True})
            score = {_key_mapping.get(k, k): _vars[k] for k in _filter_keys}
        except Exception as e:
            print(f"Failed to extract score: {e}")
            return

        if score["score"] == 0:
            print(f"Skipped score {_vars["score_summary"]}")
            return

        print(f"Submitting score {_vars["score_summary"]}")
        try:
            resp = post_score(self.userNo, self.token, **score)
        except Exception as e:
            print(f"Failed to submit score: {e}")
            return
        print(resp)


if __name__ == "__main__":
    path_to_watch = "/home/danielgu/.local/share/Steam/userdata/1261357077/760/remote/960170/screenshots"

    with open("account.txt") as f:
        userNo, token = f.read().strip().split()
        userNo = int(userNo)

    event_handler = VArchiveAutoSubmitter(userNo, token)
    observer = Observer()
    observer.schedule(event_handler, path=path_to_watch, recursive=False)

    observer.start()
    print("Watching for new files...")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()

    observer.join()
