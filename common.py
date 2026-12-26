"""Tema, kisayol listesi ve yazi bicimleme."""
import os


STYLE = """
QWidget { background: #17181c; color: #e6e6e6; font-size: 10pt; }
QPushButton { background: transparent; border: none; border-radius: 6px; padding: 6px; }
QPushButton:hover { background: #2c2e36; }
QSlider { background: transparent; min-height: 18px; }
QSlider::groove:horizontal { height: 4px; border-radius: 2px; background: #3a3c45; }
QSlider::sub-page:horizontal { background: #ff8a3d; border-radius: 2px; }
QSlider::handle:horizontal { width: 12px; margin: -4px 0; border-radius: 6px; background: #ffffff; }
QMenu { background: #212228; border: 1px solid #3a3c45; padding: 4px; }
QMenu::item { padding: 6px 28px; border-radius: 4px; }
QMenu::item:selected { background: #ff8a3d; color: #17181c; }
QMenu::item:disabled { color: #777a85; }
QMenu::separator { height: 1px; background: #3a3c45; margin: 4px 8px; }
"""


# Yeni bir kisayol eklersen buraya da yaz
SHORTCUTS = (
    ("Oynatma", (
        ("Boşluk", "Oynat / duraklat"),
        ("← →", "5 sn geri / ileri"),
        ("Ctrl + ← →", "10 sn geri / ileri"),
        ("Shift + ← →", "20 sn geri / ileri"),
        ("+ / -", "0.25x hızlandır / yavaşlat"),
        ("E / W", "Durdur, 1 kare ileri / geri"))),
    ("Ses", (
        ("↑ ↓ / tekerlek", "Sesi aç / kıs"),
        ("M", "Sessiz"))),
    ("Altyazı", (
        ("S", "Altyazı dosyası yükle"),
        ("V", "Göster / gizle"),
        ("H / G", "Büyüt / küçült"),
        ("Z / X", "0,1 sn erkene al / geciktir"))),
    ("Pencere", (
        ("O", "Dosya aç"),
        ("F / çift tık", "Tam ekran"),
        ("Sağ yarıda basılı tut", "Bırakana kadar 2x hız"),
        ("Esc", "Tam ekrandan çık"),
        ("Süreye çift tık", "Toplam / kalan süre"),
        ("Çubuğun üstüne gel", "Kare önizlemesi"),
        ("Sağ tık", "Menü"),
        ("F1", "Bu pencere"))),
)


def shortcuts_html():
    rows = []
    for title, items in SHORTCUTS:
        rows.append(f"<tr><td colspan='2' style='color:#ff8a3d; "
                    f"padding-top:8px'><b>{title}</b></td></tr>")
        for key, text in items:
            rows.append(f"<tr><td style='padding-right:24px'><b>{key}</b></td>"
                        f"<td>{text}</td></tr>")
    return "<table cellspacing='3'>" + "".join(rows) + "</table>"


def fmt(seconds):
    seconds = int(seconds or 0)
    h, rest = divmod(seconds, 3600)
    m, s = divmod(rest, 60)
    return f"{h}:{m:02}:{s:02}" if h else f"{m:02}:{s:02}"


def fmt_size(size):
    for unit in ("B", "KB", "MB"):
        if size < 1024:
            return f"{size:.0f} {unit}"
        size /= 1024
    return f"{size:.2f} GB".replace(".", ",")


def file_info(path):
    """Alt cubukta gorunen bicim ve dosya boyutu: MP4 · 700 MB"""
    parts = [os.path.splitext(path)[1].lstrip(".").upper()]
    try:
        parts.append(fmt_size(os.path.getsize(path)))
    except OSError:
        pass
    return " · ".join(p for p in parts if p)


SUB_EXTENSIONS = (".srt", ".ass", ".ssa", ".vtt", ".sub")
