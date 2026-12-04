from pathlib import Path

SCREEN_SIZE = (1448, 1072)
FONT_PX = 44
AUTOSAVE_IDLE_S = 3.0
AUTOSAVE_MAX_S = 15.0
WRITING_DIR = Path.home() / "writing"
PANEL_VCOM = -2.81  # printed on the orange label of this panel's ribbon cable
REFRESH_FULL_EVERY_S = 60.0  # clean the whole panel at least this often while typing
REFRESH_FULL_EVERY_N = 40  # ...or after this many fast updates
REFRESH_IDLE_CLEAN_S = 4.0  # clean the whole panel this long after typing stops
BLANK_TIMEOUT_S = 10.0  # longest we wait for the white wipe before halting anyway
