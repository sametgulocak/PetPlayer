"""Videonun cizildigi alan."""
import paths  # noqa: F401  (mpv'den ONCE olmali)

import mpv

from PySide6.QtCore import QByteArray, QTimer, Qt, Signal
from PySide6.QtWidgets import QLabel
from PySide6.QtGui import QOpenGLContext
from PySide6.QtOpenGLWidgets import QOpenGLWidget

from screens import RecentScreen, ResumePrompt
from widgets import VolumeBar


def get_proc_address(_, name):
    context = QOpenGLContext.currentContext()
    if context is None:
        return 0
    return int(context.getProcAddress(QByteArray(name)))


class VideoWidget(QOpenGLWidget):
    frame_ready = Signal()
    clicked = Signal()
    double_clicked = Signal()
    mouse_moved = Signal()
    hold_started = Signal()     # sag yarida basili tutuldu
    hold_ended = Signal()

    def __init__(self, player):
        super().__init__()
        self.player = player
        self.ctx = None
        self.pending_file = None
        self.proc_address = mpv.MpvGlGetProcAddressFn(get_proc_address)
        self.frame_ready.connect(self.update)
        self.setMouseTracking(True)
        # kisa tiklamayla karismasin diye basili tutma 0,35 sn sonra baslar
        self.hold_timer = QTimer(self)
        self.hold_timer.setSingleShot(True)
        self.hold_timer.setInterval(350)
        self.hold_timer.timeout.connect(self.hold_started)
        self.volume_bar = VolumeBar(self)
        self.resume_prompt = ResumePrompt(self)
        self.recent = RecentScreen(self)

        # sol ustteki bilgi yazisi
        self.info = QLabel(self)
        self.info.setStyleSheet(
            "background: rgba(0, 0, 0, 160); color: white; border-radius: 8px;"
            "padding: 8px 12px; font-size: 15pt;")
        self.info.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.info.move(20, 20)
        self.info.hide()
        self.info_timer = QTimer(self)
        self.info_timer.setSingleShot(True)
        self.info_timer.timeout.connect(self.info.hide)

    def show_info(self, text):
        self.info.setText(text)
        self.info.adjustSize()
        self.info.show()
        self.info_timer.start(1500)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.recent.setGeometry(self.rect())
        if not self.resume_prompt.isHidden():
            self.resume_prompt.place()
        bar = self.volume_bar
        bar.move(self.width() - bar.width() - 20,
                 (self.height() - bar.height()) // 2)

    def initializeGL(self):
        self.ctx = mpv.MpvRenderContext(
            self.player, "opengl",
            opengl_init_params={"get_proc_address": self.proc_address})
        # mpv baska bir is parcacigindan cagirir, sinyal ile arayuze aktariyoruz
        self.ctx.update_cb = self.frame_ready.emit
        if self.pending_file:
            self.player.play(self.pending_file)
            self.pending_file = None

    def paintGL(self):
        if self.ctx is None:
            return
        ratio = self.devicePixelRatioF()
        self.ctx.render(flip_y=True, opengl_fbo={
            "fbo": self.defaultFramebufferObject(),
            "w": int(self.width() * ratio),
            "h": int(self.height() * ratio)})

    def open(self, path):
        # OpenGL henuz hazir degilse dosyayi beklet
        if self.ctx is None:
            self.pending_file = path
        else:
            self.player.play(path)

    def shutdown(self):
        if self.ctx is not None:
            self.makeCurrent()
            self.ctx.free()
            self.ctx = None
            self.doneCurrent()

    def mousePressEvent(self, event):
        if (event.button() == Qt.LeftButton
                and event.position().x() > self.width() / 2):
            self.hold_timer.start()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.hold_timer.stop()
            self.hold_ended.emit()
            self.clicked.emit()

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.double_clicked.emit()

    def mouseMoveEvent(self, event):
        self.mouse_moved.emit()
