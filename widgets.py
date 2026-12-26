"""Kaydiricilar, ses cubugu, sure yazisi ve baslik cubugu."""
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPixmap
from PySide6.QtCore import (
    QEasingCurve,
    QPointF,
    QRectF,
    QSize,
    QTimer,
    QVariantAnimation,
    Qt,
    Signal)
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QSlider,
    QStyle,
    QWidget)

from paths import ICON_FILE
from icons import window_icon


def smooth_animation(parent, on_step):
    """Bir degerden digerine sicramadan, kayarak gecis."""
    animation = QVariantAnimation(parent)
    animation.setDuration(220)
    animation.setEasingCurve(QEasingCurve.OutCubic)
    animation.valueChanged.connect(on_step)
    return animation


def glide(animation, start, end):
    animation.stop()
    animation.setStartValue(float(start))
    animation.setEndValue(float(end))
    animation.start()


class VolumeBar(QWidget):
    """Videonun saginda kisa sure gorunen dikey ses cubugu."""

    def __init__(self, parent):
        super().__init__(parent)
        self.level = 100
        self.shown = 100.0      # ekranda cizilen (kayan) deger
        self.animation = smooth_animation(self, self.set_shown)
        self.animation.setDuration(300)
        self.muted = False
        self.setFixedSize(54, 230)
        self.setStyleSheet("background: transparent;")
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.hide_timer = QTimer(self)
        self.hide_timer.setSingleShot(True)
        self.hide_timer.timeout.connect(self.hide)
        self.hide()

    def set_shown(self, value):
        self.shown = value
        self.update()

    def show_level(self, level, muted=False):
        if level != self.level:
            glide(self.animation, self.shown, level)
        self.level = level
        self.muted = muted
        self.show()
        self.update()
        self.hide_timer.start(1200)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)

        # yari saydam arka plan
        p.setBrush(QColor(0, 0, 0, 160))
        p.drawRoundedRect(QRectF(self.rect()), 12, 12)

        track = QRectF(20, 14, 14, 176)
        p.setBrush(QColor(255, 255, 255, 50))
        p.drawRoundedRect(track, 7, 7)

        # altta kirmizi, ortada sari, ustte yesil
        gradient = QLinearGradient(0, track.bottom(), 0, track.top())
        gradient.setColorAt(0.0, QColor("#ff3b30"))
        gradient.setColorAt(0.5, QColor("#ffd60a"))
        gradient.setColorAt(1.0, QColor("#30d158"))
        height = track.height() * self.shown / 100
        p.save()
        p.setClipRect(QRectF(track.left(), track.bottom() - height,
                             track.width(), height))
        p.setBrush(QColor("#777a85") if self.muted else gradient)
        p.drawRoundedRect(track, 7, 7)
        p.restore()

        p.setPen(QColor("#ffffff"))
        text = "Sessiz" if self.muted else f"%{round(self.shown)}"
        p.drawText(QRectF(0, 196, self.width(), 24), Qt.AlignCenter, text)


class SeekSlider(QSlider):
    """Tiklanan noktaya dogrudan atlayan kaydirici."""
    jumped = Signal(int)
    hovered = Signal(int)   # farenin x konumu
    left = Signal()

    def value_at(self, x):
        return QStyle.sliderValueFromPosition(
            self.minimum(), self.maximum(), x, self.width())

    def wheelEvent(self, event):
        # her yerde ayni davranis: tekerlek sesi ayarlar
        self.window().wheelEvent(event)

    def leaveEvent(self, event):
        self.left.emit()

    def _jump(self, event):
        value = self.value_at(int(event.position().x()))
        self.setValue(value)
        self.jumped.emit(value)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.setSliderDown(True)
            self._jump(event)

    def mouseMoveEvent(self, event):
        self.hovered.emit(int(event.position().x()))
        if self.isSliderDown():
            self._jump(event)

    def mouseReleaseEvent(self, event):
        self.setSliderDown(False)


class VolumeSlider(SeekSlider):
    """Alttaki ses kaydiricisi: deger aninda degisir, cizim kayarak yetisir."""

    def __init__(self):
        super().__init__(Qt.Horizontal)
        self.setRange(0, 100)
        self.setValue(100)
        self.shown = 100.0
        self.muted = False
        self.animation = smooth_animation(self, self.set_shown)
        self.animation.setDuration(300)
        self.valueChanged.connect(
            lambda value: glide(self.animation, self.shown, value))

    def set_shown(self, value):
        self.shown = value
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        radius = 6
        middle = self.height() / 2
        x = radius + (self.width() - 2 * radius) * self.shown / 100
        p.setBrush(QColor("#3a3c45"))
        p.drawRoundedRect(QRectF(0, middle - 2, self.width(), 4), 2, 2)
        p.setBrush(QColor("#777a85" if self.muted else "#ff8a3d"))
        p.drawRoundedRect(QRectF(0, middle - 2, x, 4), 2, 2)
        p.setBrush(QColor("#ffffff"))
        p.drawEllipse(QPointF(x, middle), radius, radius)


class TimeLabel(QLabel):
    double_clicked = Signal()

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.double_clicked.emit()


class TitleBar(QWidget):
    """Windows'un beyaz cubugu yerine kendi koyu baslik cubugumuz."""

    def __init__(self, window):
        super().__init__()
        self.main = window
        self.setFixedHeight(38)
        row = QHBoxLayout(self)
        row.setContentsMargins(12, 0, 4, 0)
        row.setSpacing(4)

        logo = QLabel()                 # uygulama ikonu
        logo.setPixmap(self.logo())
        row.addWidget(logo)
        row.addSpacing(6)

        self.title = QLabel("PetPlayer")
        self.title.setStyleSheet("color: #c9cad1; font-weight: bold;")
        # uzun dosya adi pencereyi genisletmesin
        self.title.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        window.windowTitleChanged.connect(self.title.setText)
        row.addWidget(self.title, 1)

        self.add_button(row, "min", "Küçült", window.showMinimized)
        self.max_button = self.add_button(row, "max", "Ekranı kapla", self.toggle_max)
        close = self.add_button(row, "close", "Kapat", window.close)
        close.setStyleSheet("QPushButton:hover { background: #e5484d; }")

    def logo(self):
        ratio = self.devicePixelRatioF()    # %125-150 olcekte de net olsun
        pixmap = QPixmap(ICON_FILE)
        if pixmap.isNull():                 # ikon dosyasi yoksa bos kalsin
            return pixmap
        side = round(24 * ratio)
        pixmap = pixmap.scaled(side, side, Qt.KeepAspectRatio,
                               Qt.SmoothTransformation)
        pixmap.setDevicePixelRatio(ratio)
        return pixmap

    def add_button(self, row, kind, tip, action):
        b = QPushButton()
        b.setIcon(window_icon(kind))
        b.setIconSize(QSize(16, 16))
        b.setFixedSize(42, 30)
        b.setToolTip(tip)
        b.setFocusPolicy(Qt.NoFocus)
        b.clicked.connect(action)
        row.addWidget(b)
        return b

    def toggle_max(self):
        if self.main.isMaximized():
            self.main.showNormal()
        else:
            self.main.showMaximized()

    def mousePressEvent(self, event):
        # surukleme isini Windows'a birak (kenara yaslama da calisir)
        if event.button() == Qt.LeftButton:
            self.main.windowHandle().startSystemMove()

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.toggle_max()
