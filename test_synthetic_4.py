"""Regression tests for JSONDecodeError column number reporting on multi-line
JSON documents.

When a JSON parse error occurs on a line other than the first, the reported
column number (``colno``, ``endcolno``) must correspond to the character's
position within its own line (1-based), **not** be offset by the position of
the preceding newline character.
"""
import simplejson as json


def test_multiline_error_colno_basic():
    """Column on the second line of a multi-line document should be 1-based
    relative to the start of that line."""
    # '{}\na\nb' — extra data starts at the 'a' on line 2, column 1
    try:
        json.loads('{}\na\nb')
    except json.JSONDecodeError as exc:
        assert exc.lineno == 2, f"lineno: expected 2, got {exc.lineno}"
        assert exc.colno == 1, f"colno: expected 1, got {exc.colno}"
    else:
        raise AssertionError("Expected JSONDecodeError")


def test_multiline_error_endcolno():
    """End-column on the last line should also be 1-based relative to its
    line start."""
    try:
        json.loads('{}\na\nb')
    except json.JSONDecodeError as exc:
        assert exc.endlineno == 3, (
            f"endlineno: expected 3, got {exc.endlineno}")
        assert exc.endcolno == 2, (
            f"endcolno: expected 2, got {exc.endcolno}")
    else:
        raise AssertionError("Expected JSONDecodeError")


def test_multiline_colno_mid_line():
    """Error in the middle of a non-first line must have the correct column."""
    # '{\n   "a": }'  — 'Expecting value' at the '}' on line 2, column 9
    doc = '{\n   "a": }'
    try:
        json.loads(doc)
    except json.JSONDecodeError as exc:
        # '}' is at index 10, line 2
        assert exc.lineno == 2, f"lineno: expected 2, got {exc.lineno}"
        assert exc.colno == 9, f"colno: expected 9, got {exc.colno}"
    else:
        raise AssertionError("Expected JSONDecodeError")


def test_first_line_colno_unchanged():
    """Column reporting on the first line should still be correct."""
    try:
        json.loads('[,]')
    except json.JSONDecodeError as exc:
        assert exc.lineno == 1
        assert exc.colno == 2
    else:
        raise AssertionError("Expected JSONDecodeError")


def test_linecol_consistency_across_lines():
    """For every line in a multi-line document, column 1 should be the first
    character after the newline, not the newline itself."""
    # Build a document where the error is at the very start of line 3.
    # 'true\nnull\nBAD' — 'Extra data' starting at 'n' (line 2 col 1)
    doc = 'true\nnull\nBAD'
    try:
        json.loads(doc)
    except json.JSONDecodeError as exc:
        # 'null' begins on line 2 col 1
        assert exc.lineno == 2
        assert exc.colno == 1, f"colno: expected 1, got {exc.colno}"
    else:
        raise AssertionError("Expected JSONDecodeError")


def test_error_message_column_matches_attribute():
    """The column number embedded in str(err) should agree with err.colno."""
    try:
        json.loads('{}\na\nb')
    except json.JSONDecodeError as exc:
        msg = str(exc)
        # Message format: '…: line L column C …'
        # Extract the first column value from the message
        import re
        m = re.search(r'line (\d+) column (\d+)', msg)
        assert m is not None, f"Could not parse error message: {msg}"
        msg_col = int(m.group(2))
        assert msg_col == exc.colno, (
            f"Message column {msg_col} != attribute colno {exc.colno}")
        assert exc.colno == 1, (
            f"colno should be 1 for first char on line 2, got {exc.colno}")
    else:
        raise AssertionError("Expected JSONDecodeError")
