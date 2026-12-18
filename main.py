# ViraMusic - Android local music player
# Python 3 + Kivy + PyJNIus
import os
from kivy.app import App
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.core.window import Window
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.uix.slider import Slider
from kivy.uix.widget import Widget
from kivy.graphics import Color, RoundedRectangle

IS_ANDROID = False
try:
    from jnius import autoclass
    from android.permissions import request_permissions, check_permission, Permission
    from android import activity
    IS_ANDROID = True
except Exception:
    IS_ANDROID = False

BG = (0.035, 0.035, 0.045, 1)
PANEL = (0.085, 0.085, 0.10, 1)
RED = (1.0, 0.08, 0.16, 1)
WHITE = (0.96, 0.96, 0.98, 1)
MUTED = (0.58, 0.58, 0.63, 1)

class ViraMusic(App):
    def build(self):
        self.title = "ViraMusic"
        Window.clearcolor = BG
        self.songs = []
        self.filtered = []
        self.current_index = -1
        self.player = None
        self.is_preparing = False
        self.duration_ms = 0
        self.user_seeking = False

        base = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(10))
        with base.canvas.before:
            Color(*BG)
            self.bg_rect = RoundedRectangle(pos=base.pos, size=base.size, radius=[0])
        base.bind(pos=self._update_bg, size=self._update_bg)

        header = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(8))
        title_box = BoxLayout(orientation="vertical", spacing=0)
        title_box.add_widget(Label(text="[b]VIRA[/b][color=ff1735]MUSIC[/color]", markup=True,
                                   color=WHITE, font_size="25sp", halign="left",
                                   valign="middle", text_size=(None, None)))
        title_box.add_widget(Label(text="YOUR MUSIC. YOUR WORLD.", color=MUTED,
                                   font_size="9sp", halign="left"))
        header.add_widget(title_box)
        self.scan_btn = self.make_button("SCAN", width=dp(78), height=dp(42), font_size="12sp")
        self.scan_btn.bind(on_release=lambda *_: self.scan_music())
        header.add_widget(self.scan_btn)
        base.add_widget(header)

        self.search = TextInput(hint_text="Search songs or artists...", multiline=False,
                                size_hint_y=None, height=dp(46), padding=[dp(13), dp(12)],
                                background_normal="", background_active="",
                                background_color=PANEL, foreground_color=WHITE,
                                hint_text_color=MUTED, cursor_color=RED)
        self.search.bind(text=self.filter_songs)
        base.add_widget(self.search)

        section = BoxLayout(size_hint_y=None, height=dp(28))
        section.add_widget(Label(text="YOUR LIBRARY", color=WHITE, bold=True,
                                 halign="left", font_size="13sp"))
        self.count_label = Label(text="0 TRACKS", color=RED, halign="right", font_size="11sp")
        section.add_widget(self.count_label)
        base.add_widget(section)

        self.scroll = ScrollView()
        self.song_list = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(6))
        self.song_list.bind(minimum_height=self.song_list.setter("height"))
        self.scroll.add_widget(self.song_list)
        base.add_widget(self.scroll)

        # Now playing panel
        panel = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(184),
                          padding=[dp(12), dp(10)], spacing=dp(7))
        with panel.canvas.before:
            Color(*PANEL)
            panel.bg = RoundedRectangle(pos=panel.pos, size=panel.size, radius=[dp(16)])
        panel.bind(pos=lambda w, p: setattr(w.bg, "pos", p),
                   size=lambda w, s: setattr(w.bg, "size", s))

        self.now_title = Label(text="Nothing playing", color=WHITE, bold=True,
                               font_size="15sp", halign="center", shorten=True,
                               shorten_from="right")
        self.now_artist = Label(text="Choose a song from your library", color=MUTED,
                                font_size="11sp", halign="center", shorten=True)
        panel.add_widget(self.now_title)
        panel.add_widget(self.now_artist)

        self.progress = Slider(min=0, max=100, value=0, size_hint_y=None, height=dp(24))
        self.progress.cursor_size = (dp(15), dp(15))
        self.progress.bind(on_touch_down=self.seek_touch_down,
                           on_touch_up=self.seek_touch_up)
        panel.add_widget(self.progress)

        times = BoxLayout(size_hint_y=None, height=dp(16))
        self.elapsed = Label(text="00:00", color=MUTED, font_size="10sp", halign="left")
        self.remaining = Label(text="00:00", color=MUTED, font_size="10sp", halign="right")
        times.add_widget(self.elapsed)
        times.add_widget(self.remaining)
        panel.add_widget(times)

        controls = BoxLayout(size_hint_y=None, height=dp(43), spacing=dp(12))
        self.shuffle_btn = self.make_button("SHUFFLE", width=dp(82), height=dp(38), font_size="10sp", filled=False)
        self.shuffle = False
        self.shuffle_btn.bind(on_release=self.toggle_shuffle)
        prev_btn = self.make_button("PREV", width=dp(62), height=dp(38), font_size="11sp", filled=False)
        prev_btn.bind(on_release=lambda *_: self.previous_song())
        self.play_btn = self.make_button("PLAY", width=dp(82), height=dp(42), font_size="13sp")
        self.play_btn.bind(on_release=lambda *_: self.toggle_play())
        next_btn = self.make_button("NEXT", width=dp(62), height=dp(38), font_size="11sp", filled=False)
        next_btn.bind(on_release=lambda *_: self.next_song())
        self.repeat_btn = self.make_button("REPEAT", width=dp(72), height=dp(38), font_size="10sp", filled=False)
        self.repeat = False
        self.repeat_btn.bind(on_release=self.toggle_repeat)
        for w in (self.shuffle_btn, prev_btn, self.play_btn, next_btn, self.repeat_btn):
            controls.add_widget(w)
        panel.add_widget(controls)
        base.add_widget(panel)

        self.status = Label(text="Ready • Press SCAN to find music", color=MUTED,
                            size_hint_y=None, height=dp(20), font_size="10sp")
        base.add_widget(self.status)

        Clock.schedule_interval(self.update_progress, 0.5)
        Clock.schedule_once(lambda *_: self.request_audio_access(), 0.5)
        return base

    def _update_bg(self, widget, *_):
        self.bg_rect.pos = widget.pos
        self.bg_rect.size = widget.size

    def make_button(self, text, width=None, height=dp(40), font_size="12sp", filled=True):
        b = Button(text=text, size_hint=(None, None), width=width or dp(80), height=height,
                   font_size=font_size, bold=True, color=WHITE,
                   background_normal="", background_down="",
                   background_color=RED if filled else PANEL)
        return b

    def request_audio_access(self):
        if not IS_ANDROID:
            self.status.text = "Android build required to scan device music"
            return
        try:
            # Android 13+ uses READ_MEDIA_AUDIO; older Android uses READ_EXTERNAL_STORAGE.
            request_permissions([Permission.READ_MEDIA_AUDIO, Permission.READ_EXTERNAL_STORAGE],
                                self.permission_result)
        except Exception as e:
            self.status.text = "Permission request failed: " + str(e)

    def permission_result(self, permissions, grants):
        Clock.schedule_once(lambda *_: self.scan_music(), 0.3)

    def scan_music(self):
        if not IS_ANDROID:
            self.status.text = "Run this app as an Android APK to scan music"
            return
        try:
            PythonActivity = autoclass('org.kivy.android.PythonActivity')
            MediaStore = autoclass('android.provider.MediaStore')
            Context = autoclass('android.content.Context')
            activity_obj = PythonActivity.mActivity
            resolver = activity_obj.getContentResolver()
            uri = MediaStore.Audio.Media.EXTERNAL_CONTENT_URI
            projection = [MediaStore.Audio.Media._ID,
                          MediaStore.Audio.Media.TITLE,
                          MediaStore.Audio.Media.ARTIST,
                          MediaStore.Audio.Media.DURATION,
                          MediaStore.Audio.Media.MIME_TYPE]
            selection = MediaStore.Audio.Media.IS_MUSIC + " != 0"
            sort = MediaStore.Audio.Media.TITLE + " COLLATE NOCASE ASC"
            cursor = resolver.query(uri, projection, selection, None, sort)
            found = []
            if cursor is not None:
                while cursor.moveToNext():
                    song_id = cursor.getLong(cursor.getColumnIndexOrThrow(MediaStore.Audio.Media._ID))
                    title = cursor.getString(cursor.getColumnIndexOrThrow(MediaStore.Audio.Media.TITLE)) or "Unknown title"
                    artist = cursor.getString(cursor.getColumnIndexOrThrow(MediaStore.Audio.Media.ARTIST)) or "Unknown artist"
                    duration = cursor.getLong(cursor.getColumnIndexOrThrow(MediaStore.Audio.Media.DURATION))
                    content_uri = MediaStore.Audio.Media.getContentUriForPath("")  # base URI below
                    song_uri = autoclass('android.content.ContentUris').withAppendedId(uri, song_id)
                    found.append({"title": str(title), "artist": str(artist),
                                  "duration": int(duration), "uri": song_uri.toString()})
                cursor.close()
            self.songs = found
            self.filter_songs()
            self.status.text = f"Found {len(found)} tracks"
        except Exception as e:
            self.status.text = "Scan error: " + str(e)

    def filter_songs(self, *_):
        query = self.search.text.strip().lower() if hasattr(self, "search") else ""
        self.filtered = [s for s in self.songs
                         if query in s["title"].lower() or query in s["artist"].lower()]
        self.song_list.clear_widgets()
        for song in self.filtered:
            row = BoxLayout(size_hint_y=None, height=dp(56), spacing=dp(8), padding=[dp(8), 0])
            with row.canvas.before:
                Color(*PANEL)
                row.bg = RoundedRectangle(pos=row.pos, size=row.size, radius=[dp(10)])
            row.bind(pos=lambda w, p: setattr(w.bg, "pos", p),
                     size=lambda w, s: setattr(w.bg, "size", s))
            labels = BoxLayout(orientation="vertical", spacing=dp(1))
            labels.add_widget(Label(text=song["title"], color=WHITE, font_size="13sp",
                                    halign="left", valign="bottom", shorten=True,
                                    text_size=(None, None)))
            labels.add_widget(Label(text=song["artist"], color=MUTED, font_size="10sp",
                                    halign="left", valign="top", shorten=True))
            row.add_widget(labels)
            play = self.make_button("PLAY", width=dp(54), height=dp(34), font_size="10sp")
            play.bind(on_release=lambda _b, item=song: self.play_song(item))
            row.add_widget(play)
            self.song_list.add_widget(row)
        self.count_label.text = f"{len(self.filtered)} TRACKS"

    def play_song(self, song):
        if not IS_ANDROID:
            self.status.text = "Audio playback is available in the Android APK"
            return
        try:
            self.release_player()
            Uri = autoclass('android.net.Uri')
            MediaPlayer = autoclass('android.media.MediaPlayer')
            PythonActivity = autoclass('org.kivy.android.PythonActivity')
            ctx = PythonActivity.mActivity
            self.player = MediaPlayer()
            self.player.setDataSource(ctx, Uri.parse(song["uri"]))
            self.is_preparing = True
            self.now_title.text = song["title"]
            self.now_artist.text = song["artist"]
            self.status.text = "Loading audio..."
            self.player.prepare()
            self.player.start()
            self.is_preparing = False
            self.duration_ms = int(self.player.getDuration())
            self.play_btn.text = "PAUSE"
            self.status.text = "Now playing"
            self.current_index = self.songs.index(song)
        except Exception as e:
            self.is_preparing = False
            self.status.text = "Playback error: " + str(e)
            self.release_player()

    def release_player(self):
        if self.player is not None:
            try:
                self.player.stop()
            except Exception:
                pass
            try:
                self.player.release()
            except Exception:
                pass
            self.player = None

    def toggle_play(self):
        if self.player is None:
            if self.current_index >= 0 and self.current_index < len(self.songs):
                self.play_song(self.songs[self.current_index])
            elif self.songs:
                self.play_song(self.songs[0])
            else:
                self.scan_music()
            return
        try:
            if self.player.isPlaying():
                self.player.pause()
                self.play_btn.text = "PLAY"
            else:
                self.player.start()
                self.play_btn.text = "PAUSE"
        except Exception as e:
            self.status.text = "Player error: " + str(e)

    def previous_song(self):
        if not self.songs:
            return
        idx = max(0, self.current_index - 1)
        self.play_song(self.songs[idx])

    def next_song(self):
        if not self.songs:
            return
        import random
        if self.shuffle:
            idx = random.randrange(len(self.songs))
        else:
            idx = (self.current_index + 1) % len(self.songs)
        self.play_song(self.songs[idx])

    def toggle_shuffle(self, *_):
        self.shuffle = not self.shuffle
        self.shuffle_btn.text = "SHUFFLE ON" if self.shuffle else "SHUFFLE"

    def toggle_repeat(self, *_):
        self.repeat = not self.repeat
        self.repeat_btn.text = "REPEAT ON" if self.repeat else "REPEAT"

    def seek_touch_down(self, slider, touch):
        if slider.collide_point(*touch.pos):
            self.user_seeking = True
        return False

    def seek_touch_up(self, slider, touch):
        if slider.collide_point(*touch.pos):
            if self.player is not None and self.duration_ms > 0:
                try:
                    self.player.seekTo(int((slider.value / 100.0) * self.duration_ms))
                except Exception:
                    pass
            self.user_seeking = False
        return False

    def update_progress(self, _dt):
        if self.player is None:
            return
        try:
            if self.player.isPlaying() or self.duration_ms:
                pos = int(self.player.getCurrentPosition())
                dur = int(self.player.getDuration())
                if dur > 0:
                    self.duration_ms = dur
                    if not self.user_seeking:
                        self.progress.value = (pos / dur) * 100
                    self.elapsed.text = self.format_time(pos)
                    self.remaining.text = self.format_time(dur)
                if self.player.isPlaying():
                    self.play_btn.text = "PAUSE"
                # End-of-track handling
                if dur > 0 and pos >= dur - 500:
                    if self.repeat:
                        self.player.seekTo(0)
                        self.player.start()
                    else:
                        self.next_song()
        except Exception:
            pass

    @staticmethod
    def format_time(ms):
        seconds = max(0, int(ms / 1000))
        return f"{seconds // 60:02d}:{seconds % 60:02d}"

    def on_stop(self):
        self.release_player()

if __name__ == "__main__":
    ViraMusic().run()
