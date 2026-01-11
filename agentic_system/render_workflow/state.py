
from __future__ import annotations

from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class WorkflowState(BaseModel):
	"""State container for the render workflow pipeline."""

	current_stage: str = "init"
	styling_json_path: str = Field(
		default="results/output_styling_layouted.json",
		description="Positioned styling JSON emitted by the layout workflow.",
	)
	concept_json_path: str = Field(
		default="results/concept_hierarchy.json",
		description="Concept hierarchy used for arrow generation.",
	)
	snapshot_without_arrows_path: str = Field(
		default="results/output_snapshot.json",
		description="Snapshot converted from styling before arrow enrichment.",
	)
	snapshot_json_path: str = Field(
		default="results/output_snapshot_with_arrows.json",
		description="Snapshot after arrow enrichment (validated + rendered).",
	)
	rendered_image_path: str = Field(
		default="results/rendered_diagram.png",
		description="PNG written by the TypeScript renderer.",
	)
	validation_report: Optional[Dict[str, Any]] = None

	snapshot_document: Optional[Dict[str, Any]] = None
	render_stdout: Optional[str] = None
	render_stderr: Optional[str] = None

	def update_stage(self, stage: str, payload: Optional[Dict[str, Any]] = None) -> None:
		"""Update workflow bookkeeping after each stage finishes."""

		payload = payload or {}
		self.current_stage = stage

		if stage == "convert":
			snapshot = payload.get("snapshot")
			if snapshot:
				self.snapshot_document = snapshot
			if "snapshot_path" in payload:
				self.snapshot_without_arrows_path = payload["snapshot_path"]
		elif stage == "arrow":
			snapshot = payload.get("snapshot")
			if snapshot:
				self.snapshot_document = snapshot
			if "snapshot_path" in payload:
				self.snapshot_json_path = payload["snapshot_path"]
		elif stage == "validate":
			self.validation_report = payload
		elif stage == "render":
			if "output_path" in payload:
				self.rendered_image_path = payload["output_path"]
			self.render_stdout = payload.get("stdout")
			self.render_stderr = payload.get("stderr")
		else:
			raise ValueError(f"Unknown stage name: {stage}")
