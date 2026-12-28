"""Video Player - programi buradan calistir."""
import ctypes
import locale
import sys

from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QIcon

import paths  # noqa: F401  (ilk sirada kalmali)
from paths import ICON_FILE
from common import STYLE
from window import Window


def main():
    if sys.platform == "win32":
        # yoksa gorev cubugunda Python'un ikonu gorunur
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("videoplayer.app")
    app = QApplication(sys.argv)
    # Linux (Wayland) pencere ikonunu petplayer.desktop dosyasindan alir
    app.setDesktopFileName("petplayer")
    app.setWindowIcon(QIcon(ICON_FILE))
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    # Qt yerel ayari degistiriyor, libmpv "C" bekliyor
    locale.setlocale(locale.LC_NUMERIC, "C")
    window = Window()
    window.show()
    if len(sys.argv) > 1:
        window.open_file(sys.argv[1])
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
