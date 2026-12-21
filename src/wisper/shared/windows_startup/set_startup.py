import winreg

from wisper.shared.windows_startup.constants import _RUN_KEY, _RUN_VALUE


def set_startup(cmd: str | None) -> None:
    """cmd = command line to run at logon; None removes the entry."""
    with winreg.OpenKey(
        winreg.HKEY_CURRENT_USER, _RUN_KEY, 0, winreg.KEY_SET_VALUE
    ) as key:
        if cmd:
            winreg.SetValueEx(key, _RUN_VALUE, 0, winreg.REG_SZ, cmd)
        else:
            try:
                winreg.DeleteValue(key, _RUN_VALUE)
            except OSError:
                pass
