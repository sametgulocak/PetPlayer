"""Dosya yollari. libmpv-2.dll bulunsun diye mpv'den once yuklenir."""
import os


# libmpv-2.dll bu dosyanin yanindan bulunsun
APP_DIR = os.path.dirname(os.path.abspath(__file__))
os.environ["PATH"] = APP_DIR + os.pathsep + os.environ.get("PATH", "")

# uygulama ikonu: main.py ile ayni klasorde durmali
ICON_FILE = os.path.join(APP_DIR, "icon.png")
