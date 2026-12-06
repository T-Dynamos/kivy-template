from kivy.logger import Logger


class Loggable:
    def _log(self, message, mode="info"):
        getattr(Logger, mode)(f"{self.__class__.__name__}: {message}")
