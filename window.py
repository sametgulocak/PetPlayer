"""Ana pencere: oynatma, ses, altyazi ve klavye."""
import os
import ctypes
import sys

import paths  # noqa: F401  (mpv'den ONCE olmali)

import mpv

from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QVBoxLayout,
    QWidget)
from PySide6.QtGui import QImage
from PySide6.QtCore import QPoint, QSize, QTimer, Qt
from PySide6.QtDBus import QDBusConnection, QDBusInterface

from frame import EDGE, FrameMixin
from menus import MenuMixin
from storage import (
    RECENT_LIMIT,
    THUMB_DIR,
    load_positions,
    load_recent,
    remove_thumb,
    save_positions,
    save_recent,
    thumb_path)
from common import SUB_EXTENSIONS, file_info, fmt
from preview import SeekPreview, Thumbnailer
from widgets import SeekSlider, TimeLabel, TitleBar, VolumeSlider
from video import VideoWidget
from icons import icon, speaker_icon


class Window(FrameMixin, MenuMixin, QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowFlag(Qt.FramelessWindowHint)
        self.setMouseTracking(True)
        self.was_maximized = False
        self.setWindowTitle("PetPlayer")
        self.resize(1000, 620)
        self.setAcceptDrops(True)
        self.setFocusPolicy(Qt.StrongFocus)

        self.player = mpv.MPV(
            vo="libmpv", hwdec="auto-safe", keep_open=True,
            sub_auto="fuzzy",          # ayni isimli altyaziyi kendisi bulsun
            slang="tur,tr,eng,en",     # once Turkce altyazi
            sub_codepage="cp1254")     # UTF-8 degilse Turkce Windows kodlamasi

        self.video = VideoWidget(self.player)
        self.video.clicked.connect(self.click_video)
        self.video.double_clicked.connect(self.toggle_fullscreen)
        self.video.mouse_moved.connect(self.show_controls)
        self.video.hold_started.connect(self.start_boost)
        self.video.hold_ended.connect(self.stop_boost)
        self.speed_before_boost = None      # None: basili tutma yok

        self.back_button = self.button("back", "5 sn geri (←)", lambda: self.skip(-5))
        self.forward_button = self.button("forward", "5 sn ileri (→)", lambda: self.skip(5))
        self.play_button = self.button("play", "Oynat / Duraklat (Boşluk)", self.toggle_play)
        self.subtitle_button = self.button("subtitle", "Altyazılar", self.show_subtitle_menu)
        self.subtitle_button.setIconSize(QSize(24, 24))
        self.time_label = TimeLabel("00:00 / 00:00")
        self.time_label.setToolTip("Çift tıkla: toplam süre / kalan süre")
        self.time_label.double_clicked.connect(self.toggle_remaining)
        self.show_remaining = False
        self.file_label = QLabel()      # videonun bicimi ve boyutu
        self.file_label.setStyleSheet("color: #9a9da8; font-size: 8pt;")
        self.file_text = ""
        self.wheel_rest = 0.0           # tekerlekten artan kesirli adim
        self.back_button.setIconSize(QSize(26, 26))
        self.play_button.setIconSize(QSize(30, 30))
        self.forward_button.setIconSize(QSize(26, 26))
        self.skip_total = 0      # art arda atlamalarin toplami
        self.skip_timer = QTimer(self)
        self.skip_timer.setSingleShot(True)

        self.play_icon = "play"

        self.seek = SeekSlider(Qt.Horizontal)
        self.seek.setRange(0, 1000)
        self.seek.setFocusPolicy(Qt.NoFocus)
        self.seek.jumped.connect(self.seek_to)
        self.seek.setMouseTracking(True)    # tus basili degilken de izle
        self.seek.hovered.connect(self.show_preview)

        self.volume = VolumeSlider()
        self.volume.setFixedWidth(90)
        self.volume.setFocusPolicy(Qt.NoFocus)
        self.volume.valueChanged.connect(self.set_volume)

        self.mute_button = QPushButton()
        self.mute_button.setIconSize(QSize(24, 24))
        self.mute_button.setFocusPolicy(Qt.NoFocus)
        self.mute_button.clicked.connect(self.toggle_mute)
        self.volume_label = QLabel()    # cubugun sagindaki seviye
        self.volume_label.setFixedWidth(40)
        self.volume_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.speaker_state = None
        self.update_speaker()

        self.controls = QWidget()
        column = QVBoxLayout(self.controls)
        column.addWidget(self.seek)

        # Sol ve sag kutular ayni genislikte, boylece oynat tusu tam ortada
        left, right = QWidget(), QWidget()
        left.setFixedWidth(220)
        right.setFixedWidth(220)

        left_column = QVBoxLayout(left)
        left_column.setContentsMargins(0, 0, 0, 0)
        left_column.setSpacing(2)
        # video yokken sure yerine bu buton gorunur
        self.open_button = QPushButton("＋  Dosya aç")
        self.open_button.setToolTip("Dosya aç (O)")
        self.open_button.setFocusPolicy(Qt.NoFocus)
        self.open_button.setStyleSheet(
            "QPushButton { background: #ff8a3d; color: #17181c; font-weight: bold;"
            " padding: 8px 14px; }"
            "QPushButton:hover { background: #ffa264; }")
        self.open_button.clicked.connect(self.choose_file)
        self.time_label.hide()
        self.file_label.hide()
        left_column.addStretch()
        left_column.addWidget(self.open_button, 0, Qt.AlignLeft)
        left_column.addWidget(self.time_label)
        left_column.addWidget(self.file_label)
        left_column.addStretch()

        right_row = QHBoxLayout(right)
        right_row.setContentsMargins(0, 0, 0, 0)
        right_row.setSpacing(4)
        right_row.addStretch()
        right_row.addWidget(self.subtitle_button)
        right_row.addWidget(self.mute_button)
        right_row.addWidget(self.volume)
        right_row.addWidget(self.volume_label)

        row = QHBoxLayout()
        row.addWidget(left)
        row.addStretch()
        row.addWidget(self.back_button)
        row.addWidget(self.play_button)
        row.addWidget(self.forward_button)
        row.addStretch()
        row.addWidget(right)
        column.addLayout(row)

        root = QWidget()
        layout = QGridLayout(root)
        self.root_layout = layout
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.title_bar = TitleBar(self)
        layout.addWidget(self.title_bar, 0, 0)
        layout.addWidget(self.video, 1, 0)
        layout.setRowStretch(1, 1)
        layout.addWidget(self.controls, 2, 0)
        root.setCursor(Qt.ArrowCursor)  # kenar imleci icerige tasinmasin
        self.setCentralWidget(root)
        self.setContentsMargins(EDGE, EDGE, EDGE, EDGE)

        self.positions = load_positions()
        self.current_path = None
        self.resume_at = None       # secim beklenirken kayitli saniye
        prompt = self.video.resume_prompt
        prompt.resume_button.clicked.connect(self.resume_video)
        prompt.restart_button.clicked.connect(self.restart_video)
        self.recent_items = load_recent()
        recent = self.video.recent
        recent.chosen.connect(self.open_file)
        recent.removed.connect(self.remove_recent)
        recent.fill(self.recent_items)
        self.save_timer = QTimer(self)      # program cokerse de kaybolmasin
        self.save_timer.timeout.connect(self.save_position)
        self.save_timer.start(5000)

        self.thumbnailer = Thumbnailer()
        self.thumbnailer.ready.connect(self.set_preview)
        self.preview = SeekPreview(self)
        self.preview_path = None
        self.seek.left.connect(self.preview.hide)

        # Arayuzu saniyede 5 kez guncelle
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(200)

        # Tam ekranda cubugu bir sure sonra gizle
        self.hide_timer = QTimer(self)
        self.hide_timer.setSingleShot(True)
        self.hide_timer.timeout.connect(self.hide_controls)

    def button(self, icon_name, tip, action):
        b = QPushButton()
        b.setIcon(icon(icon_name))
        b.setToolTip(tip)
        b.setFocusPolicy(Qt.NoFocus)
        b.clicked.connect(action)
        return b

    def remember_recent(self, position, duration, take_picture):
        path = self.current_path
        items = [i for i in self.recent_items if i["path"] != path]
        items.insert(0, {"path": path, "position": round(position, 1),
                         "duration": round(duration, 1)})
        for old in items[RECENT_LIMIT:]:
            remove_thumb(old["path"])
        self.recent_items = items[:RECENT_LIMIT]
        save_recent(self.recent_items)
        if take_picture or not os.path.exists(thumb_path(path)):
            self.save_thumb(path)

    def save_thumb(self, path):
        try:
            shot = self.player.command("screenshot-raw", "video")
            image = QImage(shot["data"], shot["w"], shot["h"], shot["stride"],
                           QImage.Format_RGB32).convertToFormat(QImage.Format_RGB888)
            os.makedirs(THUMB_DIR, exist_ok=True)
            image.scaled(384, 216, Qt.KeepAspectRatio,
                         Qt.SmoothTransformation).save(thumb_path(path), "JPG", 85)
        except Exception as error:  # ses dosyasi vb. karesi olmayanlar
            print("Kare kaydedilemedi:", error, file=sys.stderr)

    def remove_recent(self, path):
        self.recent_items = [i for i in self.recent_items if i["path"] != path]
        save_recent(self.recent_items)
        remove_thumb(path)
        if self.positions.pop(path, None) is not None:
            save_positions(self.positions)
        self.video.recent.fill(self.recent_items)

    def save_position(self, take_picture=False):
        # secim beklenirken kayitli yerin ustune yazma
        if self.resume_at is not None or not self.current_path:
            return
        if self.player.path != self.current_path:   # henuz yuklenmedi
            return
        position, duration = self.player.time_pos, self.player.duration
        if position is None or not duration:
            return
        self.remember_recent(position, duration, take_picture)
        # en basta ya da sona gelinmisse hatirlamaya gerek yok
        finished = duration - position < min(30, duration * 0.05)
        if position < 10 or finished:
            if self.positions.pop(self.current_path, None) is None:
                return
        else:
            self.positions[self.current_path] = round(position, 1)
        save_positions(self.positions)

    def close_prompt(self):
        self.resume_at = None
        self.video.resume_prompt.hide()

    def resume_video(self):
        if self.player.duration is None:    # daha yukleniyor
            return
        self.player.seek(self.resume_at, "absolute", "exact")
        self.close_prompt()
        self.player.pause = False

    def restart_video(self):
        if self.player.duration is None:
            return
        self.player.seek(0, "absolute", "exact")
        self.close_prompt()
        self.player.pause = False

    def open_file(self, path):
        self.save_position(True)            # onceki videonun yeri
        self.video.recent.hide()
        path = os.path.abspath(path)
        self.current_path = path
        self.close_prompt()
        self.resume_at = self.positions.get(path)
        # kayitli yer varsa secim yapilana kadar bekle
        self.player.pause = self.resume_at is not None
        if self.resume_at is not None:
            self.video.resume_prompt.ask(self.resume_at)
        self.video.open(path)
        self.thumbnailer.request(path, None)    # ilk onizleme beklemesin
        self.file_text = file_info(path)
        self.file_label.setText(self.file_text)
        self.setWindowTitle(f"{os.path.basename(path)} - PetPlayer")

    def choose_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Video seç", "",
            "Video (*.mp4 *.mkv *.avi *.mov *.webm *.flv *.wmv *.ts);;Tüm dosyalar (*)")
        if path:
            self.open_file(path)

    def click_video(self):
        if self.player.duration is None:    # video yoksa secme penceresi
            self.choose_file()

    def message(self, text):
        self.video.show_info(text)

    def load_subtitle(self, path):
        if self.player.duration is None:
            return
        self.player.sub_add(path, "select")
        self.player.sub_visibility = True
        self.message("Altyazı yüklendi")

    def choose_subtitle(self):
        if self.player.duration is None:
            self.message("Önce bir video aç")
            return
        folder = os.path.dirname(self.player.path or "")
        path, _ = QFileDialog.getOpenFileName(
            self, "Altyazı seç", folder,
            "Altyazı (*.srt *.ass *.ssa *.vtt *.sub);;Tüm dosyalar (*)")
        if path:
            self.load_subtitle(path)

    def toggle_mute(self):
        self.player.mute = not self.player.mute
        self.video.volume_bar.show_level(self.volume.value(), self.player.mute)
        self.update_speaker()
        self.message("Sessiz" if self.player.mute else "Ses açık")

    def update_speaker(self):
        state = (self.volume.value(), bool(self.player.mute))
        if state == self.speaker_state:
            return
        self.speaker_state = state
        level, muted = state
        self.mute_button.setIcon(speaker_icon(level, muted))
        self.mute_button.setToolTip("Sesi aç (M)" if muted else "Sessize al (M)")
        self.volume_label.setText(f"%{level}")
        self.volume_label.setStyleSheet("color: #777a85;" if muted else "")
        self.volume.muted = muted
        self.volume.update()

    def select_track(self, prop, value):
        setattr(self.player, prop, value)
        if prop == "sid":
            self.player.sub_visibility = True

    def toggle_subtitle(self):
        self.player.sub_visibility = not self.player.sub_visibility
        self.message("Altyazı açık" if self.player.sub_visibility else "Altyazı gizli")

    def shift_subtitle(self, seconds):
        self.player.sub_delay = round((self.player.sub_delay or 0) + seconds, 1)
        self.message(f"Altyazı gecikmesi: {self.player.sub_delay:+.1f} sn")

    def resize_subtitle(self, step):
        scale = min(3.0, max(0.3, round(self.player.sub_scale + step, 1)))
        self.player.sub_scale = scale
        self.message(f"Altyazı boyutu: %{round(scale * 100)}")

    def change_speed(self, step):
        speed = min(4.0, max(0.25, self.player.speed + step))
        self.player.speed = speed
        self.message(f"Hız: {speed:g}x")

    def start_boost(self):
        stopped = self.player.pause or self.player.eof_reached
        if self.player.duration is None or stopped:
            return
        self.speed_before_boost = self.player.speed
        self.player.speed = 2.0
        self.message("2x ▶▶")
        self.video.info_timer.stop()    # basili oldugu surece ekranda kalsin

    def stop_boost(self):
        if self.speed_before_boost is None:
            return
        self.player.speed = self.speed_before_boost
        self.speed_before_boost = None
        self.video.info.hide()

    def toggle_play(self):
        if self.player.duration is None:
            self.choose_file()
        elif self.player.eof_reached:
            self.player.seek(0, "absolute", "exact")
            self.player.pause = False
        else:
            self.player.pause = not self.player.pause

    def show_preview(self, x):
        duration, path = self.player.duration, self.player.path
        if not duration or not path:
            return
        x = min(self.seek.width(), max(0, x))
        seconds = duration * self.seek.value_at(x) / 1000
        if path != self.preview_path:       # yeni video: eski kareyi at
            self.preview_path = path
            self.preview.image = None
        preview = self.preview
        preview.text = fmt(seconds)
        preview.fit()
        corner = self.seek.mapTo(self, QPoint(x, 0))
        left = min(self.width() - preview.width() - 6,
                   max(6, corner.x() - preview.width() // 2))
        preview.center = corner.x()
        preview.move(left, corner.y() - preview.height() - 6)
        preview.show()
        preview.raise_()
        self.thumbnailer.request(path, seconds)

    def set_preview(self, path, image):
        if path != self.preview_path:
            return
        preview = self.preview
        preview.set_image(image)
        left = min(self.width() - preview.width() - 6,
                   max(6, preview.center - preview.width() // 2))
        preview.move(left, preview.y())

    def frame_step(self):
        if self.player.duration is None or self.player.eof_reached:
            return
        self.player.command("frame-step")   # bir kare ilerler ve durur
        self.message("1 kare ileri")

    def frame_back(self):
        if self.player.duration is None:
            return
        self.player.command("frame-back-step")  # bir kare geriler ve durur
        self.message("1 kare geri")

    def seek_to(self, value):
        duration = self.player.duration
        if duration:
            self.player.seek(duration * value / 1000, "absolute", "exact")

    def skip(self, seconds):
        duration = self.player.duration
        if not duration:
            return
        position = self.player.time_pos or 0
        target = min(duration, max(0, position + seconds))
        self.player.seek(target, "absolute", "exact")

        # Yazi ekrandayken net toplami tut (60 ileri + 5 geri = 55 ileri)
        if not self.skip_timer.isActive():
            self.skip_total = 0
        self.skip_total += target - position
        self.skip_timer.start(1500)

        total = round(self.skip_total)
        arrow = " ileri" if total > 0 else " geri" if total < 0 else ""
        # toplamin sagina kucuk fontla son atlama: +5, -10, +20...
        last = f"{round(target - position):+d}"
        self.message(f"{abs(total)} sn{arrow}&nbsp;&nbsp;"
                     f"<span style='font-size:10pt; color:#ff8a3d'>{last}</span><br>"
                     f"{fmt(target)} / {fmt(duration)}")

    def set_volume(self, value):
        self.player.volume = 100 * (value / 100) ** 0.5
        self.video.volume_bar.show_level(value, self.player.mute)
        self.update_speaker()
        
    def keep_screen_on(self, playing):
        """Video oynarken ekran kapanmasin."""
        if playing == getattr(self, "screen_locked", False):
            return
        self.screen_locked = playing
        if sys.platform != "win32":
            self.inhibit_screensaver(playing)
            return
        flags = 0x80000000                  # ES_CONTINUOUS
        if playing:
            flags |= 0x00000002 | 0x00000001    # ekran ve sistem acik kalsin
        ctypes.windll.kernel32.SetThreadExecutionState(flags)
        
    def inhibit_screensaver(self, playing):
        """Linux: masaustune D-Bus ile "ekrani kapatma" de."""
        name = "petplayer-inhibit"
        if not playing:
            # baglanti kapaninca masaustu engeli kendiliginden kaldirir
            QDBusConnection.disconnectFromBus(name)
            return
        bus = QDBusConnection.connectToBus(QDBusConnection.SessionBus, name)
        saver = QDBusInterface("org.freedesktop.ScreenSaver",
                               "/org/freedesktop/ScreenSaver",
                               "org.freedesktop.ScreenSaver", bus)
        saver.call("Inhibit", "PetPlayer", "Video oynatiliyor")

    def refresh(self):
        # birakma olayi kacarsa (Alt+Tab, menu vb.) hiz 2x'te takili kalmasin
        if not QApplication.mouseButtons() & Qt.LeftButton:
            self.stop_boost()
        position = self.player.time_pos or 0
        duration = self.player.duration or 0
        loaded = self.player.duration is not None
        # bosluk tusu vb. ile oynatildiysa secim kutusu kapansin
        if self.resume_at is not None and loaded and not self.player.pause:
            self.close_prompt()
        self.open_button.setVisible(not loaded)
        self.time_label.setVisible(loaded)
        self.file_label.setVisible(loaded)
        if self.show_remaining and duration:
            end = "-" + fmt(max(0, int(duration) - int(position)))
        else:
            end = fmt(duration)
        speed = self.player.speed or 1.0
        self.time_label.setText(f"{fmt(position)} / {end}   {speed:g}x")
        # cozunurluk video yuklendikten sonra belli olur
        width, height = self.player.width, self.player.height
        if width and height:
            self.file_label.setText(f"{self.file_text} · {width}×{height}")
        else:
            self.file_label.setText(self.file_text)
        if duration and not self.seek.isSliderDown():
            self.seek.setValue(int(position / duration * 1000))
        stopped = self.player.pause or self.player.eof_reached or not duration
        self.keep_screen_on(not stopped)
        name = "play" if stopped else "pause"
        if name != self.play_icon:
            self.play_icon = name
            self.play_button.setIcon(icon(name))

    def toggle_remaining(self):
        self.show_remaining = not self.show_remaining
        self.refresh()

    def toggle_fullscreen(self):
        self.set_window_animation(False)
        self.switch_fullscreen()
        QTimer.singleShot(50, self.video.update)
        QTimer.singleShot(300, self.finish_fullscreen)

    def finish_fullscreen(self):
        self.set_window_animation(True)
        self.video.update()

    def set_window_animation(self, enabled):
        if sys.platform != "win32":
            return
        disabled = ctypes.c_int(0 if enabled else 1)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            ctypes.c_void_p(int(self.winId())),
            3,      # DWMWA_TRANSITIONS_FORCEDISABLED
            ctypes.byref(disabled), ctypes.sizeof(disabled))

    def switch_fullscreen(self):
        if self.isFullScreen():
            if self.was_maximized:
                self.showMaximized()
            else:
                self.showNormal()
            self.hide_timer.stop()
            self.dock_controls(overlay=False)
            self.controls.show()
            self.video.unsetCursor()
        else:
            self.was_maximized = self.isMaximized()
            # yerlesim buyumeden ONCE hazir olsun
            self.title_bar.hide()
            self.setContentsMargins(0, 0, 0, 0)
            self.dock_controls(overlay=True)
            self.controls.hide()
            self.preview.hide()
            self.video.setCursor(Qt.BlankCursor)
            self.showFullScreen()

    def dock_controls(self, overlay):
        """Tam ekranda cubuk videonun ustune biner, video yerinden oynamaz."""
        self.root_layout.removeWidget(self.controls)
        if overlay:
            self.root_layout.addWidget(self.controls, 1, 0, Qt.AlignBottom)
            self.controls.raise_()
        else:
            self.root_layout.addWidget(self.controls, 2, 0)

    def show_controls(self):
        if self.isFullScreen():
            self.controls.show()
            self.video.unsetCursor()
            self.hide_timer.start(2500)

    def hide_controls(self):
        if not self.isFullScreen():
            return
        if self.controls.underMouse() or QApplication.activePopupWidget():
            self.hide_timer.start(2500)
            return
        self.controls.hide()
        self.preview.hide()
        self.video.setCursor(Qt.BlankCursor)

    def wheelEvent(self, event):
        delta = event.angleDelta().y()
        if delta == 0:
            return
        # bir tekerlek tiki (120) = %5; hassas fare ve dokunmatik yuzeyde
        # kucuk hareketler biriktirilir, boylece ses sicramaz
        self.wheel_rest += delta / 24
        step = int(self.wheel_rest)
        self.wheel_rest -= step
        self.volume.setValue(self.volume.value() + step)
        # ses zaten sinirdayken de cubuk gorunsun
        self.video.volume_bar.show_level(self.volume.value(), self.player.mute)
        event.accept()

    def keyPressEvent(self, event):
        key = event.key()
        if key == Qt.Key_Space:
            self.toggle_play()
        elif key in (Qt.Key_Right, Qt.Key_Left):
            modifiers = event.modifiers()
            if modifiers & Qt.ShiftModifier:
                step = 20
            elif modifiers & Qt.ControlModifier:
                step = 10
            else:
                step = 5
            self.skip(step if key == Qt.Key_Right else -step)
        elif key == Qt.Key_Up:
            self.volume.setValue(self.volume.value() + 5)
        elif key == Qt.Key_Down:
            self.volume.setValue(self.volume.value() - 5)
        elif key == Qt.Key_E:
            self.frame_step()
        elif key == Qt.Key_W:
            self.frame_back()
        elif key == Qt.Key_M:
            self.toggle_mute()
        elif key == Qt.Key_F:
            self.toggle_fullscreen()
        elif key == Qt.Key_Escape and self.isFullScreen():
            self.toggle_fullscreen()
        elif key == Qt.Key_F1:
            self.show_shortcuts()
        elif key == Qt.Key_O:
            self.choose_file()
        elif key == Qt.Key_S:
            self.choose_subtitle()
        elif key == Qt.Key_V:
            self.toggle_subtitle()
        elif key == Qt.Key_Z:
            self.shift_subtitle(-0.1)
        elif key == Qt.Key_X:
            self.shift_subtitle(0.1)
        elif key in (Qt.Key_Plus, Qt.Key_Equal):
            self.change_speed(0.25)
        elif key == Qt.Key_Minus:
            self.change_speed(-0.25)
        elif key == Qt.Key_H:
            self.resize_subtitle(0.1)
        elif key == Qt.Key_G:
            self.resize_subtitle(-0.1)
        else:
            super().keyPressEvent(event)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        for url in event.mimeData().urls():
            if url.isLocalFile():
                path = url.toLocalFile()
                if path.lower().endswith(SUB_EXTENSIONS):
                    self.load_subtitle(path)
                else:
                    self.open_file(path)
                break

    def closeEvent(self, event):
        self.save_position(True)
        self.save_timer.stop()
        self.timer.stop()
        self.thumbnailer.stop()
        self.video.shutdown()
        self.player.terminate()
        event.accept()
