from __future__ import annotations

import pytest

from werkzeug.sansio.multipart import Data
from werkzeug.sansio.multipart import Epilogue
from werkzeug.sansio.multipart import Field
from werkzeug.sansio.multipart import File
from werkzeug.sansio.multipart import MultipartDecoder
from werkzeug.sansio.multipart import NeedData


def _decode_parts(boundary: bytes, wire: bytes, chunk_size: int) -> tuple[list[bytes], bytes]:
    decoder = MultipartDecoder(boundary)
    parts: list[bytes] = []
    cur = bytearray()
    epilogue = b""
    pos = 0
    while True:
        ev = decoder.next_event()
        if isinstance(ev, NeedData):
            if pos >= len(wire):
                decoder.receive_data(None)
            else:
                decoder.receive_data(wire[pos : pos + chunk_size])
                pos += chunk_size
        elif isinstance(ev, (Field, File)):
            cur = bytearray()
        elif isinstance(ev, Data):
            cur.extend(ev.data)
            if not ev.more_data:
                parts.append(bytes(cur))
        elif isinstance(ev, Epilogue):
            epilogue = ev.data
            break
    return parts, epilogue


@pytest.mark.parametrize("chunk_size", [1, 2, 3, 5, 7, 1024])
def test_multipart_chunked_closing_boundary_does_not_corrupt_with_trailing_cr(
    chunk_size: int,
) -> None:
    """Splitting CRLF--boundary-- across chunks must not emit a spurious trailing CR."""
    boundary = b"a-b"
    wire = (
        b"--a-b\r\n"
        b'Content-Disposition: form-data; name="f0"\r\n\r\n'
        b"hello\r\n"
        b"--a-b--\r\n"
    )
    parts, epilogue = _decode_parts(boundary, wire, chunk_size)
    assert parts == [b"hello"]
    assert epilogue == b""


@pytest.mark.parametrize("chunk_size", [1, 2, 5, 1024])
def test_multipart_body_containing_closing_boundary_prefix_not_truncated(
    chunk_size: int,
) -> None:
    """Body lines like --bound--not-close must not falsely match the closing boundary."""
    boundary = b"bound"
    wire = (
        b"--bound\r\n"
        b'Content-Disposition: form-data; name="f0"\r\n\r\n'
        b"before\r\n--bound--not-close\r\nafter\r\n"
        b"--bound\r\n"
        b'Content-Disposition: form-data; name="f1"\r\n\r\n'
        b"second\r\n"
        b"--bound--\r\n"
        b"tail"
    )
    parts, epilogue = _decode_parts(boundary, wire, chunk_size)
    assert parts == [b"before\r\n--bound--not-close\r\nafter", b"second"]
    assert epilogue == b"tail"


@pytest.mark.parametrize("chunk_size", [1, 2, 1024])
def test_multipart_closing_boundary_without_trailing_crlf_and_with_lwsp(
    chunk_size: int,
) -> None:
    """Closing boundary without trailing CRLF and boundaries with trailing LWSP work."""
    boundary = b"foo"
    wire1 = (
        b"--foo   \r\n"
        b'Content-Disposition: form-data; name="f0"\r\n\r\n'
        b"hello\r\n"
        b"--foo--  "
    )
    parts1, epilogue1 = _decode_parts(boundary, wire1, chunk_size)
    assert parts1 == [b"hello"]
    assert epilogue1 == b""
