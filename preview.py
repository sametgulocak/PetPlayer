"""Zaman cubugundaki kare onizlemesi."""
import sys
import threading

import paths  # noqa: F401  (mpv'den ONCE olmali)

import mpv

from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtCore import QObject, QRectF, Qt, Signal
from PySide6.QtWidgets import QWidget


class Thumbnailer(QObject):
    """Onizleme kareleri icin sessiz ve goruntusuz ikinci bir mpv.

    Arayuz donmasin diye ayri is parcaciginda calisir; fare hizli gezerse
    aradaki istekler atlanir, yalnizca son konumun karesi cekilir."""
    ready = Signal(str, QImage)

    def __init__(self):
        super().__init__()
        self.wanted = None              # (dosya, saniye)
        self.stopping = False
        self.wake = threading.Event()
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()

    def request(self, path, seconds):
        self.wanted = (path, seconds)
        self.wake.set()

    def stop(self):
        self.stopping = True
        self.wake.set()
        self.thread.join(5)

    def run(self):
        player = mpv.MPV(
            vo="null", ao="null", aid="no", sid="no", pause=True,
            keep_open=True, hwdec="auto-copy-safe",
            vd_lavc_fast=True, vd_lavc_skiploopfilter="all",  # kucuk kare icin yeterli
            vf="lavfi=[scale=240:180:force_original_aspect_ratio=decrease]")
        arrived = threading.Event()     # istenen kare hazir
        player.event_callback("playback-restart")(lambda event: arrived.set())
        loaded = None
        while True:
            self.wake.wait()
            self.wake.clear()
            if self.stopping:
                break
            path, seconds = self.wanted
            try:
                if path != loaded:
                    arrived.clear()
                    player.command("loadfile", path)
                    if not arrived.wait(5):
                        continue
                    loaded = path
                if seconds is None:     # yalnizca onceden yukleme
                    continue
                # once en yakin ana kare (hemen gelir), sonra tam o an
                for mode in ("absolute+keyframes", "absolute+exact"):
                    arrived.clear()
                    player.command("seek", seconds, mode)
                    # fare baska yere gittiyse bu istegi birak
                    if not arrived.wait(3) or self.stopping:
                        break
                    shot = player.command("screenshot-raw", "video")
                    # 4. bayt bos (bgr0): RGB888'e cevirmezsek kare silik gorunur
                    image = QImage(
                        shot["data"], shot["w"], shot["h"], shot["stride"],
                        QImage.Format_RGB32).convertToFormat(QImage.Format_RGB888)
                    self.ready.emit(path, image)
                    if self.wake.is_set():
                        break
            except Exception as error:  # ses dosyasi, bozuk video vb.
                print("Onizleme alinamadi:", error, file=sys.stderr)
        player.terminate()


class SeekPreview(QWidget):
    """Ilerleme cubugunun ustunde kucuk kare ve sure."""

    def __init__(self, parent):
        super().__init__(parent)
        self.image = None
        self.text = ""
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.hide()

    def set_image(self, image):
        self.image = image
        self.fit()

    def fit(self):
        bottom = self.geometry().bottom()
        if self.image is None:
            self.resize(80, 28)
        else:
            self.resize(self.image.width() + 8, self.image.height() + 32)
        self.move(self.x(), bottom - self.height() + 1)
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#000000"))
        p.drawRoundedRect(QRectF(self.rect()), 8, 8)
        if self.image is not None:
            p.drawImage(4, 4, self.image)
        p.setPen(QColor("#ffffff"))
        p.drawText(QRectF(0, self.height() - 26, self.width(), 24),
                   Qt.AlignCenter, self.text)
