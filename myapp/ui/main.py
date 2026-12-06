import time
import traceback

from kivy.core.window import Window
from kivy.metrics import dp
from kivymd.app import MDApp
from kivymd.uix.snackbar import MDSnackbar, MDSnackbarText

from ..loggable import Loggable
from ..settings import Settings
from ..utils.ui_utils import next_frame, ui_epsilon
from .screen_container import ScreenContainer


class MyAppMain(MDApp, Loggable):
    name = "MyApp"
    screens = ScreenContainer()

    def __init__(self, startup_started_at=None, **kwargs):
        super().__init__(**kwargs)
        self.startup_started_at = startup_started_at

    def apply_theme_style(self):
        if (style := self.settings.get("ui", "theme_style", "Dark")) != "Auto":
            self.theme_cls.theme_style = style
        self.theme_cls.dynamic_color = False
        self.theme_cls.primary_palette = "Orange"
        self.theme_cls.follow_system_theme = True

    def build(self):
        self.settings = Settings()
        self.apply_theme_style()
        self.screens.on_default_load = self.on_default_load
        self.screens.build_manager()
        return self.screens.manager

    def log_startup_time(self):
        if self.startup_started_at is None:
            return
        startup_time = time.perf_counter() - self.startup_started_at
        self._log(f"ui visible in '{startup_time:.3f}s'")

    def on_default_load(self, screen):
        self.log_startup_time()
        Window.bind(
            size=lambda _w, s: self._log(f"Window size changed -> {s}"),
            rotation=lambda _w, r: self._log(f"Window rotation changed -> {r}"),
        )
        next_frame(self.on_ui_visible, time=ui_epsilon * 10)
        self.screens.get("common")

    def on_ui_visible(self):
        pass

    def on_stop(self):
        self.screens.stop()

    def toast(self, text):
        text_widget = MDSnackbarText(text=text, role="small")
        text_widget.texture_update()
        MDSnackbar(
            text_widget,
            y=dp(24),
            duration=1,
            pos_hint={"center_x": 0.5},
            size_hint_x=None,
            radius=[dp(20)] * 4,
            width=text_widget.texture.width + dp(30),
        ).open()


def main_run(startup_started_at=None):
    app_instance = MyAppMain(startup_started_at=startup_started_at)
    try:
        app_instance.run()
    except Exception:
        print(traceback.format_exc())
        app_instance.stop()
