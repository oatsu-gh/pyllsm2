"""Type stub for the cffi-generated extension module."""

from typing import Any

import cffi

ffi: cffi.FFI
# C functions and constants are generated dynamically, so they cannot be typed statically.
lib: Any
