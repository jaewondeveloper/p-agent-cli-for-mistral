import pytest
from pathlib import Path

from p_agent.tools import FileTools, ToolError, execute_tool


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.py").write_text("print('hello')\n", encoding="utf-8")
    return tmp_path


def test_read_and_write(workspace: Path) -> None:
    tools = FileTools(workspace, allowed_root=workspace)
    content = tools.read_file("src/main.py")
    assert "hello" in content
    msg = tools.write_file("src/new.py", "x = 1\n")
    assert "new.py" in msg
    assert tools.read_file("src/new.py") == "x = 1\n"


def test_edit_file(workspace: Path) -> None:
    tools = FileTools(workspace, allowed_root=workspace)
    tools.edit_file("src/main.py", "hello", "world")
    assert "world" in tools.read_file("src/main.py")


def test_path_escape_blocked(workspace: Path) -> None:
    tools = FileTools(workspace, allowed_root=workspace)
    with pytest.raises(ToolError):
        tools.read_file("../outside.txt")


def test_execute_tool(workspace: Path) -> None:
    tools = FileTools(workspace, allowed_root=workspace)
    result = execute_tool(tools, "list_directory", {"path": "src"})
    assert "main.py" in result
