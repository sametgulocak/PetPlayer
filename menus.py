"""Sag tik menusu, altyazi menusu ve kisayol penceresi."""
from PySide6.QtWidgets import QDialog, QLabel, QMenu, QVBoxLayout
from PySide6.QtCore import QPoint

from common import shortcuts_html


class MenuMixin:
    """Window sinifina eklenen menuler."""

    def add_item(self, menu, text, action, checked=None, enabled=True):
        item = menu.addAction(text)
        item.setEnabled(enabled)
        if checked is not None:
            item.setCheckable(True)
            item.setChecked(checked)
        item.triggered.connect(lambda _=False: action())
        return item

    def add_tracks(self, menu, kind, prop):
        for t in self.player.track_list or []:
            if t["type"] != kind:
                continue
            parts = [t.get("lang"), t.get("title")]
            name = " - ".join(p for p in parts if p) or f"Parça {t['id']}"
            self.add_item(menu, name.replace("&", "&&"),
                          lambda i=t["id"]: self.select_track(prop, i),
                          checked=bool(t.get("selected")))

    def build_menu(self):
        loaded = self.player.duration is not None
        stopped = self.player.pause or self.player.eof_reached or not loaded
        menu = QMenu(self)
        add = self.add_item
        add(menu, "Dosya aç...\tO", self.choose_file)
        add(menu, "Oynat\tBoşluk" if stopped else "Duraklat\tBoşluk",
            self.toggle_play, enabled=loaded)
        menu.addSeparator()

        sub = menu.addMenu("Altyazı")
        sub.setEnabled(loaded)
        add(sub, "Dosyadan yükle...\tS", self.choose_subtitle)
        add(sub, "Göster\tV", self.toggle_subtitle,
            checked=bool(self.player.sub_visibility))
        sub.addSeparator()
        add(sub, "Kapalı", lambda: self.select_track("sid", "no"),
            checked=not self.player.sid)
        self.add_tracks(sub, "sub", "sid")
        sub.addSeparator()
        add(sub, "Büyüt\tH", lambda: self.resize_subtitle(0.1))
        add(sub, "Küçült\tG", lambda: self.resize_subtitle(-0.1))
        add(sub, "Erkene al (0,1 sn)\tZ", lambda: self.shift_subtitle(-0.1))
        add(sub, "Geciktir (0,1 sn)\tX", lambda: self.shift_subtitle(0.1))

        audio = menu.addMenu("Ses")
        audio.setEnabled(loaded)
        add(audio, "Sessiz\tM", self.toggle_mute, checked=bool(self.player.mute))
        audio.addSeparator()
        self.add_tracks(audio, "audio", "aid")

        speed = menu.addMenu("Hız")
        for value in (0.5, 0.75, 1.0, 1.25, 1.5, 2.0):
            add(speed, f"{value}x", lambda v=value: setattr(self.player, "speed", v),
                checked=abs(self.player.speed - value) < 0.01)

        menu.addSeparator()
        add(menu, "Tam ekrandan çık\tF" if self.isFullScreen() else "Tam ekran\tF",
            self.toggle_fullscreen)
        add(menu, "Kısayollar\tF1", self.show_shortcuts)
        add(menu, "Çıkış", self.close)
        return menu

    def show_shortcuts(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Kısayollar")
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(20, 12, 20, 16)
        layout.addWidget(QLabel(shortcuts_html()))
        dialog.exec()

    def contextMenuEvent(self, event):
        self.build_menu().exec(event.globalPos())

    def build_subtitle_menu(self):
        loaded = self.player.duration is not None
        menu = QMenu(self)
        tracks = [t for t in self.player.track_list or [] if t["type"] == "sub"]
        if loaded and tracks:
            self.add_item(menu, "Kapalı", lambda: self.select_track("sid", "no"),
                          checked=not self.player.sid)
            self.add_tracks(menu, "sub", "sid")
        else:
            self.add_item(menu, "Altyazı yok", lambda: None, enabled=False)
        menu.addSeparator()
        self.add_item(menu, "Altyazı dosyası ekle...\tS", self.choose_subtitle,
                      enabled=loaded)
        return menu

    def show_subtitle_menu(self):
        # menu butonun ustunde, sag kenarlari hizali acilir
        menu = self.build_subtitle_menu()
        corner = self.subtitle_button.mapToGlobal(
            self.subtitle_button.rect().topRight())
        size = menu.sizeHint()
        menu.exec(corner - QPoint(size.width(), size.height()))
