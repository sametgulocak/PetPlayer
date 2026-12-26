"""Son izlenenler ekrani ve "Devam et" kutusu."""
import os

from PySide6.QtWidgets import (
    QAbstractButton,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QWidget)
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtCore import QRectF, QSize, Qt, Signal

from common import fmt
from icons import icon
from storage import thumb_path


class RecentCard(QAbstractButton):
    """Kucuk kare, ne kadar izlendigi ve dosya adi."""
    remove_requested = Signal(str)
    WIDTH, HEIGHT = 208, 150

    def __init__(self, item, parent):
        super().__init__(parent)
        self.path = item["path"]
        self.ratio = min(1.0, item.get("position", 0) / (item.get("duration") or 1))
        self.image = QImage(thumb_path(self.path))
        self.setFixedSize(self.WIDTH, self.HEIGHT)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.NoFocus)
        self.setToolTip(self.path)
        self.setAttribute(Qt.WA_Hover)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#2c2e36" if self.underMouse() else "#212228"))
        p.drawRoundedRect(QRectF(self.rect()), 10, 10)

        frame = QRectF(8, 8, 192, 108)
        p.fillRect(frame, QColor("#000000"))
        if not self.image.isNull():
            size = self.image.size().scaled(192, 108, Qt.KeepAspectRatio)
            p.drawImage(QRectF(8 + (192 - size.width()) / 2,
                               8 + (108 - size.height()) / 2,
                               size.width(), size.height()), self.image)
        # izlenen kisim
        p.fillRect(QRectF(8, 118, 192, 4), QColor("#3a3c45"))
        p.fillRect(QRectF(8, 118, 192 * self.ratio, 4), QColor("#ff8a3d"))

        p.setPen(QColor("#e6e6e6"))
        name = p.fontMetrics().elidedText(
            os.path.basename(self.path), Qt.ElideMiddle, 192)
        p.drawText(QRectF(8, 125, 192, 20), Qt.AlignCenter, name)

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        remove = menu.addAction("Listeden kaldır")
        if menu.exec(event.globalPos()) == remove:
            self.remove_requested.emit(self.path)


class RecentScreen(QWidget):
    """Video acik degilken siyah alanda duran son izlenenler."""
    chosen = Signal(str)
    removed = Signal(str)
    GAP = 14

    def __init__(self, parent):
        super().__init__(parent)
        self.cards = []
        self.title = QLabel("Son izlenenler", self)
        self.title.setStyleSheet(
            "background: transparent; font-size: 14pt; font-weight: bold;")
        self.hide()

    def fill(self, items):
        for card in self.cards:
            card.hide()
            card.deleteLater()
        self.cards = []
        for item in items:
            if not os.path.exists(item["path"]):    # silinen / tasinan dosya
                continue
            card = RecentCard(item, self)
            card.clicked.connect(lambda _=False, path=card.path: self.chosen.emit(path))
            card.remove_requested.connect(self.removed)
            card.show()
            self.cards.append(card)
        self.setVisible(bool(self.cards))
        self.place()

    def place(self):
        """Pencereye sigdigi kadar karti ortalayarak diz."""
        width, height, gap = RecentCard.WIDTH, RecentCard.HEIGHT, self.GAP
        columns = max(1, min(4, len(self.cards), (self.width() - gap) // (width + gap)))
        rows = max(1, (self.height() - 50 - gap) // (height + gap))
        shown = min(len(self.cards), columns * rows)
        rows = (shown + columns - 1) // columns
        left = (self.width() - columns * (width + gap) + gap) // 2
        top = max(40, (self.height() - rows * (height + gap) + 40) // 2)
        self.title.adjustSize()
        self.title.move(left, top - 36)
        for i, card in enumerate(self.cards):
            row, column = divmod(i, columns)
            card.move(left + column * (width + gap), top + row * (height + gap))
            card.setVisible(i < shown)

    def resizeEvent(self, event):
        self.place()


class ResumePrompt(QWidget):
    """Videonun ustunde cikan "Devam et / Bastan oynat" secimi."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setAttribute(Qt.WA_StyledBackground)
        self.setObjectName("resume")
        self.setStyleSheet(
            "#resume { background: #212228; border-radius: 12px; }"
            "QPushButton { background: #2c2e36; padding: 10px 16px; font-size: 11pt; }"
            "QPushButton:hover { background: #3a3c45; }")
        row = QHBoxLayout(self)
        row.setContentsMargins(10, 10, 10, 10)
        row.setSpacing(10)
        self.resume_button = self.add_button(row, "play")
        self.restart_button = self.add_button(row, "restart")
        self.restart_button.setText("  Baştan oynat")
        self.hide()

    def add_button(self, row, icon_name):
        b = QPushButton()
        b.setIcon(icon(icon_name))
        b.setIconSize(QSize(18, 18))
        b.setFocusPolicy(Qt.NoFocus)
        row.addWidget(b)
        return b

    def ask(self, seconds):
        self.resume_button.setText(f"  Devam et ({fmt(seconds)})")
        self.show()
        self.place()

    def place(self):        # ust ortada dursun
        self.adjustSize()
        self.move((self.parentWidget().width() - self.width()) // 2, 20)
