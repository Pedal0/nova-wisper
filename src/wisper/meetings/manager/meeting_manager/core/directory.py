from pathlib import Path

from wisper.shared.files.user_data_dir import user_data_dir


def directory(self):
    configured = self.get_config().meeting_directory
    return Path(configured).expanduser() if configured else user_data_dir() / "meetings"
