"""Error classes used by simplejson
"""
__all__ = [
    'JSONDecodeError',
    'ERROR_SYNTAX', 'ERROR_VALUE', 'ERROR_STRUCTURE',
    'ERROR_EOF', 'ERROR_ENCODING',
]


# Error category codes for programmatic error handling.
# These allow callers to classify decode errors without parsing
# the human-readable message string.
ERROR_SYNTAX = 'syntax'
ERROR_VALUE = 'value'
ERROR_STRUCTURE = 'structure'
ERROR_EOF = 'eof'
ERROR_ENCODING = 'encoding'

# Maps message prefixes to error category codes. Checked in order,
# longest-prefix-first, so more specific prefixes win.
_ERROR_CODE_MAP = [
    ('Unterminated string', ERROR_EOF),
    ('Expecting value', ERROR_VALUE),
    ('Expecting property name', ERROR_STRUCTURE),
    ("Expecting ':'", ERROR_STRUCTURE),
    ("Expecting ','", ERROR_STRUCTURE),
    ("Expecting '}'", ERROR_STRUCTURE),
    ("Expecting ']'", ERROR_STRUCTURE),
    ('Extra data', ERROR_STRUCTURE),
    ('Invalid control character', ERROR_SYNTAX),
    ('Invalid \\uXXXX', ERROR_SYNTAX),
    ('Invalid \\X', ERROR_SYNTAX),
    ('Invalid \\', ERROR_SYNTAX),
]


def linecol(doc, pos, tab_size=1):
    """Compute the line number and column for a position in a document.

    *tab_size* controls how tab characters are counted for column
    calculation.  When set to a value greater than 1 (e.g. 4 or 8),
    tabs advance the column to the next multiple of *tab_size*, matching
    the display in most editors.  The default of 1 counts each tab as a
    single character, preserving backward compatibility.
    """
    lineno = doc.count('\n', 0, pos) + 1
    if lineno == 1:
        line_start = 0
    else:
        line_start = doc.rindex('\n', 0, pos) + 1
    if tab_size > 1:
        # Count columns with tab expansion
        col = 0
        for ch in doc[line_start:pos]:
            if ch == '\t':
                col = (col // tab_size + 1) * tab_size
            else:
                col += 1
        colno = col + 1
    else:
        colno = pos - line_start + 1
    return lineno, colno


def errmsg(msg, doc, pos, end=None, tab_size=1):
    lineno, colno = linecol(doc, pos, tab_size=tab_size)
    msg = msg.replace('%r', repr(doc[pos:pos + 1]))
    if end is None:
        fmt = '%s: line %d column %d (char %d)'
        return fmt % (msg, lineno, colno, pos)
    endlineno, endcolno = linecol(doc, end, tab_size=tab_size)
    fmt = '%s: line %d column %d - line %d column %d (char %d - %d)'
    return fmt % (msg, lineno, colno, endlineno, endcolno, pos, end)


class JSONDecodeError(ValueError):
    """Subclass of ValueError with the following additional properties:

    msg: The unformatted error message
    doc: The JSON document being parsed
    pos: The start index of doc where parsing failed
    end: The end index of doc where parsing failed (may be None)
    lineno: The line corresponding to pos
    colno: The column corresponding to pos
    endlineno: The line corresponding to end (may be None)
    endcolno: The column corresponding to end (may be None)

    """
    # Note that this exception is used from _speedups
    def __init__(self, msg, doc, pos, end=None, tab_size=1):
        ValueError.__init__(self, errmsg(msg, doc, pos, end=end,
                                         tab_size=tab_size))
        self.msg = msg
        self.doc = doc
        self.pos = pos
        self.end = end
        self.tab_size = tab_size
        self.lineno, self.colno = linecol(doc, pos, tab_size=tab_size)
        if end is not None:
            self.endlineno, self.endcolno = linecol(doc, end,
                                                    tab_size=tab_size)
        else:
            self.endlineno, self.endcolno = None, None

    def snippet(self, context_chars=40, marker_char='^'):
        """Return a text snippet showing the error location in the document.

        The snippet includes surrounding context and a marker pointing to
        the exact error position. If an end position is set, the marker
        spans the entire error region.

        *context_chars* controls how many characters of context to show
        before and after the error position.

        *marker_char* is the character used to mark the error location.
        """
        if not self.doc:
            return ''
        # Find the line containing the error
        line_start = self.doc.rfind('\n', 0, self.pos) + 1
        line_end = self.doc.find('\n', self.pos)
        if line_end == -1:
            line_end = len(self.doc)
        line = self.doc[line_start:line_end]
        col_offset = self.pos - line_start

        # Truncate long lines around the error position
        if len(line) > context_chars * 2:
            trim_start = max(0, col_offset - context_chars)
            trim_end = min(len(line), col_offset + context_chars)
            prefix = '...' if trim_start > 0 else ''
            suffix = '...' if trim_end < len(line) else ''
            line = prefix + line[trim_start:trim_end] + suffix
            col_offset = col_offset - trim_start + len(prefix)

        # Build the marker line
        if self.end is not None and self.end > self.pos:
            marker_len = min(self.end - self.pos, len(line) - col_offset)
            marker_len = max(marker_len, 1)
        else:
            marker_len = 1
        marker_line = ' ' * col_offset + marker_char * marker_len

        return line + '\n' + marker_line

    @property
    def error_code(self):
        """Return the error category code for this error.

        Returns one of the module-level error category constants:
        ERROR_SYNTAX, ERROR_VALUE, ERROR_STRUCTURE, ERROR_EOF,
        or ERROR_ENCODING.

        The category is determined by matching the error message against
        known prefixes. If no specific category matches, ERROR_SYNTAX
        is returned as a default.
        """
        for prefix, code in _ERROR_CODE_MAP:
            if self.msg.startswith(prefix):
                return code
        return ERROR_SYNTAX

    def __reduce__(self):
        return self.__class__, (self.msg, self.doc, self.pos, self.end)
