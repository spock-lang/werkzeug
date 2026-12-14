from __future__ import annotations

import pytest

from werkzeug.datastructures import Range


@pytest.mark.parametrize(
    "header",
    [
        "bytes=-1",
        "bytes=-500",
        "bytes=-99999999999999999999",
        "bytes=0-0",
        "bytes=0-",
    ],
)
def test_range_on_empty_resource_is_unsatisfiable(header: str) -> None:
    """RFC 9110 §14.1.2: any byte range (including suffix-byte-range) on a 0-byte
    representation is unsatisfiable and must return None, never Content-Range 0--1/0."""
    r = Range.from_header(header)
    assert r is not None
    assert r.make_content_range(0) is None
    assert r.make_content_range(-1) is None
