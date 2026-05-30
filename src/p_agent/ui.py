from __future__ import annotations

import os
import sys
from pathlib import Path

from rich.align import Align
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.prompt import Confirm
from rich.text import Text

from p_agent import APP_NAME, AUTHOR

LOGO = r"""
 __  __ ___ _____ _____ _      _    ____ _____
|  \/  |_ _|_   _|_   _| |    / \  / ___|_   _|
| |\/| || |  | |   | | | |   / _ \ \___ \ | |
| |  | || |  | |   | | | |  / ___ \ ___) || |
|_|  |_|___| |_|   |_| |_| /_/   \_\____/ |_|
"""

TIPS = [
    "질문하거나, 파일을 수정하거나, 작업을 요청하세요.",
    "절대 경로(C:\\Users\\...\\file.py) 또는 상대 경로로 파일을 지정할 수 있습니다.",
    "프로젝트 폴더로 이동하지 않아도 홈 디렉터리 안의 파일을 편집할 수 있습니다.",
    "도움말은 /help, API 키 변경은 /auth 를 입력하세요.",
]


def setup_console() -> Console:
    if sys.platform == "win32":
        try:
            sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
            sys.stderr.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        except Exception:
            pass
    return Console(highlight=False)


def _box_width(console: Console) -> int:
    return max(48, min(console.width - 2, 88))


def _draw_input_box(console: Console, placeholder: str) -> str:
    width = _box_width(console)
    top = "╭" + "─" * (width - 2) + "╮"
    bottom = "╰" + "─" * (width - 2) + "╯"

    console.print(f"[bright_blue]{top}[/bright_blue]")
    console.print(
        f"[bright_blue]│[/bright_blue] [dim]> {placeholder}[/dim]"
    )
    user_input = console.input(
        f"[bright_blue]│[/bright_blue] [bold cyan]>[/bold cyan] "
    ).strip()
    console.print(f"[bright_blue]│[/bright_blue]")
    console.print(f"[bright_blue]{bottom}[/bright_blue]")
    console.print()
    console.print()
    return user_input


def show_startup(console: Console, *, clear: bool = True) -> None:
    if clear:
        console.clear()

    logo = Text(LOGO.strip("\n"), style="bold bright_blue")
    console.print(Align.center(logo), justify="center")
    console.print(
        Align.center(Text(APP_NAME, style="bold white")),
        justify="center",
    )
    console.print(
        Align.center(Text(AUTHOR, style="italic bright_magenta")),
        justify="center",
    )
    console.print()


def show_tips(console: Console) -> None:
    lines = "\n".join(f"  {index}. {tip}" for index, tip in enumerate(TIPS, start=1))
    console.print(
        Panel(
            f"[bold]시작하기[/bold]\n{lines}",
            border_style="dim",
            padding=(1, 2),
        )
    )


def show_home_warning(console: Console, workspace: Path) -> None:
    console.print(
        Panel(
            f"현재 위치: [cyan]{workspace}[/cyan]\n"
            "홈 디렉터리([cyan]~[/cyan]) 안의 파일은 절대 경로로 편집할 수 있습니다.\n"
            "프로젝트 폴더로 이동하지 않아도 됩니다.",
            border_style="dim",
            padding=(0, 2),
        )
    )


def show_auth_notice(console: Console, *, has_key: bool) -> None:
    if has_key:
        console.print(
            Panel(
                "[green]API 키가 연결되었습니다.[/green]\n"
                "[dim]/auth 로 키를 다시 입력할 수 있습니다.[/dim]",
                border_style="green",
                padding=(0, 2),
            )
        )
        return

    console.print(
        Panel(
            "[bold]Mistral API 키가 필요합니다[/bold]\n\n"
            "[link=https://console.mistral.ai/]console.mistral.ai[/link] 에서 키를 발급받으세요.\n"
            "입력한 키는 화면에 표시됩니다. 붙여넣기 후 Enter 를 누르세요.",
            title="인증",
            border_style="bright_yellow",
            padding=(1, 2),
        )
    )


def prompt_api_key(console: Console) -> str:
    show_auth_notice(console, has_key=False)
    console.print()
    key = _draw_input_box(console, "Mistral API 키를 입력하세요")
    if not key:
        console.print("[red]API 키는 비워둘 수 없습니다.[/red]")
        raise SystemExit(1)
    return key


def offer_save_api_key(console: Console, key: str, save_fn) -> None:
    if Confirm.ask(
        "[bold]다음 실행을 위해 API 키를 저장할까요?[/bold]",
        default=True,
        console=console,
    ):
        save_fn(key)
        console.print(
            f"[green]저장했습니다.[/green] [dim]({Path.home() / '.p-agent-mistral' / 'credentials.json'})[/dim]"
        )
    console.print()


def show_status_bar(
    console: Console,
    *,
    workspace: Path,
    model: str,
    api_connected: bool,
) -> None:
    home = Path.home()
    try:
        display_path = workspace.relative_to(home)
        path_text = "~/" + display_path.as_posix()
    except ValueError:
        path_text = str(workspace)

    auth_text = "API 연결됨" if api_connected else "API 미연결"
    auth_style = "green" if api_connected else "red"

    bar = Text()
    bar.append(path_text, style="cyan")
    bar.append("  |  ", style="dim")
    bar.append(auth_text, style=auth_style)
    bar.append("  |  ", style="dim")
    bar.append(model, style="bright_magenta")
    console.print(bar)


def read_user_message(console: Console) -> str:
    console.print()
    return _draw_input_box(console, "메시지를 입력하거나 @경로/파일 을 입력하세요")


def show_agent_reply(console: Console, reply: str) -> None:
    console.print()
    console.print(Markdown(reply))
    console.print()


def show_help(console: Console) -> None:
    console.print(
        Panel(
            "[bold]명령어[/bold]\n"
            "  /help, /?      도움말\n"
            "  /auth          Mistral API 키 다시 입력\n"
            "  /exit, /quit   종료\n"
            "  /clear         화면 초기화\n\n"
            "[bold]사용 예[/bold]\n"
            "  README에 설치 방법 추가해줘\n"
            "  C:\\Users\\me\\p-agent\\README.md 파일 설명해줘",
            title="도움말",
            border_style="cyan",
            padding=(1, 2),
        )
    )


def show_auth_success(console: Console) -> None:
    console.print(
        Panel(
            "[green]API 키가 업데이트되었습니다.[/green]",
            border_style="green",
            padding=(0, 2),
        )
    )
