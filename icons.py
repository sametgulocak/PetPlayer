"""Elle cizilen ikonlar."""
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap, QPolygonF
from PySide6.QtCore import QPointF, QRectF, Qt


def icon(kind):
    """Butun ikonlari kendimiz ciziyoruz, resim dosyasi gerekmiyor."""
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.transparent)
    p = QPainter(pixmap)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#e6e6e6"))
    if kind == "play":
        p.drawPolygon(QPolygonF([QPointF(18, 10), QPointF(54, 32), QPointF(18, 54)]))
    elif kind == "pause":
        p.drawRoundedRect(QRectF(16, 10, 11, 44), 3, 3)
        p.drawRoundedRect(QRectF(37, 10, 11, 44), 3, 3)
    elif kind in ("back", "forward"):
        # ortasinda 5 yazan dairesel ok; ileri olan, geri olanin aynasi
        p.save()
        if kind == "forward":
            p.translate(64, 0)
            p.scale(-1, 1)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor("#e6e6e6"), 5, Qt.SolidLine, Qt.RoundCap))
        p.drawArc(QRectF(8, 10, 48, 48), 90 * 16, -290 * 16)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#e6e6e6"))
        p.drawPolygon(QPolygonF([QPointF(20, 10), QPointF(34, 1), QPointF(34, 19)]))
        p.restore()
        font = p.font()
        font.setPixelSize(26)
        font.setBold(True)
        p.setFont(font)
        p.setPen(QColor("#e6e6e6"))
        p.drawText(QRectF(8, 11, 48, 48), Qt.AlignCenter, "5")
    elif kind == "restart":     # basa saran ikon
        p.drawRoundedRect(QRectF(12, 12, 9, 40), 3, 3)
        p.drawPolygon(QPolygonF([QPointF(52, 12), QPointF(24, 32), QPointF(52, 52)]))
    else:  # subtitle: ekranin altinda altyazi satirlari
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor("#e6e6e6"), 5))
        p.drawRoundedRect(QRectF(5, 11, 54, 42), 8, 8)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#e6e6e6"))
        for x, y, width in ((14, 32, 12), (31, 32, 19), (14, 41, 22), (41, 41, 9)):
            p.drawRoundedRect(QRectF(x, y, width, 5), 2, 2)
    p.end()
    return QIcon(pixmap)


def window_icon(kind):
    """Kucult / buyut / kapat ikonlari."""
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.transparent)
    p = QPainter(pixmap)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(QPen(QColor("#e6e6e6"), 5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    if kind == "min":
        p.drawLine(QPointF(14, 32), QPointF(50, 32))
    elif kind == "max":
        p.drawRoundedRect(QRectF(15, 15, 34, 34), 6, 6)
    elif kind == "restore":
        p.drawRoundedRect(QRectF(13, 22, 29, 29), 5, 5)
        p.drawPolyline(QPolygonF([QPointF(23, 13), QPointF(51, 13), QPointF(51, 41)]))
    else:  # close
        p.drawLine(QPointF(17, 17), QPointF(47, 47))
        p.drawLine(QPointF(47, 17), QPointF(17, 47))
    p.end()
    return QIcon(pixmap)


def speaker_icon(level, muted):
    """Ses seviyesine gore renkli hoparlor; sessizde gri, yaninda kirmizi carpi."""
    if muted:
        color = QColor("#777a85")
    else:
        color = QColor("#ff3b30" if level <= 33 else
                       "#ffd60a" if level <= 66 else "#30d158")
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.transparent)
    p = QPainter(pixmap)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    p.setBrush(color)
    p.drawPolygon(QPolygonF([
        QPointF(5, 23), QPointF(17, 23), QPointF(32, 9),
        QPointF(32, 55), QPointF(17, 41), QPointF(5, 41)]))
    p.setBrush(Qt.NoBrush)
    if muted:
        p.setPen(QPen(QColor("#ff3b30"), 6, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(41, 23), QPointF(59, 41))
        p.drawLine(QPointF(59, 23), QPointF(41, 41))
    else:
        # seviye arttikca dalga sayisi da artar
        p.setPen(QPen(color, 5, Qt.SolidLine, Qt.RoundCap))
        waves = 0 if level == 0 else 1 if level <= 33 else 2 if level <= 66 else 3
        for radius in (9, 17, 25)[:waves]:
            p.drawArc(QRectF(34 - radius, 32 - radius, 2 * radius, 2 * radius),
                      -45 * 16, 90 * 16)
    p.end()
    return QIcon(pixmap)
