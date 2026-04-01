#!/usr/bin/env python3
"""Minimal YAML subset loader/dumper for coding-agent-sync."""

from __future__ import annotations

import json


class YamlError(ValueError):
    """Raised when the YAML subset cannot be parsed."""


def _strip_inline_comment(text: str) -> str:
    in_single = False
    in_double = False
    escaped = False
    for index, char in enumerate(text):
        if escaped:
            escaped = False
            continue
        if char == "\\" and in_double:
            escaped = True
            continue
        if char == "'" and not in_double:
            in_single = not in_single
            continue
        if char == '"' and not in_single:
            in_double = not in_double
            continue
        if char == "#" and not in_single and not in_double:
            if index == 0 or text[index - 1].isspace():
                return text[:index].rstrip()
    return text.rstrip()


def _line_indent(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def _split_mapping(text: str) -> tuple[str, str]:
    in_single = False
    in_double = False
    escaped = False
    for index, char in enumerate(text):
        if escaped:
            escaped = False
            continue
        if char == "\\" and in_double:
            escaped = True
            continue
        if char == "'" and not in_double:
            in_single = not in_single
            continue
        if char == '"' and not in_single:
            in_double = not in_double
            continue
        if char == ":" and not in_single and not in_double:
            key = text[:index].strip()
            value = text[index + 1 :].strip()
            if not key:
                raise YamlError(f"Missing key in mapping line: {text!r}")
            return key, value
    raise YamlError(f"Expected mapping entry, got: {text!r}")


def _parse_scalar(text: str):
    if text == "":
        return ""
    if text in {"[]", "{}"}:
        return json.loads(text)
    if text in {"true", "True"}:
        return True
    if text in {"false", "False"}:
        return False
    if text in {"null", "Null", "~"}:
        return None
    if text.startswith('"') or text.startswith("'"):
        return json.loads(text) if text.startswith('"') else text[1:-1]
    if text.isdigit() or (text.startswith("-") and text[1:].isdigit()):
        return int(text)
    return text


class _Parser:
    def __init__(self, text: str):
        self.lines = text.splitlines()
        self.index = 0

    def parse(self):
        self._skip_empty()
        if self.index >= len(self.lines):
            return {}
        value = self._parse_node(0)
        self._skip_empty()
        if self.index != len(self.lines):
            raise YamlError(f"Unexpected trailing content at line {self.index + 1}")
        return value

    def _skip_empty(self):
        while self.index < len(self.lines):
            raw = self.lines[self.index]
            stripped = raw.strip()
            if stripped == "" or stripped.startswith("#"):
                self.index += 1
                continue
            if _strip_inline_comment(raw.lstrip(" ")).strip() == "":
                self.index += 1
                continue
            break

    def _peek(self):
        self._skip_empty()
        if self.index >= len(self.lines):
            return None
        raw = self.lines[self.index]
        indent = _line_indent(raw)
        stripped = _strip_inline_comment(raw[indent:].rstrip())
        return indent, stripped, raw

    def _parse_node(self, indent: int):
        peeked = self._peek()
        if peeked is None:
            return {}
        line_indent, stripped, _ = peeked
        if line_indent < indent:
            raise YamlError(f"Unexpected dedent at line {self.index + 1}")
        if line_indent > indent:
            raise YamlError(f"Unexpected indentation at line {self.index + 1}")
        if stripped.startswith("-"):
            return self._parse_sequence(indent)
        return self._parse_mapping(indent)

    def _parse_mapping(self, indent: int):
        result = {}
        while True:
            peeked = self._peek()
            if peeked is None:
                break
            line_indent, stripped, _ = peeked
            if line_indent < indent:
                break
            if line_indent > indent:
                raise YamlError(f"Unexpected indentation at line {self.index + 1}")
            if stripped.startswith("-"):
                break
            key, value_text = _split_mapping(stripped)
            self.index += 1
            if value_text == "|":
                result[key] = self._parse_block_scalar(indent)
                continue
            if value_text == "":
                peeked_child = self._peek()
                if peeked_child is not None and peeked_child[0] > indent:
                    result[key] = self._parse_node(indent + 2)
                else:
                    result[key] = {}
                continue
            result[key] = _parse_scalar(value_text)
        return result

    def _parse_sequence(self, indent: int):
        items = []
        while True:
            peeked = self._peek()
            if peeked is None:
                break
            line_indent, stripped, _ = peeked
            if line_indent < indent:
                break
            if line_indent != indent or not stripped.startswith("-"):
                raise YamlError(f"Unexpected sequence indentation at line {self.index + 1}")
            after = stripped[1:].lstrip()
            self.index += 1
            if after == "|":
                items.append(self._parse_block_scalar(indent))
                continue
            if after == "":
                peeked_child = self._peek()
                if peeked_child is not None and peeked_child[0] > indent:
                    items.append(self._parse_node(indent + 2))
                else:
                    items.append("")
                continue
            if ":" in after:
                key, value_text = _split_mapping(after)
                item = {}
                if value_text == "|":
                    item[key] = self._parse_block_scalar(indent)
                elif value_text == "":
                    peeked_child = self._peek()
                    if peeked_child is not None and peeked_child[0] > indent:
                        item[key] = self._parse_node(indent + 2)
                    else:
                        item[key] = {}
                else:
                    item[key] = _parse_scalar(value_text)
                while True:
                    continuation = self._peek()
                    if continuation is None:
                        break
                    cont_indent, cont_stripped, _ = continuation
                    if cont_indent < indent + 2:
                        break
                    if cont_indent > indent + 2:
                        raise YamlError(
                            f"Unexpected indentation in sequence mapping at line {self.index + 1}"
                        )
                    if cont_stripped.startswith("-"):
                        break
                    cont_key, cont_value_text = _split_mapping(cont_stripped)
                    self.index += 1
                    if cont_value_text == "|":
                        item[cont_key] = self._parse_block_scalar(indent + 2)
                    elif cont_value_text == "":
                        child = self._peek()
                        if child is not None and child[0] > cont_indent:
                            item[cont_key] = self._parse_node(cont_indent + 2)
                        else:
                            item[cont_key] = {}
                    else:
                        item[cont_key] = _parse_scalar(cont_value_text)
                items.append(item)
                continue
            items.append(_parse_scalar(after))
        return items

    def _parse_block_scalar(self, parent_indent: int) -> str:
        block_lines = []
        block_indent = None
        while self.index < len(self.lines):
            raw = self.lines[self.index]
            if raw.strip() == "":
                block_lines.append("")
                self.index += 1
                continue
            indent = _line_indent(raw)
            if indent <= parent_indent:
                break
            if block_indent is None:
                block_indent = indent
            block_lines.append(raw[block_indent:])
            self.index += 1
        return "\n".join(block_lines).rstrip("\n")


def load_yaml(text: str):
    """Parse a limited YAML subset into Python types."""
    parser = _Parser(text)
    return parser.parse()


def _dump_scalar(value) -> str:
    if value is True:
        return "true"
    if value is False:
        return "false"
    if value is None:
        return "null"
    if isinstance(value, int):
        return str(value)
    return json.dumps(str(value), ensure_ascii=True)


def dump_yaml(value, indent: int = 0) -> str:
    """Render Python types into the supported YAML subset."""
    prefix = " " * indent
    if isinstance(value, dict):
        lines = []
        for key, item in value.items():
            if isinstance(item, dict) and not item:
                lines.append(f"{prefix}{key}: {{}}")
            elif isinstance(item, list) and not item:
                lines.append(f"{prefix}{key}: []")
            elif isinstance(item, (dict, list)):
                lines.append(f"{prefix}{key}:")
                nested = dump_yaml(item, indent + 2)
                if nested:
                    lines.append(nested)
            elif isinstance(item, str) and "\n" in item:
                lines.append(f"{prefix}{key}: |")
                for block_line in item.splitlines():
                    lines.append(f"{prefix}  {block_line}")
            else:
                lines.append(f"{prefix}{key}: {_dump_scalar(item)}")
        return "\n".join(lines)
    if isinstance(value, list):
        if not value:
            return f"{prefix}[]"
        lines = []
        for item in value:
            if isinstance(item, dict) and not item:
                lines.append(f"{prefix}- {{}}")
            elif isinstance(item, list) and not item:
                lines.append(f"{prefix}- []")
            elif isinstance(item, (dict, list)):
                lines.append(f"{prefix}-")
                nested = dump_yaml(item, indent + 2)
                if nested:
                    lines.append(nested)
            elif isinstance(item, str) and "\n" in item:
                lines.append(f"{prefix}- |")
                for block_line in item.splitlines():
                    lines.append(f"{prefix}  {block_line}")
            else:
                lines.append(f"{prefix}- {_dump_scalar(item)}")
        return "\n".join(lines)
    if isinstance(value, str) and "\n" in value:
        return "\n".join(f"{prefix}{line}" for line in value.splitlines())
    return f"{prefix}{_dump_scalar(value)}"
