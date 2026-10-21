"""Windows taskbar identity stays stable when launched with pythonw."""
import ctypes
import os

APP_ID='Mizansen.PhotoArchive.Desktop'

def configure_windows_identity():
    if os.name!='nt':return False
    try:
        configure=ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID
        configure.argtypes=[ctypes.c_wchar_p]
        configure.restype=ctypes.c_long
        return configure(APP_ID)==0
    except (AttributeError,OSError):
        return False
