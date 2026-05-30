from __future__ import annotations

import fnmatch
import json
import os
from pathlib import Path
from typing import Any


class ToolError(Exception):
    pass


class FileTools:
    def __init__(
        self,
        workspace: Path | None = None,
        *,
        allowed_root: Path | None = None,
    ) -> None:
        self.allowed_root = (allowed_root or Path.home()).resolve()
        self.workspace = (workspace or Path.cwd()).resolve()

    def _resolve_path(self, file_path: str) -> Path:
        if not file_path or not file_path.strip():
            raise ToolError("경로가 비어 있습니다.")

        raw = file_path.strip().strip('"').strip("'")
        candidate = Path(os.path.expandvars(raw))
        if not candidate.is_absolute():
            candidate = self.workspace / candidate
        candidate = candidate.resolve()

        try:
            candidate.relative_to(self.allowed_root)
        except ValueError as exc:
            raise ToolError(
                f"홈 디렉터리 밖의 경로는 사용할 수 없습니다: {file_path!r}"
            ) from exc
        return candidate

    def _display_path(self, path: Path) -> str:
        for root in (self.workspace, self.allowed_root):
            try:
                return path.relative_to(root).as_posix()
            except ValueError:
                continue
        return str(path)

    def read_file(self, path: str) -> str:
        target = self._resolve_path(path)
        if not target.is_file():
            raise ToolError(f"파일을 찾을 수 없습니다: {path}")
        try:
            return target.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            raise ToolError(f"UTF-8 텍스트 파일이 아닙니다: {path}") from None

    def write_file(self, path: str, content: str) -> str:
        target = self._resolve_path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        return f"{self._display_path(target)} 에 {len(content)}자 저장했습니다."

    def edit_file(self, path: str, old_string: str, new_string: str) -> str:
        target = self._resolve_path(path)
        if not target.is_file():
            raise ToolError(f"파일을 찾을 수 없습니다: {path}")
        text = target.read_text(encoding="utf-8")
        count = text.count(old_string)
        if count == 0:
            raise ToolError(f"{path} 에 old_string 을 찾을 수 없습니다.")
        if count > 1:
            raise ToolError(
                f"{path} 에 old_string 이 {count}번 나타납니다. "
                "더 구체적인 문자열을 사용하세요."
            )
        updated = text.replace(old_string, new_string, 1)
        target.write_text(updated, encoding="utf-8")
        return f"{self._display_path(target)} 수정 완료"

    def list_directory(self, path: str = ".") -> str:
        target = self._resolve_path(path)
        if not target.is_dir():
            raise ToolError(f"디렉터리가 아닙니다: {path}")

        entries: list[str] = []
        for child in sorted(target.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower())):
            suffix = "/" if child.is_dir() else ""
            entries.append(f"{self._display_path(child)}{suffix}")

        if not entries:
            return "(비어 있는 디렉터리)"
        return "\n".join(entries)

    def glob_search(self, pattern: str, path: str = ".") -> str:
        root = self._resolve_path(path)
        if not root.is_dir():
            raise ToolError(f"디렉터리가 아닙니다: {path}")

        matches: list[str] = []
        for item in root.rglob("*"):
            rel = self._display_path(item)
            if fnmatch.fnmatch(rel, pattern) or fnmatch.fnmatch(item.name, pattern):
                matches.append(rel)

        if not matches:
            return f"패턴 {pattern!r} 와 일치하는 파일이 없습니다."
        return "\n".join(sorted(set(matches)))


TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read the full UTF-8 text content of a file on the user's computer.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": (
                            "Absolute path or path relative to the current directory. "
                            "Examples: C:/Users/me/project/README.md, p-agent/README.md"
                        ),
                    }
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Create or overwrite a file on the user's computer.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Absolute or relative file path.",
                    },
                    "content": {
                        "type": "string",
                        "description": "Full file content to write.",
                    },
                },
                "required": ["path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "edit_file",
            "description": (
                "Replace exactly one occurrence of old_string with new_string in a file."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "old_string": {"type": "string"},
                    "new_string": {"type": "string"},
                },
                "required": ["path", "old_string", "new_string"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_directory",
            "description": "List files and directories under a path.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Absolute or relative directory path. Defaults to current directory.",
                        "default": ".",
                    }
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "glob_search",
            "description": "Find files matching a glob pattern under a directory.",
            "parameters": {
                "type": "object",
                "properties": {
                    "pattern": {
                        "type": "string",
                        "description": "Glob pattern, e.g. '*.py' or 'src/**/*.ts'.",
                    },
                    "path": {
                        "type": "string",
                        "description": "Absolute or relative directory to search from.",
                        "default": ".",
                    },
                },
                "required": ["pattern"],
            },
        },
    },
]


def execute_tool(tools: FileTools, name: str, arguments: dict[str, Any]) -> str:
    handlers = {
        "read_file": tools.read_file,
        "write_file": tools.write_file,
        "edit_file": tools.edit_file,
        "list_directory": tools.list_directory,
        "glob_search": tools.glob_search,
    }
    handler = handlers.get(name)
    if handler is None:
        raise ToolError(f"Unknown tool: {name}")
    try:
        result = handler(**arguments)
        return result if isinstance(result, str) else json.dumps(result)
    except TypeError as exc:
        raise ToolError(f"Invalid arguments for {name}: {exc}") from exc
