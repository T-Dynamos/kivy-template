"""ScreenContainer loads, caches, navigates and hot reloads the app's screens."""

import importlib
import os
import threading
import traceback
from importlib import import_module

try:
    import watchfiles
except ImportError:
    watchfiles = None

from kivy.clock import mainthread
from kivy.lang.builder import Builder
from kivymd.uix.screenmanager import MDScreenManager
from kivymd.uix.transition import MDSharedAxisTransition

from ..loggable import Loggable
from ..utils.paths import get_kv_dir, get_kv_file, get_ui_dir
from ..utils.ui_utils import next_frame

_PKG = __name__.split(".")[0]


class ScreenContainer(Loggable):
    """Manages screen registration, lazy loading, navigation and hot reload."""

    default_screen = "home"
    on_default_load = None

    screen_map = {
        "common": {
            "kv": "common.kv",
            "module": "ui.common",
            "class": "CommonScreen",
        },
        "home": {
            "kv": "home.kv",
            "module": "ui.home",
            "class": "HomeScreen",
        },
    }

    def __init__(self):
        self.manager = None
        self._screens = {}
        self._loaded_kv = set()
        self._hotreload_stop = threading.Event()
        self._hotreload_thread = None

    def build_manager(self):
        self.manager = MDScreenManager(
            transition=MDSharedAxisTransition(transition_axis="x", duration=0.2)
        )
        screen = self.get(self.default_screen)
        self.manager.current = self.default_screen
        if self.on_default_load is not None:
            next_frame(self.on_default_load, screen)
        self._start_hotreload()
        return self.manager

    def get(self, name):
        if name in self._screens:
            return self._screens[name]
        meta = self.screen_map.get(name)
        if meta is None:
            raise KeyError(f"Unknown screen: {name}")

        kv_name = meta.get("kv", f"{name}.kv")
        kv_path = get_kv_file(kv_name)
        if kv_path not in self._loaded_kv and os.path.exists(kv_path):
            Builder.load_file(kv_path)
            self._loaded_kv.add(kv_path)

        module = import_module(f"{_PKG}.{meta['module']}")
        cls = getattr(module, meta["class"])
        screen = cls(name=name)
        self._screens[name] = screen
        self.manager.add_widget(screen)
        return screen

    def goto(self, name):
        self.get(name)
        self.manager.current = name

    def _start_hotreload(self):
        if watchfiles is None or self._hotreload_thread is not None:
            return
        self._hotreload_thread = threading.Thread(
            target=self._hotreload_loop, daemon=True
        )
        self._hotreload_thread.start()

    def _hotreload_loop(self):
        watch_dirs = [get_kv_dir(), get_ui_dir()]
        for changes in watchfiles.watch(*watch_dirs, stop_event=self._hotreload_stop):
            for _change, path in changes:
                self._on_file_change(path)

    @mainthread
    def _on_file_change(self, path):
        basename = os.path.basename(path)
        for name, meta in self.screen_map.items():
            kv_name = meta.get("kv", f"{name}.kv")
            py_name = f"{meta['module'].split('.')[-1]}.py"
            if basename in (kv_name, py_name, *meta.get("reload_extras", [])):
                try:
                    self.reload(name)
                except Exception:
                    self._log(traceback.format_exc(), mode="error")

    def reload(self, name):
        meta = self.screen_map.get(name)
        if meta is None:
            return
        kv_path = get_kv_file(meta.get("kv", f"{name}.kv"))
        if kv_path in self._loaded_kv:
            Builder.unload_file(kv_path)
            self._loaded_kv.discard(kv_path)
        if name in self._screens:
            old = self._screens.pop(name)
            was_current = self.manager.current == name
            self.manager.remove_widget(old)
            module = import_module(f"{_PKG}.{meta['module']}")
            importlib.reload(module)
            new_screen = self.get(name)
            if was_current:
                self.manager.current = name
                return new_screen

    def stop(self):
        self._hotreload_stop.set()
