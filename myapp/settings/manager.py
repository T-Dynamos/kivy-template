import json
from os import makedirs
from os.path import dirname, join
from threading import RLock

from kivy.app import App

from ..loggable import Loggable

main_app = App.get_running_app


class Settings(Loggable):
    file_name = "settings.json"

    def __init__(self):
        self._settings = {}
        self._file_lock = RLock()
        self.load()

    @property
    def app(self):
        app = main_app()
        if app is None:
            raise RuntimeError("App is not running")
        return app

    @property
    def base_dir(self):
        return self.app.user_data_dir

    @property
    def file_path(self):
        return join(self.base_dir, self.file_name)

    @property
    def default_file_path(self):
        return join(dirname(__file__), self.file_name)

    def _ensure_dir(self):
        makedirs(self.base_dir, exist_ok=True)

    def _read_json_file(self, file_path):
        with open(file_path) as file:
            return json.load(file)

    def _load_default_settings(self):
        data = self._read_json_file(self.default_file_path)
        if not isinstance(data, dict):
            raise ValueError("default settings.json must contain a JSON object")
        return data

    def _write_default_settings_file(self):
        self._settings = self._load_default_settings()
        self.save()

    def load(self):
        with self._file_lock:
            self._ensure_dir()
            try:
                data = self._read_json_file(self.file_path)
            except FileNotFoundError:
                self._write_default_settings_file()
                return self._settings
            except json.JSONDecodeError:
                self._settings = {}
                self._log(f"invalid json in '{self.file_path}', using empty settings")
                return self._settings

            self._settings = data if isinstance(data, dict) else {}
            return self._settings

    def save(self):
        with self._file_lock:
            self._ensure_dir()
            with open(self.file_path, "w") as file:
                json.dump(self._settings, file, indent=2)

    def get(self, section, key, default=None):
        with self._file_lock:
            return self._settings.get(section, {}).get(key, default)

    def set(self, section, key, value):
        with self._file_lock:
            self._settings.setdefault(section, {})[key] = value
            self.save()
