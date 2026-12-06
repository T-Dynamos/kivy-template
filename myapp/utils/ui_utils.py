from kivy.clock import Clock


def next_frame(func, *args, **kwargs):
    if (time := kwargs.pop("time", None)) is not None:
        return Clock.schedule_once(lambda _: func(*args, **kwargs), time)
    return Clock.schedule_once(lambda _: func(*args, **kwargs))


ui_epsilon = 1 / 60
