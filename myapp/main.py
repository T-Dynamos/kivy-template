import time


def main():
    startup_started_at = time.perf_counter()
    from myapp.kivy_config import handshake
    from myapp.ui.main import main_run

    handshake()
    main_run(startup_started_at=startup_started_at)


main()
