from __future__ import annotations

import json
import math
import argparse
import logging
from typing import Any, Dict, Tuple

from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.language_models import BaseChatModel
from langgraph.graph import StateGraph, END

from core.base_agent import BaseAgent
from core.llm_factory import LLMFactory
from .prompts.position_prompt import POSITION_TASK_PROMPT
from agentic_system.layout_workflow.state import WorkflowState


def _strip_code_fences(text: str) -> str:
	stripped = (text or "").strip()
	if not stripped.startswith("```"):
		return stripped

	lines = stripped.splitlines()
	if lines and lines[0].strip().startswith("```"):
		lines = lines[1:]
	while lines and lines[-1].strip().startswith("```"):
		lines = lines[:-1]
	return "\n".join(lines).strip()


def _is_finite_number(value: Any) -> bool:
	if not isinstance(value, (int, float)):
		return False
	return math.isfinite(float(value))


def _fallback_grid_positions(styling_json: Dict[str, Any]) -> Dict[str, Dict[str, float]]:
	"""Deterministic fallback to avoid hard failure.

	Places elements in a simple grid based on their order.
	Coordinates are top-left (tldraw convention).
	"""
	x0 = 100.0
	y0 = 100.0
	col_w = 600.0
	row_gap = 40.0
	max_items_per_col = 12

	positions: Dict[str, Dict[str, float]] = {}
	x = x0
	y = y0
	items_in_col = 0

	for element_id, element in (styling_json or {}).items():
		props = (element or {}).get("props", {}) or {}
		h = float(props.get("h", 80.0) or 80.0)

		positions[element_id] = {"x": float(x), "y": float(y)}

		y += h + row_gap
		items_in_col += 1
		if items_in_col >= max_items_per_col:
			x += col_w
			y = y0
			items_in_col = 0

	return positions


def _extract_layout_map(raw: Any) -> Dict[str, Dict[str, Any]] | None:
	"""Extract the flat element -> {x, y, ...} map from LLM output.

	Expected new format:
	{
	  "_blueprint": { ... },
	  "layout": {
	    "N1": {"x": 100, "y": 100},
	    ...
	  }
	}

	If the "layout" key is missing but the structure is already a flat
	map, we just return it as-is for backward compatibility.
	"""
	if not isinstance(raw, dict):
		return None

	layout = raw.get("layout")
	if isinstance(layout, dict):
		return layout  # new structure

	# fallback: maybe the model already returns the flat map
	return raw


def _apply_positions(
	styling_json: Dict[str, Any],
	pos_map: Dict[str, Dict[str, Any]],
) -> Dict[str, Any]:
	# Deep copy via json to keep it dependency-free.
	updated = json.loads(json.dumps(styling_json))

	for element_id, element in updated.items():
		current_x = element.get("x", 0)
		current_y = element.get("y", 0)

		pos = pos_map.get(element_id)
		if not isinstance(pos, dict):
			element["x"] = current_x
			element["y"] = current_y
			continue

		x = pos.get("x")
		y = pos.get("y")
		if _is_finite_number(x) and _is_finite_number(y):
			element["x"] = float(x)
			element["y"] = float(y)
		else:
			element["x"] = current_x
			element["y"] = current_y

	return updated


def _validate_position_map(
	styling_json: Dict[str, Any],
	pos_map: Any,
) -> Tuple[bool, str]:
	if not isinstance(pos_map, dict):
		return False, "position map is not a dict"

	expected_keys = set((styling_json or {}).keys())
	got_keys = set(pos_map.keys())
	missing = expected_keys - got_keys
	if missing:
		return False, f"missing keys: {sorted(list(missing))[:10]} (and more)"

	for k in expected_keys:
		v = pos_map.get(k)
		if not isinstance(v, dict):
			return False, f"{k} is not an object"
		if not _is_finite_number(v.get("x")) or not _is_finite_number(v.get("y")):
			return False, f"{k} has invalid x/y"

	return True, "ok"


class PositionLayoutAgent(BaseAgent):
	"""LLM-based layout agent that updates x/y in output_styling.json.

	Inputs (from WorkflowState):
	- state.hierarchy: concept_hierarchy.json
	- state.styling_design: output_styling.json

	Output:
	- state.styling_design updated with new x/y for every element.
	"""

	def __init__(self, model: Any):
		super().__init__(model=model, exclude_think=True)
		self.system_prompt = ""
		self.task_prompt = POSITION_TASK_PROMPT

	def _prepare_messages(self, state: WorkflowState):
		concept_json = json.dumps(state.hierarchy, ensure_ascii=False, indent=2)
		styling_json = json.dumps(state.styling_design, ensure_ascii=False, indent=2)

		prompt = self.task_prompt.format(
			concept_json=concept_json,
			styling_json=styling_json,
		)
		return [SystemMessage(content=self.system_prompt), HumanMessage(content=prompt)]

	def run(self, state: WorkflowState) -> WorkflowState:
		if state.hierarchy is None or state.styling_design is None:
			raise ValueError("PositionLayoutAgent requires state.hierarchy and state.styling_design")

		messages = self._prepare_messages(state)
		llm_output = self._model.invoke(messages).content
		llm_output = _strip_code_fences(llm_output)

		try:
			raw = json.loads(llm_output)
		except Exception:
			raw = None

		pos_map = _extract_layout_map(raw) if raw is not None else None

		if pos_map is None:
			pos_map = _fallback_grid_positions(state.styling_design)
		else:
			ok, _ = _validate_position_map(state.styling_design, pos_map)
			if not ok:
				pos_map = _fallback_grid_positions(state.styling_design)

		state.styling_design = _apply_positions(state.styling_design, pos_map)
		return state


