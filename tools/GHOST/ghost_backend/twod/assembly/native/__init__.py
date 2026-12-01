"""Platform-specific paths for the optional native 2-D kernels."""
import platform
from pathlib import Path
import sys


def library_path(name):
    if sys.platform == 'darwin':
        filename = f'libghost_{name}.darwin-{platform.machine().lower()}.dylib'
    elif sys.platform == 'win32':
        filename = f'ghost_{name}.dll'
    else:
        filename = f'libghost_{name}.so'
    return Path(__file__).with_name(filename)
