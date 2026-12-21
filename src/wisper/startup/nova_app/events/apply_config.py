import logging


def apply_config(self, value):
    self.cfg = value
    logging.getLogger().setLevel(self.cfg.log_level)
