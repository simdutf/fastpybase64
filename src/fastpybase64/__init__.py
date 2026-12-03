"""Fast Base64 encoding and decoding backed by simdutf.

The functions mirror the standard library's base64 module and return
identical results (and raise identical exceptions) for every input.
"""

from ._fastpybase64 import (
    __version__,
    b64decode,
    b64encode,
    decodebytes,
    encodebytes,
    get_exact_sizing,
    get_implementation,
    set_exact_sizing,
    simdutf_version,
    standard_b64decode,
    standard_b64encode,
    urlsafe_b64decode,
    urlsafe_b64encode,
)

__all__ = [
    "__version__",
    "b64decode",
    "b64encode",
    "decodebytes",
    "encodebytes",
    "get_exact_sizing",
    "get_implementation",
    "set_exact_sizing",
    "simdutf_version",
    "standard_b64decode",
    "standard_b64encode",
    "urlsafe_b64decode",
    "urlsafe_b64encode",
]
