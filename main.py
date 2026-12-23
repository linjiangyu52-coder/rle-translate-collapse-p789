"""Repeat-density routed run-length encoder.

Reads the single file in /input and writes its run-length encoding to
/output/<id>.out. Two routes, chosen by sampling how often neighbouring
letters repeat:

- Few repeats (most runs are length 1): interleave a '1' after every
  letter in a bytearray (C-speed slice assignment), then collapse the
  few repeated pairs with one regex substitution.
- Many repeats: a tight byte loop with precomputed letter+digit pairs
  for counts below 10, which beats paying a regex callback per run.

A single run covering the whole line is caught by a C-speed count.
"""

import os
from operator import eq

# Precomputed b"a1" .. b"z9" pieces, keyed by (letter << 4) | count.
PAIRS = {
    (letter << 4) | count: bytes((letter, 48 + count))
    for letter in range(97, 123)
    for count in range(1, 10)
}

SAMPLE = 4096
REPEAT_LIMIT = 0.12


def repeat_fraction(data):
    """Share of equal neighbours in three sampled windows."""
    n = len(data)
    repeats = 0
    total = 0
    for start in (0, n // 2, max(0, n - SAMPLE)):
        chunk = data[start:start + SAMPLE]
        if len(chunk) > 1:
            repeats += sum(map(eq, chunk, chunk[1:]))
            total += len(chunk) - 1
    return repeats / total if total else 0.0


def encode_sparse(data):
    """Interleave '1' after each letter, collapse repeated pairs."""
    import re

    buf = bytearray(len(data) * 2)
    buf[0::2] = data
    buf[1::2] = b"1" * len(data)
    return re.sub(
        rb"(?P<c>[a-z])1(?:(?P=c)1)+",
        lambda m: m.group(1) + str(len(m.group(0)) // 2).encode(),
        bytes(buf),
    )


def encode_dense(data):
    """Plain byte loop; counts under 10 come from the pair table."""
    out = []
    append = out.append
    pairs = PAIRS
    prev = data[0]
    count = 1
    for ch in data[1:]:
        if ch == prev:
            count += 1
        else:
            if count < 10:
                append(pairs[(prev << 4) | count])
            else:
                append(bytes((prev,)) + str(count).encode())
            prev = ch
            count = 1
    if count < 10:
        append(pairs[(prev << 4) | count])
    else:
        append(bytes((prev,)) + str(count).encode())
    return b"".join(out)


def encode(data):
    if not data:
        return b""
    if len(data) > SAMPLE:
        fraction = repeat_fraction(data)
        if fraction > 0.9 and data.count(data[:1]) == len(data):
            return data[:1] + str(len(data)).encode()
        if fraction > REPEAT_LIMIT:
            return encode_dense(data)
        return encode_sparse(data)
    return encode_dense(data)


def main():
    name = os.listdir("/input")[0]
    with open("/input/" + name, "rb") as fh:
        data = fh.read().rstrip(b"\r\n")
    stem = name[:-3] if name.endswith(".in") else name
    with open("/output/" + stem + ".out", "wb") as fh:
        fh.write(encode(data))


if __name__ == "__main__":
    main()
