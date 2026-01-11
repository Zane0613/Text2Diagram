
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Dict

from langgraph.graph import END, StateGraph

from .state import WorkflowState
from .tldraw_render import render_snapshot_via_cli
from .tools.arrow_adder import make_arrow_adder_tool
from .tools.code_tool import StylingToTldrawConverter
from .tools.tldraw_validator import validate_tldraw_snapshot

logger = logging.getLogger(__name__)


class RenderWorkflow:
	"""Sequential workflow that converts styling data, adds arrows, validates, and renders."""

	def __init__(self) -> None:
		self._project_root = Path(__file__).resolve().parents[2]
		self._graph_builder = StateGraph(WorkflowState)
		self._results_dir = self._project_root / "results"
		self._results_dir.mkdir(parents=True, exist_ok=True)
		self.arrow_tool = make_arrow_adder_tool()
		self.graph = self._build_workflow()

	def _build_workflow(self):
		workflow = self._graph_builder
		workflow.add_node("convert_snapshot", self._run_converter)
		workflow.add_node("add_arrows", self._run_arrow_tool)
		workflow.add_node("validate_snapshot", self._run_validator)
		workflow.add_node("render_snapshot", self._run_renderer)
		workflow.set_entry_point("convert_snapshot")
		workflow.add_edge("convert_snapshot", "add_arrows")
		workflow.add_edge("add_arrows", "validate_snapshot")
		workflow.add_edge("validate_snapshot", "render_snapshot")
		workflow.add_edge("render_snapshot", END)
		return workflow.compile()

	# ------------------------------------------------------------------
	# Workflow stages
	# ------------------------------------------------------------------
	def _run_converter(self, state: WorkflowState) -> WorkflowState:
		"""Convert positioned styling JSON into a TLDraw snapshot."""

		styling_path = self._resolve_project_path(state.styling_json_path)
		output_path = self._resolve_project_path(state.snapshot_without_arrows_path)

		if not styling_path.exists():
			raise FileNotFoundError(
				f"Styling JSON not found at {styling_path}. Run layout workflow first."
			)

		converter = StylingToTldrawConverter(styling_json_path=str(styling_path))
		snapshot = converter.convert()

		output_path.parent.mkdir(parents=True, exist_ok=True)
		with open(output_path, "w", encoding="utf-8") as fp:
			json.dump(snapshot, fp, ensure_ascii=False, indent=2)

		state.update_stage(
			"convert",
			{
				"snapshot": snapshot,
				"snapshot_path": str(output_path),
			},
		)
		logger.info("[RenderWorkflow] Snapshot (no arrows) written to %s", output_path)
		return state

	def _run_arrow_tool(self, state: WorkflowState) -> WorkflowState:
		"""Enrich snapshot with arrows using concept hierarchy relations."""

		base_snapshot = state.snapshot_document or self._load_snapshot_from_file(
			state.snapshot_without_arrows_path
		)
		concept_doc = self._load_json_file(state.concept_json_path)
		output_path = self._resolve_project_path(state.snapshot_json_path)

		enriched_snapshot = self.arrow_tool.invoke(
			{
				"snapshot_json": base_snapshot,
				"concept_json": concept_doc,
				"output_path": str(output_path),
			}
		)

		state.update_stage(
			"arrow",
			{
				"snapshot": enriched_snapshot,
				"snapshot_path": str(output_path),
			},
		)
		logger.info("[RenderWorkflow] Snapshot with arrows written to %s", output_path)
		return state

	def _run_validator(self, state: WorkflowState) -> WorkflowState:
		"""Validate snapshot structure before rendering."""

		snapshot_path = self._resolve_project_path(state.snapshot_json_path)
		logger.info("[RenderWorkflow] Validating snapshot structure (%s)", snapshot_path)

		report = validate_tldraw_snapshot(str(snapshot_path))
		state.update_stage("validate", report)

		if not report.get("is_valid", False):
			errors = "\n".join(report.get("errors", []))
			raise ValueError(f"Snapshot validation failed for {snapshot_path}:\n{errors}")

		return state

	def _run_renderer(self, state: WorkflowState) -> WorkflowState:
		"""Render the snapshot to PNG via the Playwright CLI."""

		output_path = self._resolve_project_path(state.rendered_image_path)
		snapshot = state.snapshot_document or self._load_snapshot_from_file(state.snapshot_json_path)

		logger.info("[RenderWorkflow] Rendering snapshot -> PNG (%s)", output_path)

		render_result = render_snapshot_via_cli(
			snapshot=snapshot,
			output_path=str(output_path),
			capture_output=True,
		)

		state.update_stage("render", render_result)
		return state

	# ------------------------------------------------------------------
	# Helpers
	# ------------------------------------------------------------------
	def _load_snapshot_from_file(self, path: str) -> Dict[str, Any]:
		snapshot_path = self._resolve_project_path(path)
		if not snapshot_path.exists():
			raise FileNotFoundError(
				f"Snapshot JSON not found at {snapshot_path}. Run the conversion stage first."
			)
		with open(snapshot_path, "r", encoding="utf-8") as fp:
			snapshot: Dict[str, Any] = json.load(fp)
		if "document" not in snapshot:
			raise ValueError("Snapshot JSON must contain a top-level 'document' key.")
		return snapshot

	def _load_json_file(self, path: str) -> Dict[str, Any]:
		resolved = self._resolve_project_path(path)
		if not resolved.exists():
			raise FileNotFoundError(f"Required JSON not found: {resolved}")
		with open(resolved, "r", encoding="utf-8") as fp:
			return json.load(fp)

	def _resolve_project_path(self, candidate: str) -> Path:
		path = Path(candidate)
		if path.is_absolute():
			return path
		return (self._project_root / path).resolve()

	# ------------------------------------------------------------------
	# Public API
	# ------------------------------------------------------------------
	def run(self, state: WorkflowState) -> WorkflowState:
		"""Run all stages and return the completed state."""

		logger.info("Starting render workflow...")
		result_dict = self.graph.invoke(state)
		result = WorkflowState(**result_dict) if isinstance(result_dict, dict) else result_dict
		logger.info("Render workflow finished. PNG available at %s", result.rendered_image_path)
		return result


def test_render_workflow() -> None:
	"""Simple smoke test for manual debugging from the CLI."""

	logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

	state = WorkflowState()
	workflow = RenderWorkflow()

	try:
		workflow.run(state)
	except FileNotFoundError as exc:
		print(f"[RenderWorkflow] {exc}")


if __name__ == "__main__":
	test_render_workflow()
