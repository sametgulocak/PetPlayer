"""Kaldigi yer, son izlenenler ve kucuk kareler."""
import hashlib
import json
import os
import sys


# videolarin kaldigi yerler burada tutulur (kullanici klasorunde)
POSITIONS_FILE = os.path.join(os.path.expanduser("~"), ".videoplayer_positions.json")


def load_positions():
    try:
        with open(POSITIONS_FILE, encoding="utf-8") as file:
            data = json.load(file)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_positions(positions):
    try:
        with open(POSITIONS_FILE + ".tmp", "w", encoding="utf-8") as file:
            json.dump(positions, file, ensure_ascii=False)
        os.replace(POSITIONS_FILE + ".tmp", POSITIONS_FILE)
    except OSError as error:
        print("Kaldigi yer kaydedilemedi:", error, file=sys.stderr)


# son izlenenler listesi ve kucuk kareleri
RECENT_FILE = os.path.join(os.path.expanduser("~"), ".videoplayer_recent.json")


THUMB_DIR = os.path.join(os.path.expanduser("~"), ".videoplayer_thumbs")


RECENT_LIMIT = 8


def thumb_path(path):
    name = hashlib.sha1(path.encode("utf-8", "surrogatepass")).hexdigest()
    return os.path.join(THUMB_DIR, name + ".jpg")


def load_recent():
    try:
        with open(RECENT_FILE, encoding="utf-8") as file:
            return [item for item in json.load(file) if "path" in item]
    except (OSError, ValueError, TypeError):
        return []


def save_recent(items):
    try:
        with open(RECENT_FILE + ".tmp", "w", encoding="utf-8") as file:
            json.dump(items, file, ensure_ascii=False)
        os.replace(RECENT_FILE + ".tmp", RECENT_FILE)
    except OSError as error:
        print("Son izlenenler kaydedilemedi:", error, file=sys.stderr)


def remove_thumb(path):
    try:
        os.remove(thumb_path(path))
    except OSError:
        pass
