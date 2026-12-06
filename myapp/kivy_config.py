# ruff: noqa: E402

import ast
import logging
import os
import sys

if not hasattr(ast, "Str"):
    ast.Str = ast.Constant

if sys.platform.startswith("linux"):
    os.environ.setdefault("__NV_PRIME_RENDER_OFFLOAD", "1")
    os.environ.setdefault("__GLX_VENDOR_LIBRARY_NAME", "nvidia")

os.environ.setdefault("SDL_TOUCH_MOUSE_EVENTS", "0")

from kivy.config import Config
from kivy.core.text import LabelBase

logging.disable(logging.DEBUG)

Config.set("graphics", "vsync", 0)
Config.set("graphics", "maxfps", 150)
Config.set("graphics", "verify_gl_main_thread", 0)
Config.set("modules", "showtouch", "")
Config.set("input", "mouse", "mouse")
Config.set("widgets", "scroll_distance", 6)
Config.set("widgets", "scroll_timeout", 500)
Config.write()

from kivy.core.window import Window
from kivy.uix.widget import Widget
from kivy.utils import platform
from kivymd.app import MDApp

from .utils.paths import get_font


def get_app(self):
    if self._app is None:
        self._app = MDApp.get_running_app()
    return self._app


if platform.lower() not in ["android", "ios"]:
    Window.size = [Window.dpi * 5, Window.dpi * 9]

Widget._app = None
Widget.app = property(get_app)


def handshake():
    mono_font = get_font("JetBrainsMonoNerdFontMono-Regular.ttf")
    if os.path.exists(mono_font):
        LabelBase.register(name="mono", fn_regular=mono_font)
