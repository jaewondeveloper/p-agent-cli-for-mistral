from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable

from mistralai.client import Mistral

from p_agent.config import DEFAULT_MODEL
from p_agent.tools import FileTools, ToolError, TOOL_DEFINITIONS, execute_tool


SYSTEM_PROMPT = """You are p-agent for Mistral, a coding assistant with tools to read and modify files on the user's computer.
By jaewondeveloper

Current directory:
{workspace}

Accessible area: the user's home directory and all paths inside it.

Rules:
- Paths may be absolute (e.g. C:/Users/me/project/file.py) or relative to the current directory.
- The user does not need to cd into a project folder; use absolute paths when needed.
- Inspect files before editing when you are unsure of their contents.
- Prefer edit_file for small targeted changes; use write_file for new files or full rewrites.
- Explain briefly what you changed after completing the task.
- Respond in the same language the user uses.
"""


class MistralAgent:
    def __init__(
        self,
        api_key: str,
        workspace: Path,
        model: str = DEFAULT_MODEL,
        on_tool_call: Callable[[str, dict[str, Any], str], None] | None = None,
    ) -> None:
        self.client = Mistral(api_key=api_key)
        self.workspace = workspace
        self.model = model
        self.tools = FileTools(workspace)
        self.on_tool_call = on_tool_call
        self.messages: list[dict[str, Any]] = [
            {
                "role": "system",
                "content": SYSTEM_PROMPT.format(workspace=str(workspace)),
            }
        ]

    def run(self, user_message: str, max_turns: int = 30) -> str:
        self.messages.append({"role": "user", "content": user_message})

        for _ in range(max_turns):
            response = self.client.chat.complete(
                model=self.model,
                messages=self.messages,
                tools=TOOL_DEFINITIONS,
                tool_choice="auto",
            )

            choice = response.choices[0]
            assistant_message = choice.message
            payload = self._message_to_dict(assistant_message)
            self.messages.append(payload)

            tool_calls = getattr(assistant_message, "tool_calls", None) or []
            if not tool_calls:
                content = assistant_message.content
                if isinstance(content, list):
                    return "".join(
                        block.get("text", "") if isinstance(block, dict) else str(block)
                        for block in content
                    )
                return content or ""

            for tool_call in tool_calls:
                name = tool_call.function.name
                raw_args = tool_call.function.arguments or "{}"
                try:
                    args = json.loads(raw_args)
                except json.JSONDecodeError:
                    args = {}

                try:
                    result = execute_tool(self.tools, name, args)
                except ToolError as exc:
                    result = f"Error: {exc}"

                if self.on_tool_call:
                    self.on_tool_call(name, args, result)

                self.messages.append(
                    {
                        "role": "tool",
                        "name": name,
                        "content": result,
                        "tool_call_id": tool_call.id,
                    }
                )

        raise RuntimeError(f"Agent exceeded {max_turns} tool turns without finishing.")

    @staticmethod
    def _message_to_dict(message: Any) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "role": getattr(message, "role", "assistant"),
            "content": getattr(message, "content", "") or "",
        }
        tool_calls = getattr(message, "tool_calls", None)
        if tool_calls:
            payload["tool_calls"] = [
                {
                    "id": call.id,
                    "type": "function",
                    "function": {
                        "name": call.function.name,
                        "arguments": call.function.arguments,
                    },
                }
                for call in tool_calls
            ]
        return payload
