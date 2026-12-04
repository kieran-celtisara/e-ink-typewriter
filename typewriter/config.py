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
SPLASH_CAT = Path(__file__).parent.parent / "assets" / "splash-cat.gif"
SPLASH_TITLE = Path(__file__).parent.parent / "assets" / "splash-title.png"
SPLASH_FRAME_S = 1.0  # how long each cat frame stays up
SPLASH_HOLD_S = 2.0  # how long the last frame stays before the editor appears
WIFI_POLL_S = 30.0  # how often the top bar asks NetworkManager for the WiFi state
PANEL_FAST_MODE = "DU"  # the update used while typing: "DU" (cleaner) or "A2" (faster, ghosts more)
SYNC_REMOTE = "gdrive:typewriter"  # rclone remote and folder: "typewriter" in the root of My Drive
SYNC_MIN_GAP_S = 120.0  # at least this long between sync runs started by saving
SYNC_POLL_S = 600.0  # while connected, sync at least this often so edits from elsewhere arrive
