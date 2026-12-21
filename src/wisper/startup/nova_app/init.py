import threading


def __init__(self, cfg, cfg_path, root, transcriber, instance):
    self.cfg, self.cfg_path, self.root = cfg, cfg_path, root
    self.transcriber, self.instance = transcriber, instance
    self.tray = None  # set by _build_windows; the UI sends tray clicks only after it has a menu
    self.listening = True
    self.paused = False
    self.meeting_active = False
    self.quitting = False
    self.resource_lock = threading.RLock()
    self.shutdown_done = threading.Event()
