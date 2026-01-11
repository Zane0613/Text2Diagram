#!/usr/bin/env python3
"""Helpers to call the TypeScript renderer and expose it as a LangGraph tool."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional
import argparse
import sys

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field, model_validator

SnapshotDict = Dict[str, Any]


def _resolve_script_path(script_path: str, working_dir: Optional[str]) -> Path:
    base_dir = Path(working_dir).resolve() if working_dir else Path(__file__).resolve().parent
    candidate = Path(script_path)
    if not candidate.is_absolute():
        candidate = (base_dir / candidate).resolve()
    if not candidate.exists():
        raise FileNotFoundError(f"render-snapshot script not found at: {candidate}")
    print(candidate)
    return candidate


def render_snapshot_via_cli(
    snapshot: Optional[SnapshotDict] = None,
    snapshot_path: Optional[str] = None,
    output_path: str = "snapshot.png",
    *,
    script_path: str = "utils/scripts/render-snapshot.ts",
    runner: Optional[List[str]] = None,
    url: Optional[str] = None,
    viewport_width: Optional[int] = None,
    viewport_height: Optional[int] = None,
    timeout_ms: Optional[int] = None,
    margin: Optional[int] = None,
    working_dir: Optional[str] = None,
    ensure_ascii: bool = False,
    capture_output: bool = False,
) -> Dict[str, str]:
    """Call the Node renderer CLI to turn a Tldraw snapshot into a PNG."""
    if snapshot is None and snapshot_path is None:
        raise ValueError("Either 'snapshot' or 'snapshot_path' must be provided.")

    if snapshot is None and snapshot_path:
        file_path = Path(snapshot_path)
        if not file_path.exists():
            raise FileNotFoundError(f"Snapshot JSON file not found: {file_path}")
        snapshot = json.loads(file_path.read_text(encoding="utf-8"))

    if "document" not in (snapshot or {}):
        raise ValueError("Snapshot dictionary must include a top-level 'document' key.")

    script = _resolve_script_path(script_path, working_dir)
    workdir = Path(working_dir).resolve() if working_dir else script.parent.parent

    output_file = Path(output_path)
    if not output_file.is_absolute():
        output_file = workdir / output_file
    output_file.parent.mkdir(parents=True, exist_ok=True)

    cmd = (runner or ["npx", "tsx"]) + [
        str(script),
        "--snapshot",
        "-",
        "--output",
        str(output_file),
    ]

    if url:
        cmd.extend(["--url", url])
    if viewport_width:
        cmd.extend(["--width", str(int(viewport_width))])
    if viewport_height:
        cmd.extend(["--height", str(int(viewport_height))])
    if timeout_ms:
        cmd.extend(["--timeout", str(int(timeout_ms))])
    if margin is not None:
        cmd.extend(["--margin", str(int(margin))])

    payload = json.dumps(snapshot, ensure_ascii=ensure_ascii)

    completed = subprocess.run(
        cmd,
        input=payload.encode("utf-8"),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
        cwd=str(workdir),
    )

    if completed.returncode != 0:
        stderr = completed.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(f"render-snapshot failed (code {completed.returncode}): {stderr}")

    result: Dict[str, str] = {"output_path": str(output_file)}
    if capture_output:
        result["stdout"] = completed.stdout.decode("utf-8", errors="replace")
        result["stderr"] = completed.stderr.decode("utf-8", errors="replace")
    return result


class RenderSnapshotInput(BaseModel):
    snapshot: Optional[SnapshotDict] = Field(
        default=None,
        description="Complete Tldraw snapshot JSON object (alternative to snapshot_path).",
    )
    snapshot_path: Optional[str] = Field(
        default=None,
        description="Path to the snapshot JSON on disk (alternative to snapshot).",
    )
    output_path: str = Field("snapshot.png", description="Where to store the rendered PNG.")
    script_path: str = Field(
        "scripts/render-snapshot.ts",
        description="Path to the TypeScript CLI that produces the PNG.",
    )
    runner: Optional[List[str]] = Field(
        default=None,
        description="Command prefix used to execute the script (defaults to ['npx', 'tsx']).",
    )
    url: Optional[str] = Field(
        default=None,
        description="Renderer page URL. Overrides the script default when provided.",
    )
    viewport_width: Optional[int] = Field(
        default=2000,
        description="Viewport width passed to Playwright.",
    )
    viewport_height: Optional[int] = Field(
        default=3000,
        description="Viewport height passed to Playwright.",
    )
    timeout_ms: Optional[int] = Field(
        default=None,
        description="Timeout (ms) for navigation/wait operations.",
    )
    margin: Optional[int] = Field(
        default=None,
        description="Extra padding around the canvas when capturing screenshots.",
    )
    working_dir: Optional[str] = Field(
        default=None,
        description="Working directory for the subprocess (defaults to project root).",
    )
    ensure_ascii: bool = Field(
        default=False,
        description="Serialize JSON with ensure_ascii=True when set.",
    )
    capture_output: bool = Field(
        default=False,
        description="Return stdout/stderr text alongside the output path.",
    )

    @model_validator(mode="after")
    def _ensure_snapshot(self):  # type: ignore[override]
        if getattr(self, "snapshot", None) is None and getattr(self, "snapshot_path", None) is None:
            raise ValueError("Provide either snapshot or snapshot_path.")
        return self


def _render_tool_fn(**kwargs: Any) -> Dict[str, str]:
    return render_snapshot_via_cli(**kwargs)


def make_render_snapshot_tool() -> StructuredTool:
    """Expose the renderer as a LangChain/LangGraph StructuredTool."""
    return StructuredTool.from_function(
        name="render_tldraw_snapshot",
        description=(
            "Render a Tldraw snapshot to a PNG by delegating to the scripts/render-snapshot.ts CLI. "
            "Returns a mapping containing the output file path (and optionally captured stdout/stderr)."
        ),
        func=_render_tool_fn,
        args_schema=RenderSnapshotInput,
        return_direct=True,
    )


def get_render_tools() -> List[StructuredTool]:
    """Return the list of LangChain tools for tldraw rendering.

    This is convenient for plugging into LangGraph agents (e.g. create_react_agent).
    """
    return [make_render_snapshot_tool()]


def build_render_agent(chat_model: Any):
    """Build a minimal ReAct-style LangGraph agent with the render tool wired in.

    Note: Requires langgraph.prebuilt.create_react_agent and a LangChain-compatible chat model.
    Example:
        from langchain_openai import ChatOpenAI
        app = build_render_agent(ChatOpenAI(model="gpt-4o-mini"))
        # Then send messages instructing the model to call `render_tldraw_snapshot` with required args.
    """
    try:
        from langgraph.prebuilt import create_react_agent  # type: ignore
    except Exception as exc:  # noqa: BLE001
        raise RuntimeError(
            "LangGraph prebuilt agents not available; install langgraph and try again."
        ) from exc

    tools = get_render_tools()
    return create_react_agent(chat_model, tools)


__all__ = [
    "render_snapshot_via_cli",
    "RenderSnapshotInput",
    "make_render_snapshot_tool",
    "get_render_tools",
    "build_render_agent",
]


def _read_stdin_json() -> Dict[str, Any]:
    data = sys.stdin.buffer.read()
    if not data:
        raise ValueError("No data received on stdin for snapshot JSON.")
    try:
        return json.loads(data.decode("utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError("Failed to parse snapshot JSON from stdin.") from exc


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Render a Tldraw snapshot to PNG via the TypeScript CLI (wrapped in Python).",
    )
    parser.add_argument(
        "--snapshot",
        dest="snapshot_path",
        default="snapshot.json",
        help="Path to snapshot.json; use '-' to read JSON from stdin.",
    )
    parser.add_argument(
        "-o",
        "--output",
        dest="output_path",
        default="snapshot.png",
        help="PNG output path (default: snapshot.png)",
    )
    parser.add_argument(
        "--url",
        dest="url",
        default=None,
        help="Renderer page URL (overrides script default if provided).",
    )
    parser.add_argument(
        "--script-path",
        dest="script_path",
        default="scripts/render-snapshot.ts",
        help="Path to scripts/render-snapshot.ts (default: scripts/render-snapshot.ts)",
    )
    parser.add_argument(
        "--runner",
        nargs="+",
        default=None,
        help="Command prefix to execute the TS script (e.g.: npx tsx). Default: npx tsx",
    )
    parser.add_argument("--width", type=int, default=None, help="Viewport width.")
    parser.add_argument("--height", type=int, default=None, help="Viewport height.")
    parser.add_argument("--timeout", dest="timeout_ms", type=int, default=None, help="Timeout in ms.")
    parser.add_argument("--margin", type=int, default=None, help="Padding around the canvas in px.")
    parser.add_argument(
        "--working-dir",
        dest="working_dir",
        default=None,
        help="Working directory for the subprocess (defaults to project root).",
    )
    parser.add_argument(
        "--ensure-ascii",
        action="store_true",
        help="Serialize JSON with ensure_ascii=True.",
    )
    return parser


if __name__ == "__main__":
    # python -m tldraw_render.py 

    try:
        tool = make_render_snapshot_tool()
        resp = tool.invoke({
            "snapshot_path": "utils/snapshot.json",
            "output_path": "output.png",
            # 可选覆盖：
            # "url": "http://localhost:3000",
            # "width": 3000, "height": 1080,
            # "timeout_ms": 15000, "margin": 40,
        })
    except Exception as exc:  # noqa: BLE001
        print(f"[tldraw_render] {exc}", file=sys.stderr)
        raise SystemExit(1)
