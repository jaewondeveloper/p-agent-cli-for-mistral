from __future__ import annotations

from typing import Annotated, Optional

import typer

from p_agent import APP_NAME
from p_agent.agent import MistralAgent
from p_agent.config import (
    DEFAULT_MODEL,
    clear_saved_api_key,
    load_saved_api_key,
    resolve_api_key,
    resolve_workspace,
    save_api_key,
)
from p_agent.ui import (
    offer_save_api_key,
    prompt_api_key,
    read_user_message,
    setup_console,
    show_agent_reply,
    show_auth_success,
    show_help,
    show_home_warning,
    show_startup,
    show_status_bar,
    show_tips,
)

app = typer.Typer(
    name="p-agent-mistralcli",
    help=f"{APP_NAME} - Mistral AI 로컬 파일 에이전트",
    no_args_is_help=False,
    add_completion=False,
)
console = setup_console()


def _resolve_key(api_key: Optional[str], *, interactive: bool) -> str:
    if api_key:
        return api_key.strip()
    try:
        return resolve_api_key(None)
    except ValueError:
        if not interactive:
            console.print(
                "[red]Mistral API 키가 필요합니다.[/red] "
                "--api-key 옵션이나 MISTRAL_API_KEY 환경 변수를 사용하세요."
            )
            raise typer.Exit(code=1)
        key = prompt_api_key(console)
        if not load_saved_api_key():
            offer_save_api_key(console, key, save_api_key)
        return key


def _change_api_key(*, save: bool = True) -> str:
    clear_saved_api_key()
    key = prompt_api_key(console)
    if save:
        offer_save_api_key(console, key, save_api_key)
    show_auth_success(console)
    return key


def _tool_callback(name: str, args: dict, result: str) -> None:
    preview = result if len(result) <= 120 else result[:117] + "..."
    console.print(f"[dim]  도구[/dim] [cyan]{name}[/cyan] {args} -> {preview}")


def _create_agent(key: str, root, model: str) -> MistralAgent:
    return MistralAgent(
        api_key=key,
        workspace=root,
        model=model,
        on_tool_call=_tool_callback,
    )


def _run_interactive(
    *,
    api_key: Optional[str],
    workspace: Optional[str],
    model: str,
) -> None:
    show_startup(console)
    show_tips(console)

    root = resolve_workspace(workspace)
    show_home_warning(console, root)

    key = _resolve_key(api_key, interactive=True)
    agent = _create_agent(key, root, model)

    while True:
        show_status_bar(
            console,
            workspace=root,
            model=model,
            api_connected=True,
        )

        try:
            user_input = read_user_message(console)
        except (EOFError, KeyboardInterrupt):
            console.print("\n[dim]종료합니다.[/dim]")
            raise typer.Exit(code=0) from None

        if not user_input:
            continue

        lowered = user_input.lower()
        if lowered in {"exit", "quit", "q", "/exit", "/quit", "/q"}:
            console.print("[dim]종료합니다.[/dim]")
            raise typer.Exit(code=0)
        if lowered in {"/help", "/?", "help"}:
            show_help(console)
            continue
        if lowered == "/clear":
            show_startup(console, clear=True)
            show_tips(console)
            show_home_warning(console, root)
            continue
        if lowered == "/auth":
            key = _change_api_key(save=True)
            agent = _create_agent(key, root, model)
            continue

        try:
            with console.status("[bold green]생각하는 중...[/bold green]", spinner="dots"):
                reply = agent.run(user_input)
        except Exception as exc:
            console.print(f"[red]오류:[/red] {exc}")
            continue

        show_agent_reply(console, reply)


@app.callback(invoke_without_command=True)
def main(
    ctx: typer.Context,
    api_key: Annotated[
        Optional[str],
        typer.Option("--api-key", "-k", help="Mistral API 키"),
    ] = None,
    workspace: Annotated[
        Optional[str],
        typer.Option("--workspace", "-w", help="작업 디렉터리"),
    ] = None,
    model: Annotated[
        str,
        typer.Option("--model", "-m", help="Mistral 모델 ID (기본: ministral-8b-latest)"),
    ] = DEFAULT_MODEL,
) -> None:
    """대화형 터미널 UI를 실행합니다."""
    if ctx.invoked_subcommand is not None:
        return
    _run_interactive(api_key=api_key, workspace=workspace, model=model)


@app.command("run")
def run_once(
    prompt: Annotated[str, typer.Argument(help="에이전트에게 줄 작업")],
    api_key: Annotated[
        Optional[str],
        typer.Option("--api-key", "-k", help="Mistral API 키"),
    ] = None,
    workspace: Annotated[
        Optional[str],
        typer.Option("--workspace", "-w", help="작업 디렉터리"),
    ] = None,
    model: Annotated[
        str,
        typer.Option("--model", "-m", help="Mistral 모델 ID (기본: ministral-8b-latest)"),
    ] = DEFAULT_MODEL,
) -> None:
    """한 번만 실행합니다 (대화형 UI 없음)."""
    key = _resolve_key(api_key, interactive=False)
    root = resolve_workspace(workspace)
    agent = _create_agent(key, root, model)

    try:
        reply = agent.run(prompt)
    except Exception as exc:
        console.print(f"[red]오류:[/red] {exc}")
        raise typer.Exit(code=1) from exc

    show_agent_reply(console, reply)


if __name__ == "__main__":
    app()