def _read_json(path: str) -> Dict[str, Any]:
	with open(path, "r", encoding="utf-8") as fp:
		return json.load(fp)


def _write_json(path: str, payload: Dict[str, Any]) -> None:
	with open(path, "w", encoding="utf-8") as fp:
		json.dump(payload, fp, ensure_ascii=False, indent=2)


def run_position_layout_from_files(
	*,
	model: Any,
	styling_path: str,
	concept_path: str,
	output_path: str,
) -> str:
	"""Convenience wrapper matching: (output_styling.json, concept_hierarchy.json) -> layouted json."""
	styling_json = _read_json(styling_path)
	concept_json = _read_json(concept_path)

	state = WorkflowState(hierarchy=concept_json, styling_design=styling_json)
	agent = PositionLayoutAgent(model=model)
	state = agent.run(state)
	if not state.styling_design:
		raise ValueError("PositionLayoutAgent produced empty styling_design")
	_write_json(output_path, state.styling_design)
	return output_path


class PositionLayoutWorkflow:
	"""Runs PositionLayoutAgent inside a LangGraph workflow."""

	def __init__(self, model: BaseChatModel):
		self.position_agent = PositionLayoutAgent(model=model)
		self.workflow = StateGraph(WorkflowState)
		self.graph = self._build_workflow()

	def _build_workflow(self):
		wf = self.workflow
		wf.add_node("position_layout", self._run_position_layout)
		wf.set_entry_point("position_layout")
		wf.add_edge("position_layout", END)
		return wf.compile()

	def _run_position_layout(self, state: WorkflowState) -> WorkflowState:
		return self.position_agent.run(state)

	def run(self, state: WorkflowState) -> WorkflowState:
		result_dict = self.graph.invoke(state)
		return WorkflowState(**result_dict) if isinstance(result_dict, dict) else result_dict


def run_position_layout_workflow_from_files(
	*,
	model: BaseChatModel,
	styling_path: str,
	concept_path: str,
	output_path: str,
) -> str:
	styling_json = _read_json(styling_path)
	concept_json = _read_json(concept_path)

	workflow = PositionLayoutWorkflow(model=model)
	state = WorkflowState(hierarchy=concept_json, styling_design=styling_json)
	result = workflow.run(state)

	if not result.styling_design:
		raise ValueError("PositionLayoutWorkflow produced empty styling_design")

	_write_json(output_path, result.styling_design)
	return output_path


def build_arg_parser() -> argparse.ArgumentParser:
	parser = argparse.ArgumentParser(
		description="Run LLM-based position layout workflow: update x/y for each element in output_styling.json",
	)
	parser.add_argument("--styling", default="results/output_styling.json", help="Path to output_styling.json")
	parser.add_argument("--concept", default="results/concept_hierarchy.json", help="Path to concept_hierarchy.json")
	parser.add_argument(
		"--output",
		default="results/output_styling_layouted.json",
		help="Output path for updated styling JSON",
	)
	parser.add_argument("--model", default=None, help="Model name (optional).")
	parser.add_argument("--provider", default=None, help="Model provider (e.g., openai/anthropic/ollama).")
	parser.add_argument("--base-url", default=None, help="Base URL for the model provider.")
	parser.add_argument("--api-key", default=None, help="API key (optional).")
	parser.add_argument("--temperature", type=float, default=0.2, help="Sampling temperature.")
	return parser


def main() -> int:
	args = build_arg_parser().parse_args()

	logging.basicConfig(
		level=logging.INFO,
		format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
	)

	llm = LLMFactory.create(
		model=args.model,
		model_provider=args.provider,
		temperature=args.temperature,
		base_url=args.base_url,
		api_key=args.api_key,
	)

	out_path = run_position_layout_workflow_from_files(
		model=llm,
		styling_path=args.styling,
		concept_path=args.concept,
		output_path=args.output,
	)

	logging.getLogger(__name__).info("Wrote layouted styling JSON to %s", out_path)
	return 0


if __name__ == "__main__":
    # python -m agentic_system.layout_workflow.position_agent --styling results/output_styling.json --concept results/concept_hierarchy.json --output results/output_styling_layouted.json --model qwen3-coder-plus --provider openai --base-url https://apis.iflow.cn/v1 --api-key sk-79d004062f18bd0ffef5773e3a562cef
	raise SystemExit(main())

