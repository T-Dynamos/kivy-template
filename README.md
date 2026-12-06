# kivy-template

A cross-platform **Kivy + KivyMD 2.x** application template for Desktop (Linux/macOS/Windows), Android (`arm64-v8a` via Buildozer + `T-Dynamos/python-for-android` `develop`), and iOS.

## Features

- **Lazy-Loaded Screen Architecture (`ScreenContainer`)**:
  - Registers screens in `myapp/ui/screen_container.py` (`screen_map`).
  - Loads `.kv` files and Python screen modules on demand and caches them.
  - Built-in **hot reload** on desktop using `watchfiles` (automatically disabled on Android/when `watchfiles` is absent).
- **Thread-Safe Settings Manager (`Settings`)**:
  - JSON-backed user settings stored in `app.user_data_dir/settings.json`, seeded from `myapp/settings/settings.json`.
- **Background Worker Pool (`bg_thread`)**:
  - `ThreadPoolExecutor`-based helper in `myapp/utils/thread.py` with `on_complete` callbacks scheduled back onto the Kivy main thread via `next_frame`.
- **Preconfigured Buildozer (`buildozer.spec`)**:
  - Targets `arm64-v8a` (aarch64) only.
  - Uses `p4a.fork = T-Dynamos`, `p4a.branch = develop`, `p4a.bootstrap = sdl2`, and `p4a.extra_index_urls` for prebuilt wheels.
  - Configured with `kivy==2.3.2`, `kivymd==2.0.0`, `materialyoucolor==3.0.3`, `numpy`, `pillow`, etc.
- **Modern Python Tooling**:
  - `pyproject.toml` configured for `uv`, `setuptools`, and `ruff`.

## Project Structure

```text
.
├── buildozer.spec          # Android/iOS buildozer configuration (p4a develop, arm64-v8a)
├── main.py                 # Top-level entrypoint (imports myapp.main)
├── pyproject.toml          # Project metadata, dependencies, uv/ruff config
├── README.md
└── myapp/
    ├── __init__.py         # Package version (__version__ = "0.1.0")
    ├── main.py             # Startup timing, config handshake, app launch
    ├── kivy_config.py      # Kivy Config setup, desktop window sizing, font registration
    ├── loggable.py         # Mixin wrapping Kivy's Logger
    ├── kv/
    │   ├── common.kv       # Shared/common screen KV
    │   └── home.kv         # Default HomeScreen KV
    ├── settings/
    │   ├── __init__.py
    │   ├── manager.py      # Thread-safe JSON Settings manager
    │   └── settings.json   # Default settings template
    ├── ui/
    │   ├── __init__.py
    │   ├── common.py       # CommonScreen
    │   ├── home.py         # HomeScreen
    │   ├── main.py         # MyAppMain (MDApp) & main_run()
    │   └── screen_container.py  # Screen registry, navigation, hot reload
    └── utils/
        ├── __init__.py
        ├── paths.py        # Cross-platform path helpers (kv, ui, assets, fonts, shaders)
        ├── thread.py       # Background ThreadPoolExecutor (bg_thread)
        └── ui_utils.py     # Clock helpers (next_frame, ui_epsilon)
```

## Getting Started

### 1. Rename the Template Package

1. Rename the `myapp/` directory to your package name (e.g., `yourapp/`).
2. Update references to `myapp` / `MyApp` in:
   - `main.py`
   - `pyproject.toml` (`name`, `[project.scripts]`, `[tool.setuptools.packages.find]`, `[tool.setuptools.dynamic]`)
   - `buildozer.spec` (`title`, `package.name`, `package.domain`, `version.filename`)
   - `yourapp/main.py`, `yourapp/ui/main.py`, `yourapp/kv/home.kv`

### 2. Run on Desktop

Using `uv`:

```bash
uv sync
uv run python main.py
```

### 3. Build Android APK (`arm64-v8a`)

```bash
buildozer android debug
```

The resulting APK is placed in `bin/`.

## Adding a New Screen

1. Create `myapp/kv/<name>.kv`:
   ```kv
   <MyNewScreen>:
       md_bg_color: app.theme_cls.backgroundColor
   ```
2. Create `myapp/ui/<name>.py`:
   ```python
   from kivymd.uix.screen import MDScreen

   class MyNewScreen(MDScreen):
       pass
   ```
3. Register it in `ScreenContainer.screen_map` inside `myapp/ui/screen_container.py`:
   ```python
   "my_new": {
       "kv": "<name>.kv",
       "module": "ui.<name>",
       "class": "MyNewScreen",
   },
   ```
4. Navigate to it with `app.screens.goto("my_new")`.
