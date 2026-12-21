def __init__(self, schedule, config_path, get_config, apply_config, root, on_notes, on_launcher, startup_cmd=None,
             publish=None, launcher=None):
    self.schedule, self.path, self.get_config, self.apply_config = schedule, config_path, get_config, apply_config
    self.root, self.on_notes, self.on_launcher, self.startup_cmd = root, on_notes, on_launcher, startup_cmd
    self.publish = publish  # set when the Rune UI draws the window; the API key never goes there
    self.launcher = launcher  # the App Launcher: its assistant settings get a tab of their own in Rune
    self.win = None
