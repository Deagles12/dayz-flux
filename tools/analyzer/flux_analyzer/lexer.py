"""A forgiving lexer for Enforce Script (DayZ).

This is deliberately *not* a compiler front end. It produces a flat token stream
that keeps line/column information, because every rule the analyzer needs is
either a token pattern or a containment question ("is this token inside a loop?").
It is comment- and string-aware, so tokens inside `//`, `/* */` and `"..."` never
produce false positives.

Verified against the DayZ 1.30 script tree: 3,057 files, 443,318 lines.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable


@dataclass(frozen=True, slots=True)
class Token:
    kind: str  # ident | number | string | punct | directive
    text: str
    line: int
    col: int
    offset: int


@dataclass(slots=True)
class LexResult:
    tokens: list[Token] = field(default_factory=list)
    directives: list[Token] = field(default_factory=list)
    line_count: int = 1
    warnings: list[str] = field(default_factory=list)


_IDENT_START = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_")
_IDENT_BODY = _IDENT_START | set("0123456789")
_DIGITS = set("0123456789")

# Longest-first so that `>=` wins over `>`.
_PUNCT2 = (
    "==", "!=", "<=", ">=", "&&", "||", "++", "--", "+=", "-=", "*=", "/=",
    "%=", "&=", "|=", "^=", "::", "->",
)


def lex(source: str) -> LexResult:
    result = LexResult()
    tokens = result.tokens
    directives = result.directives

    i = 0
    n = len(source)
    line = 1
    col = 1
    line_start = True  # only whitespace seen so far on this line

    def emit(kind: str, text: str, start_offset: int, start_col: int) -> None:
        tokens.append(Token(kind, text, line, start_col, start_offset))

    while i < n:
        ch = source[i]

        if ch == "\n":
            i += 1
            line += 1
            col = 1
            line_start = True
            continue

        if ch in " \t\r\f\v":
            i += 1
            col += 1
            continue

        # Preprocessor directive: capture to end of line (they are line-based).
        if ch == "#" and line_start:
            start = i
            start_col = col
            while i < n and source[i] != "\n":
                i += 1
                col += 1
            text = source[start:i]
            directives.append(Token("directive", text, line, start_col, start))
            line_start = False
            continue

        line_start = False

        # Line comment.
        if ch == "/" and i + 1 < n and source[i + 1] == "/":
            while i < n and source[i] != "\n":
                i += 1
                col += 1
            continue

        # Block comment.
        if ch == "/" and i + 1 < n and source[i + 1] == "*":
            i += 2
            col += 2
            while i < n:
                if source[i] == "\n":
                    line += 1
                    col = 1
                    i += 1
                elif source[i] == "*" and i + 1 < n and source[i + 1] == "/":
                    i += 2
                    col += 2
                    break
                else:
                    i += 1
                    col += 1
            else:
                result.warnings.append(f"unterminated block comment near line {line}")
            continue

        # String literal (double or single quoted). Newlines are tolerated and
        # counted so line numbers stay correct even for malformed sources.
        if ch in "\"'":
            quote = ch
            start = i
            start_col = col
            i += 1
            col += 1
            escaped = False
            closed = False
            while i < n:
                c = source[i]
                if c == "\n":
                    line += 1
                    col = 1
                    i += 1
                    escaped = False
                    continue
                if escaped:
                    escaped = False
                    i += 1
                    col += 1
                    continue
                if c == "\\":
                    escaped = True
                    i += 1
                    col += 1
                    continue
                if c == quote:
                    i += 1
                    col += 1
                    closed = True
                    break
                i += 1
                col += 1
            if not closed:
                result.warnings.append(f"unterminated string near line {line}")
            emit("string", source[start:i], start_col + 0, start_col)
            continue

        # Identifier / keyword.
        if ch in _IDENT_START:
            start = i
            start_col = col
            while i < n and source[i] in _IDENT_BODY:
                i += 1
                col += 1
            emit("ident", source[start:i], start, start_col)
            continue

        # Number (int, hex, float, scientific-ish).
        if ch in _DIGITS or (ch == "." and i + 1 < n and source[i + 1] in _DIGITS):
            start = i
            start_col = col
            if ch == "0" and i + 1 < n and source[i + 1] in "xX":
                i += 2
                col += 2
                while i < n and (source[i] in "0123456789abcdefABCDEF"):
                    i += 1
                    col += 1
            else:
                while i < n and (source[i] in _DIGITS or source[i] == "."):
                    i += 1
                    col += 1
                if i < n and source[i] in "eE":
                    i += 1
                    col += 1
                    if i < n and source[i] in "+-":
                        i += 1
                        col += 1
                    while i < n and source[i] in _DIGITS:
                        i += 1
                        col += 1
            emit("number", source[start:i], start, start_col)
            continue

        # Punctuation: two-char operators first.
        matched = False
        if i + 1 < n:
            pair = source[i : i + 2]
            if pair in _PUNCT2:
                emit("punct", pair, i, col)
                i += 2
                col += 2
                matched = True
        if matched:
            continue

        emit("punct", ch, i, col)
        i += 1
        col += 1

    result.line_count = line
    return result


# Keywords that can never be a method name or a return type alone.
CONTROL_KEYWORDS = frozenset(
    {"if", "else", "for", "while", "foreach", "switch", "case", "default",
     "do", "try", "catch", "return", "break", "continue", "new", "delete",
     "class", "enum", "typedef", "extends", "modded", "proto", "native",
     "static", "override", "private", "protected", "public", "ref", "autoptr",
     "out", "inout", "notnull", "const", "volatile", "super", "this", "null"}
)
