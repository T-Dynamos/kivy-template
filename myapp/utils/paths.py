from os.path import abspath, dirname, join


def get_root_dir():
    return abspath(join(dirname(__file__), ".."))


def get_kv_dir():
    return join(get_root_dir(), "kv")


def get_ui_dir():
    return join(get_root_dir(), "ui")


def get_assets_dir():
    return join(get_root_dir(), "assets")


def get_fonts_dir():
    return join(get_assets_dir(), "fonts")


def get_font(font):
    return join(get_fonts_dir(), font)


def get_kv_file(file_name):
    return join(get_kv_dir(), file_name)


def get_asset_file(file_name):
    return join(get_assets_dir(), file_name)


def get_shaders_dir():
    return join(get_assets_dir(), "shaders")


def get_shader(file_name):
    return join(get_shaders_dir(), file_name)
