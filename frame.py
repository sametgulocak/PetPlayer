"""Cercevesiz pencere: boyutlandirma, surukleme, Windows ayarlari."""
import ctypes
import sys
from ctypes import wintypes

from PySide6.QtGui import QCursor
from PySide6.QtCore import QEvent, QTimer, Qt
from PySide6.QtWidgets import QPushButton

from icons import window_icon


EDGE = 5    # pencereyi boyutlandirmak icin kenar payi (piksel)


class FrameMixin:
    """Window sinifina eklenen cerceve davranislari."""

    def edges_at(self, pos):
        edges = Qt.Edges()
        if self.isMaximized() or self.isFullScreen():
            return edges
        if pos.x() < EDGE * 2:
            edges |= Qt.LeftEdge
        elif pos.x() >= self.width() - EDGE * 2:
            edges |= Qt.RightEdge
        if pos.y() < EDGE * 2:
            edges |= Qt.TopEdge
        elif pos.y() >= self.height() - EDGE * 2:
            edges |= Qt.BottomEdge
        return edges

    def mouseMoveEvent(self, event):
        edges = self.edges_at(event.position().toPoint())
        sides = bool(edges & (Qt.LeftEdge | Qt.RightEdge))
        ends = bool(edges & (Qt.TopEdge | Qt.BottomEdge))
        if sides and ends:
            falling = edges in (Qt.LeftEdge | Qt.TopEdge,
                                Qt.RightEdge | Qt.BottomEdge)
            self.setCursor(Qt.SizeFDiagCursor if falling else Qt.SizeBDiagCursor)
        elif sides:
            self.setCursor(Qt.SizeHorCursor)
        elif ends:
            self.setCursor(Qt.SizeVerCursor)
        else:
            self.unsetCursor()

    def mousePressEvent(self, event):
        edges = self.edges_at(event.position().toPoint())
        if event.button() == Qt.LeftButton and edges:
            self.windowHandle().startSystemResize(edges)

    def enable_snap(self):
        """Cercevesiz pencerede kenara yaslama kapanir; Windows'a bu pencerenin
        boyutlanabilir oldugunu soyleyip geri aciyoruz."""
        if sys.platform != "win32" or self.isFullScreen():
            return
        user32 = ctypes.windll.user32
        hwnd = wintypes.HWND(int(self.winId()))
        GWL_STYLE = -16
        style = user32.GetWindowLongW(hwnd, GWL_STYLE)
        # WS_CAPTION | WS_THICKFRAME | WS_MINIMIZEBOX | WS_MAXIMIZEBOX
        wanted = style | 0x00C00000 | 0x00040000 | 0x00020000 | 0x00010000
        if wanted != style:
            user32.SetWindowLongW(hwnd, GWL_STYLE, wanted)
            # SWP_FRAMECHANGED: yerini ve boyutunu degistirmeden yenile
            user32.SetWindowPos(hwnd, None, 0, 0, 0, 0, 0x0037)

    def is_caption(self, pos):
        """Bu nokta baslik cubugunun suruklenebilen kismi mi?"""
        bar = self.title_bar
        return (not self.isFullScreen()
                and bar.rect().contains(bar.mapFrom(self, pos))
                and not self.edges_at(pos)          # kenarlar boyutlandirma icin
                and not isinstance(self.childAt(pos), QPushButton))

    def nativeEvent(self, event_type, message):
        if sys.platform == "win32" and event_type == b"windows_generic_MSG":
            msg = wintypes.MSG.from_address(int(message))
            if msg.message == 0x0083:       # WM_NCCALCSIZE
                # Windows kendi beyaz cubugunu cizmesin: her yer icerik olsun.
                # Ekrani kaplarken pencere kenar kadar tasar, onu geri aliyoruz
                user32 = ctypes.windll.user32
                if user32.IsZoomed(wintypes.HWND(msg.hWnd)) and not self.isFullScreen():
                    rect = wintypes.RECT.from_address(msg.lParam)
                    # SM_CXSIZEFRAME + SM_CXPADDEDBORDER
                    # ekran olcegi %125, %150 ise kenar da buyur
                    dpi = user32.GetDpiForWindow(wintypes.HWND(msg.hWnd))
                    border = (user32.GetSystemMetricsForDpi(32, dpi)
                              + user32.GetSystemMetricsForDpi(92, dpi))
                    rect.left += border
                    rect.top += border
                    rect.right -= border
                    rect.bottom -= border
                return True, 0
            if msg.message == 0x0084:       # WM_NCHITTEST
                # "burasi baslik cubugu" (HTCAPTION) deyince surukleme, kenara
                # yaslama ve cift tikla buyutmeyi Windows kendisi yapar
                if self.is_caption(self.mapFromGlobal(QCursor.pos())):
                    return True, 2
        return False, 0

    def showEvent(self, event):
        super().showEvent(event)
        self.enable_snap()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() != QEvent.WindowStateChange or not hasattr(self, "title_bar"):
            return
        # tam ekrandan donunce pencere ayarlari sifirlanabiliyor
        QTimer.singleShot(0, self.enable_snap)
        full, maxed = self.isFullScreen(), self.isMaximized()
        self.title_bar.setVisible(not full)
        margin = 0 if full or maxed else EDGE
        self.setContentsMargins(margin, margin, margin, margin)
        self.title_bar.max_button.setIcon(window_icon("restore" if maxed else "max"))
        self.title_bar.max_button.setToolTip("Geri al" if maxed else "Ekranı kapla")
