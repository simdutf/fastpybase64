# fastpybase64

[![Tests](https://github.com/simdutf/fastpybase64/actions/workflows/tests.yml/badge.svg)](https://github.com/simdutf/fastpybase64/actions/workflows/tests.yml)

A Python binding for the base64 functions of
[simdutf](https://github.com/simdutf/simdutf), the library that Node.js uses
for base64. It is a drop-in replacement for the standard
library's `base64` module: every function returns the same bytes and raises
the same exceptions as its counterpart in `base64`, for every input. It
decodes up to 60 times faster than the standard library and up to 13 times
faster than [pybase64](https://github.com/mayeut/pybase64), and it is
several times faster than both on small inputs.

With pip:

```sh
pip install fastpybase64
```

With uv:

```sh
uv pip install fastpybase64      # in a uv project: uv add fastpybase64
```

Wheels are built for Linux, macOS and Windows, for Python 3.10 to 3.15,
including free-threaded Python 3.14 and 3.15.

## Usage

```python
import fastpybase64 as base64

base64.b64encode(b"hello")                     # b'aGVsbG8='
base64.b64decode("aGVsbG8=")                   # b'hello'
base64.b64decode(b"aGVsbG8=", validate=True)   # b'hello'
base64.urlsafe_b64encode(b"\xfb\xff")          # b'-_8='
base64.encodebytes(data)                       # MIME: lines of 76 characters
```

| function | |
|---|---|
| `b64encode(s, altchars=None)` | standard alphabet, or any two replacement characters for `+` and `/` |
| `b64decode(s, altchars=None, validate=False)` | |
| `standard_b64encode(s)`, `standard_b64decode(s)` | |
| `urlsafe_b64encode(s)`, `urlsafe_b64decode(s)` | alphabet with `-` and `_` |
| `encodebytes(s)`, `decodebytes(s)` | MIME style: a newline after every 76 characters |
| `get_implementation()` | the kernel simdutf selected for this processor (`icelake`, `haswell`, `arm64`, ...) |
| `set_exact_sizing(enabled)`, `get_exact_sizing()` | size decoded outputs exactly (off by default, see [Memory](#memory)) |
| `simdutf_version`, `__version__` | versions of simdutf and of fastpybase64 |

The functions accept what `base64` accepts: `bytes`, `bytearray`,
`memoryview` and other buffers, and ASCII `str` for the decoders.

### Same results as `base64`

simdutf decodes base64 following the WHATWG forgiving-base64 rules, used by
`atob` in web browsers. These rules differ from those of Python's `binascii`
module: simdutf skips ASCII spaces and accepts missing padding, whereas the
standard library requires padding and, with `validate=True`, rejects spaces.
fastpybase64 keeps Python's behavior. Each call decodes with simdutf, then a
cheap check confirms that `base64` would return the same bytes for this
input. When it cannot confirm it, fastpybase64 calls `base64` with the same
arguments and returns its result or lets its exception propagate. So invalid
input raises exactly the `binascii.Error` that `base64` would raise, with
the same message, and the rare inputs where `base64` is lenient in odd ways
(characters after the padding, for example) give the same bytes.

* With `validate=False` (the default), spaces, newlines and other characters
  outside the alphabet are ignored, as in `base64`. simdutf skips spaces and
  line breaks while it decodes: 1 MiB of MIME data (a newline every 76
  characters) decodes at 13.0 GB/s on an Apple M4 Max, against 14.6 GB/s
  without newlines (pybase64: 4.0 GB/s, `base64`: 2.0 GB/s).
* With `validate=True`, any character outside the alphabet, including a
  space or a newline, raises `binascii.Error`.
* Characters after the padding are handled as in the version of Python you
  run: Python 3.13 and earlier stop decoding at the padding, Python 3.14
  continues or raises.
* `urlsafe_b64decode`, like the standard library, accepts both alphabets
  (`+/` and `-_`).
* An `altchars` other than `b"+/"` and `b"-_"` is handled by encoding with
  simdutf and then replacing the two characters; decoding with such an
  alphabet is left to `base64`.

### Memory

A decoder does not know how many bytes it will produce until it has skipped
the spaces and line breaks, so fastpybase64 allocates the maximal length,
which counts them as data. When the result is shorter by at most 1/8, the
`bytes` object keeps its allocation: about 2.6% of it goes unused for MIME
input (a CRLF every 76 characters). Shrinking the allocation instead would
make large MIME inputs several times slower on Linux, because glibc would
then map fresh memory for every call. A larger difference (input that is
mostly spaces, for example) is given back.

`fastpybase64.set_exact_sizing(True)` sizes every decoded output exactly
for valid input, with an extra pass over the input, so that no memory goes
unused. Valid input contains only base64 alphabet characters, `=` padding,
and ASCII whitespace: any byte at or below 0x20, which covers a CRLF every
76 characters. A byte above 0x20 and outside the alphabet is counted in
that length and then ignored, so the allocation can be larger than the
output. Decoding is then slower: on an Intel Xeon Gold 6548N, 1 MiB decodes
at 14.2 GB/s instead of 19.5 GB/s, and 1 MiB of MIME data at 12.8 GB/s
instead of 16.6 GB/s. The setting applies to the whole process.

### Threads

The GIL is released while encoding or decoding 64 KiB or more, so several
threads can work at once. The module is marked free-threading compatible
(`Py_MOD_GIL_NOT_USED`), so importing it on a free-threaded build of Python
does not enable the GIL. Do not change a `bytearray` while another thread
encodes or decodes it: the result would be unpredictable (its size cannot
change, so memory stays safe).

## Build and test

Python 3.10 or newer, and a C++17 compiler (clang, GCC or MSVC). The simdutf
9.6.0 amalgamation is in `vendor/`. Only its base64 functions are compiled
(see `setup.py`).

pip:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -U pip
python -m pip install -e ".[test]"
pytest tests
```

uv:

```sh
uv venv
. .venv/bin/activate
uv pip install -e ".[test]"
pytest tests
```

The tests compare every function with `base64`, results and exceptions, on
inputs of every length from 0 to 199 bytes and larger ones, on the edge cases
of padding and of characters outside the alphabet, on every supported input
type, on wrong arguments, and on thousands of randomly corrupted inputs.

`bench.py` compares fastpybase64 with `base64` and pybase64 (the `bench`
extra) from 16 bytes to 16 MiB:

```sh
python -m pip install -e ".[bench]"
python bench.py
python bench.py --sizes 64,4096,65536 --ops b64encode,b64decode --processes 3
```

## Benchmarks

Intel Xeon Gold 6548N (Emerald Rapids), one core, Python 3.14.10,
fastpybase64 0.3.0 (simdutf 9.6.0, `icelake` kernel), pybase64 1.5.1 (its
AVX512VBMI kernel), random bytes. Speeds are in GB/s of binary data, for
encoding and decoding alike (higher is better). Each number is the median of
eight fresh processes, each with the buffers at different addresses: the
speed of a single process can be off by up to 10%, depending on where its
input and output land in memory.

### Decoding

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/simdutf/fastpybase64/main/doc/perf_decode_dark.png">
  <img src="https://raw.githubusercontent.com/simdutf/fastpybase64/main/doc/perf_decode.png" width="80%" alt="Decoding 64 KiB: fastpybase64 b64decode 33.37 GB/s, fastpybase64 validate=True 31.35, pybase64 validate=True 14.76, pybase64 b64decode 3.44, base64 b64decode 1.05, base64 validate=True 0.52">
</picture>

| function | size | `base64` | pybase64 | fastpybase64 |
|---|---:|---:|---:|---:|
| `b64decode` | 64 B | 0.31 | 0.44 | **0.91** |
| | 4 KiB | 1.00 | 3.01 | **20.31** |
| | 64 KiB | 1.05 | 3.44 | **33.37** |
| | 1 MiB | 1.06 | 3.46 | **19.52** |
| `b64decode(validate=True)` | 64 B | 0.18 | 0.23 | **0.41** |
| | 4 KiB | 0.50 | 7.14 | **13.62** |
| | 64 KiB | 0.52 | 14.76 | **31.35** |
| | 1 MiB | 0.52 | 14.90 | **19.34** |
| `urlsafe_b64decode` | 64 B | 0.19 | 0.16 | **0.95** |
| | 64 KiB | 0.75 | 2.53 | **32.99** |
| `decodebytes` | 64 KiB | 1.05 | | **21.44** |

pybase64 is fast only with `validate=True`; by default (`validate=False`, as
in `base64`) and in `urlsafe_b64decode`, it is 5 to 13 times slower than
fastpybase64 from 4 KiB on. pybase64 has no
`decodebytes`.

### MIME

Lines of 76 characters ending with CRLF, same setup. Speeds are GB/s of
binary data.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/simdutf/fastpybase64/main/doc/perf_mime_dark.png">
  <img src="https://raw.githubusercontent.com/simdutf/fastpybase64/main/doc/perf_mime.png" width="80%" alt="Decoding 64 KiB of MIME base64 (CRLF): fastpybase64 21.35 GB/s, pybase64 2.91, base64 1.04">
</picture>

| function | size | `base64` | pybase64 | fastpybase64 |
|---|---:|---:|---:|---:|
| `b64decode`, MIME | 64 B | 0.31 | 0.41 | **0.88** |
| | 4 KiB | 0.97 | 2.48 | **13.56** |
| | 64 KiB | 1.04 | 2.91 | **21.35** |
| | 1 MiB | 1.04 | 2.93 | **16.57** |

fastpybase64 skips the line breaks while decoding. At 64 KiB it reaches
21.35 GB/s, seven times pybase64 (2.91 GB/s) and twenty times `base64`
(1.04 GB/s). At 1 MiB it still runs at 16.57 GB/s.

### Encoding

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/simdutf/fastpybase64/main/doc/perf_encode_dark.png">
  <img src="https://raw.githubusercontent.com/simdutf/fastpybase64/main/doc/perf_encode.png" width="80%" alt="Encoding 64 KiB: fastpybase64 b64encode 32.08 GB/s, fastpybase64 urlsafe_b64encode 31.97, pybase64 b64encode 29.90, pybase64 urlsafe_b64encode 9.51, base64 b64encode 0.97, base64 urlsafe_b64encode 0.71">
</picture>

| function | size | `base64` | pybase64 | fastpybase64 |
|---|---:|---:|---:|---:|
| `b64encode` | 64 B | 0.44 | 0.40 | **1.24** |
| | 4 KiB | 0.94 | 15.63 | **28.79** |
| | 64 KiB | 0.97 | 29.90 | **32.08** |
| | 1 MiB | 0.73 | 18.56 | 18.60 |
| `b64encode(altchars=b"*!")` | 64 B | 0.17 | 0.23 | **0.48** |
| | 64 KiB | 0.70 | 9.65 | 9.15 |
| `urlsafe_b64encode` | 64 B | 0.31 | 0.21 | **1.21** |
| | 64 KiB | 0.71 | 9.51 | **31.97** |
| `encodebytes` | 64 B | 0.11 | 0.51 | **1.15** |
| | 64 KiB | 0.36 | 1.19 | **22.23** |

From 64 KiB on, `b64encode` runs at about the same speed in pybase64 and
fastpybase64 (within 8%): both use the same AVX-512 algorithm. The same goes
for other alphabets (`altchars`). On smaller inputs, and for the URL-safe
alphabet and MIME line breaks, fastpybase64 is faster.

### Small inputs

On small inputs, the cost of the call dominates. fastpybase64 parses its
arguments without creating objects and writes the result directly into the
`bytes` object it returns.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/simdutf/fastpybase64/main/doc/perf_small_dark.png">
  <img src="https://raw.githubusercontent.com/simdutf/fastpybase64/main/doc/perf_small.png" width="80%" alt="Time per call for 64 bytes: fastpybase64 b64encode 52 ns, pybase64 160 ns, base64 145 ns; fastpybase64 b64decode 70 ns, pybase64 145 ns, base64 206 ns">
</picture>

### Apple M4 Max

macOS, Python 3.14.10, simdutf's `arm64` (NEON) kernel, pybase64 with its
NEON kernel. GB/s:

| function | size | `base64` | pybase64 | fastpybase64 |
|---|---:|---:|---:|---:|
| `b64encode` | 64 B | 0.71 | 0.87 | **1.97** |
| | 64 KiB | 1.81 | 23.21 | 23.40 |
| `b64decode` | 64 B | 0.51 | 0.70 | **1.39** |
| | 64 KiB | 2.01 | 4.24 | **14.09** |
| `b64decode(validate=True)` | 64 KiB | 1.14 | 12.30 | **14.00** |
| `urlsafe_b64decode` | 64 KiB | 1.32 | 3.63 | **13.21** |
| `encodebytes` | 64 KiB | 0.60 | 8.75 | **21.43** |

## Releases

`./release.sh X.Y.Z` sets the version in `pyproject.toml` and
`src/fastpybase64.cpp`, runs the tests in a fresh virtual environment,
commits, tags `vX.Y.Z` and pushes. The tag starts the `buildwheels` workflow,
which builds the wheels and the source distribution, uploads them to PyPI,
and publishes a GitHub release. The notes are the commits since the previous tag.

## References

* Daniel Lemire, [Fast Forgiving Base64 Decoding with SIMD Instructions](https://dl.acm.org/doi/10.1145/3859286), ACM Transactions on Architecture and Code Optimization, 2026.
* Wojciech Muła, Daniel Lemire, [Base64 encoding and decoding at almost the speed of a memory copy](https://arxiv.org/abs/1910.05109), Software: Practice and Experience 50 (2), 2020.
* Wojciech Muła, Daniel Lemire, [Faster Base64 Encoding and Decoding using AVX2 Instructions](https://arxiv.org/abs/1704.00605), ACM Transactions on the Web 12 (3), 2018.

## License

Apache-2.0 or MIT, at your option, like simdutf.
