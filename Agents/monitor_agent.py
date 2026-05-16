import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_PATH = os.path.join(BASE_DIR, "logs", "error.log")


def check_failure():
    try:
        with open(LOG_PATH, "r", encoding="utf-8") as f:
            logs = f.readlines()
        logs = [l for l in logs if l.strip()]
        return logs if logs else None
    except FileNotFoundError:
        return None
