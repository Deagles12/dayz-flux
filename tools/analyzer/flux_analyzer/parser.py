"""Structural model of an Enforce Script file.

Builds a brace tree from the token stream. Every block records the token range
and line range it covers, so a rule can ask "is this token inside a loop?" or
"what class/method owns this line?" without a second parse.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Iterator, Optional

from .lexer import CONTROL_KEYWORDS, Token

LOOP_KEYWORDS = frozenset({"for", "while", "foreach", "do"})
BRANCH_KEYWORDS = frozenset({"if", "else", "switch", "try", "catch"})
MODIFIERS = frozenset(
    {"override", "static", "proto", "native", "private", "protected", "public",
     "autoptr", "ref", "notnull", "const", "volatile"}
)

FRAME_METHOD_NAMES = frozenset(
    {"OnUpdate", "EOnFrame", "OnFrame", "OnTick", "Update", "Tick", "TickScheduler",
     "UpdateHologram", "UpdateInterval", "OnRPC", "OnEvent"}
)


@dataclass(slots=True)
class Block:
    kind: str  # root | class | method | loop | branch | try | plain
    name: str = ""
    base: str = ""
    return_type: str = ""
    modifiers: tuple[str, ...] = ()
    start_line: int = 0
    end_line: int = 0
    start_token: int = 0
    end_token: int = 0
    parent: Optional["Block"] = None
    children: list["Block"] = field(default_factory=list)

    def walk(self) -> Iterator["Block"]:
        yield self
        for child in self.children:
            yield from child.walk()

    def descendants(self, kind: Optional[str] = None) -> Iterator["Block"]:
        for node in self.walk():
            if node is self:
                continue
            if kind is None or node.kind == kind:
                yield node

    def nearest(self, kind: str) -> Optional["Block"]:
        node = self
        while node is not None:
            if node.parent is not None and node.parent.kind == kind:
                return node.parent
            node = node.parent
        return None


@dataclass(slots=True)
class ClassInfo:
    name: str
    base: str
    line: int
    is_modded: bool
    block: Block
    methods: list["MethodInfo"] = field(default_factory=list)
    static_containers: list[str] = field(default_factory=list)


@dataclass(slots=True)
class MethodInfo:
    name: str
    return_type: str
    modifiers: tuple[str, ...]
    line: int
    end_line: int
    block: Block
    class_name: str = ""

    @property
    def is_frame_path(self) -> bool:
        return self.name in FRAME_METHOD_NAMES


@dataclass(slots=True)
class ParsedFile:
    path: str
    rel_path: str
    tokens: list[Token]
    directives: list[Token]
    root: Block
    classes: list[ClassInfo]
    methods: list[MethodInfo]
    line_count: int
    warnings: list[str]
    lines: list[str]
    side: str = "unknown"  # client | server | both | unknown
    module: str = ""       # 1_core .. 5_mission

    def siblings_of(self, block: Block) -> list[Block]:
        if block.parent is None:
            return []
        return block.parent.children


def _classify(header: list[Token]) -> tuple[str, str, str, str, tuple[str, ...]]:
    """Return (kind, name, base, return_type, modifiers) for a `{` header."""
    if not header:
        return ("plain", "", "", "", ())

    texts = [t.text for t in header]
    words = [t.text for t in header if t.kind == "ident"]

    # class / modded class
    if "class" in texts:
        ci = texts.index("class")
        mods: list[str] = []
        j = ci - 1
        while j >= 0 and header[j].text in ("modded", "autoptr", "ref"):
            mods.append(header[j].text)
            j -= 1
        name = ""
        for k in range(ci + 1, len(header)):
            if header[k].kind == "ident":
                name = header[k].text
                break
        base = ""
        for k in range(ci + 1, len(header)):
            if header[k].text in ("extends", ":"):
                for m in range(k + 1, len(header)):
                    if header[m].kind == "ident":
                        base = header[m].text
                        break
                break
        return ("class", name, base, "", tuple(mods))

    first = words[0] if words else ""
    if first in LOOP_KEYWORDS:
        return ("loop", first, "", "", ())
    if first in BRANCH_KEYWORDS:
        return ("branch", first, "", "", ())

    # Method: header ends with ")" and has `name(` before it, with a return type
    # token before the name and no top-level assignment.
    if header[-1].text == ")":
        depth = 0
        open_index = -1
        for idx in range(len(header) - 1, -1, -1):
            if header[idx].text == ")":
                depth += 1
            elif header[idx].text == "(":
                depth -= 1
                if depth == 0:
                    open_index = idx
                    break
        if open_index > 0:
            name_tok = header[open_index - 1]
            if name_tok.kind == "ident" and name_tok.text not in CONTROL_KEYWORDS:
                before = header[: open_index - 1]
                top_level_bad = False
                for tok in before:
                    if tok.text in ("=", ","):
                        top_level_bad = True
                        break
                if before and not top_level_bad and not any(
                    t.text in CONTROL_KEYWORDS - {"static", "override", "proto",
                                                  "native", "private", "protected",
                                                  "public", "autoptr", "ref",
                                                  "notnull", "const", "volatile"}
                    for t in before
                ):
                    mods = tuple(t.text for t in before if t.text in MODIFIERS)
                    ret_tokens = [t.text for t in before if t.text not in MODIFIERS]
                    return_type = "".join(ret_tokens)
                    return ("method", name_tok.text, "", return_type, mods)

    return ("plain", "", "", "", ())


def parse(path: str, rel_path: str, source: str, tokens: list[Token], directives: list[Token],
          line_count: int, warnings: list[str]) -> ParsedFile:
    root = Block("root", start_line=1, end_line=line_count)
    stack: list[Block] = [root]
    header: list[Token] = []
    paren_depth = 0

    for index, token in enumerate(tokens):
        text = token.text
        if token.kind == "directive":
            # Directives can split a declaration; they must not become a header.
            header = []
            continue

        if text == "(":
            paren_depth += 1
        elif text == ")":
            paren_depth = max(0, paren_depth - 1)

        if text == "{" and paren_depth == 0:
            kind, name, base, ret, mods = _classify(header)
            node = Block(
                kind=kind,
                name=name,
                base=base,
                return_type=ret,
                modifiers=mods,
                start_line=header[0].line if header else token.line,
                start_token=index,
                parent=stack[-1],
            )
            stack[-1].children.append(node)
            stack.append(node)
            header = []
        elif text == "}" and paren_depth == 0:
            if len(stack) > 1:
                node = stack.pop()
                node.end_line = token.line
                node.end_token = index
            header = []
        elif text == ";" and paren_depth == 0:
            header = []
        else:
            header.append(token)

    # Close anything left open by malformed input.
    while len(stack) > 1:
        node = stack.pop()
        node.end_line = line_count
        node.end_token = len(tokens) - 1

    classes: list[ClassInfo] = []
    methods: list[MethodInfo] = []

    for block in root.walk():
        if block.kind == "class":
            parent_class = None
            p = block.parent
            while p is not None:
                if p.kind == "class":
                    parent_class = p
                    break
                p = p.parent
            info = ClassInfo(
                name=block.name,
                base=block.base,
                line=block.start_line,
                is_modded="modded" in block.modifiers,
                block=block,
            )
            classes.append(info)

        elif block.kind == "method":
            # Owning class is the nearest ancestor of kind class.
            owner = ""
            p = block.parent
            while p is not None:
                if p.kind == "class":
                    owner = p.name
                    break
                p = p.parent
            mi = MethodInfo(
                name=block.name,
                return_type=block.return_type,
                modifiers=block.modifiers,
                line=block.start_line,
                end_line=block.end_line,
                block=block,
                class_name=owner,
            )
            methods.append(mi)

    # Attach methods to classes and collect static container fields.
    class_by_name = {c.name: c for c in classes}
    for mi in methods:
        owner = class_by_name.get(mi.class_name)
        if owner is not None:
            owner.methods.append(mi)

    lines = source.splitlines()
    return ParsedFile(
        path=path,
        rel_path=rel_path,
        tokens=tokens,
        directives=directives,
        root=root,
        classes=classes,
        methods=methods,
        line_count=line_count,
        warnings=warnings,
        lines=lines,
    )


def enclosing_loops(method: MethodInfo, line: int) -> list[Block]:
    """Loops of `method` that contain `line`, outermost first."""
    loops = [b for b in method.block.descendants("loop") if b.start_line <= line <= b.end_line]
    loops.sort(key=lambda b: b.start_line)
    return loops


def innermost_loop(method: MethodInfo, line: int) -> Optional[Block]:
    loops = enclosing_loops(method, line)
    return loops[-1] if loops else None


def token_slice(parsed: ParsedFile, block: Block) -> list[Token]:
    return parsed.tokens[block.start_token : block.end_token + 1]
