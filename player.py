import sys
from pathlib import Path
from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtMultimedia import QMediaPlayer, QAudioOutput
from PyQt6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout,
                             QPushButton, QSlider, QLabel, QFileDialog, QListWidget)
from PyQt6.QtCore import QObject, QEvent

def fmt(ms: int) -> str:
    s = ms // 1000
    return f"{s // 60:02d}:{s % 60:02d}"


class KetBoardBlocker(QObject):
    def eventFilter(self, obj, event):
        if event.type() in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease):
            return True
        return super().eventFilter(obj, event)

class PlaylistDemo(QWidget):         
    def __init__(self, player: QMediaPlayer, audio: QAudioOutput, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Плейлист")
        self.resize(460, 380)
        
        self.player = player
        self.audio = audio

        self.tracks: list[QUrl] = []
        self.index = -1

        root = QVBoxLayout(self)
        self.info = QLabel("Добавьте файлы")
        root.addWidget(self.info)

        self.list = QListWidget()
        root.addWidget(self.list, 1)

        row = QHBoxLayout()
        add_btn = QPushButton("Добавить…")
        prev_btn = QPushButton("⏮")
        self.play_btn = QPushButton("▶")
        next_btn = QPushButton("⏭")
        for b in (add_btn, prev_btn, self.play_btn, next_btn):
            row.addWidget(b)
        root.addLayout(row)

        add_btn.clicked.connect(self.add_files)
        prev_btn.clicked.connect(self.prev)
        next_btn.clicked.connect(self.next)
        self.play_btn.clicked.connect(self.toggle)
        self.list.itemDoubleClicked.connect(
            lambda item: self.play_index(self.list.row(item)))

        self.player.mediaStatusChanged.connect(self.on_status)
        self.player.playbackStateChanged.connect(self.on_state)

    def add_files(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self, "Аудио", "", "Аудио (*.mp3 *.wav *.ogg *.flac);;Все файлы (*)")
        for p in paths:
            self.tracks.append(QUrl.fromLocalFile(p))
            self.list.addItem(Path(p).name)
        if self.index < 0 and self.tracks:
            self.play_index(0)

    def play_index(self, i):
        if not self.tracks:
            return
        self.index = i % len(self.tracks)
        self.player.setSource(self.tracks[self.index])
        self.player.play()
        self.list.setCurrentRow(self.index)
        self.info.setText(self.list.item(self.index).text())

    def next(self):
        self.play_index(self.index + 1)

    def prev(self):
        self.play_index(self.index - 1)

    def toggle(self):
        if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.player.pause()
        else:
            self.player.play()

    def on_status(self, status):
        if status == QMediaPlayer.MediaStatus.EndOfMedia:
            self.next()

    def on_state(self, state):
        self.play_btn.setText(
            "⏸" if state == QMediaPlayer.PlaybackState.PlayingState else "▶")


class AudioDemo(QWidget):               
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Минимальный аудиоплеер")
        self.resize(420, 180)

        self.player = QMediaPlayer(self)
        self.audio = QAudioOutput(self)
        self.player.setAudioOutput(self.audio)
        self.audio.setVolume(0.7)

        root = QVBoxLayout(self)
        self.info = QLabel("Откройте аудиофайл")
        root.addWidget(self.info)

        row = QHBoxLayout()
        open_btn = QPushButton("Открыть…")
        self.play_btn = QPushButton("▶")
        stop_btn = QPushButton("⏹")
        new_btn = QPushButton("Плейлист")
        row.addWidget(open_btn)
        row.addWidget(self.play_btn)
        row.addWidget(stop_btn)
        row.addWidget(new_btn)
        root.addLayout(row)

        self.seek = QSlider(Qt.Orientation.Horizontal)
        root.addWidget(self.seek)

        vol_row = QHBoxLayout()
        vol_row.addWidget(QLabel("Громкость"))
        vol = QSlider(Qt.Orientation.Horizontal)
        vol.setRange(0, 100)
        vol.setValue(70)
        vol_row.addWidget(vol)
        root.addLayout(vol_row)

        open_btn.clicked.connect(self.open_file)
        self.play_btn.clicked.connect(self.toggle)
        stop_btn.clicked.connect(self.player.stop)
        vol.valueChanged.connect(lambda v: self.audio.setVolume(v / 100))
        self.player.positionChanged.connect(self.on_position)
        self.player.durationChanged.connect(
            lambda d: self.seek.setRange(0, max(0, d)))
        self.seek.sliderMoved.connect(self.player.setPosition)
        new_btn.clicked.connect(self.open_playlist)

    def open_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Аудио", "", "Аудио (*.mp3 *.wav *.ogg *.flac *.m4a);;Все файлы (*)")
        if path:
            self.player.setSource(QUrl.fromLocalFile(path))
            self.player.play()
            self.info.setText(path.split("/")[-1])

    def toggle(self):
        if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.player.pause()
            self.play_btn.setText("▶")
        else:
            self.player.play()
            self.play_btn.setText("⏸")

    def on_position(self, pos):
        self.seek.blockSignals(True)
        self.seek.setValue(pos)
        self.seek.blockSignals(False)
        self.info.setText(f"{fmt(pos)} / {fmt(self.player.duration())}")

    def open_playlist(self):
        self.playlist_window = PlaylistDemo(self.player, self.audio, self)
        self.playlist_window.show()


if __name__ == "__main__":              
    app = QApplication(sys.argv)
    blocker = KetBoardBlocker()
    app.installEventFilter(blocker)
    w = AudioDemo()
    w.show()
    sys.exit(app.exec())