from typing import Any, Dict, List, Optional
import datetime
from pydantic import BaseModel, Field


class WorkflowState(BaseModel):
    """Holds all intermediate and final artifacts in the Text2Diagram workflow.

    This model replaces the previous dataclass-based implementation with a
    pydantic BaseModel to provide validation and convenient serialization.
    """

    # === Metadata ===
    doc_id: Optional[str] = None
    topic: Optional[str] = None
    created_at: str = Field(default_factory=lambda: datetime.datetime.utcnow().isoformat())
    current_stage: str = "init"
    text: Optional[str] = None  # optional user/system remarks

    # === Stage 1: Discourse Analyzer Agent ===
    discourse_output: Optional[Dict[str, Any]] = None  # Stage 1 JSON

    # === Stage 2: Concept Canonicalizer Agent ===
    concept_nodes: Optional[Dict[str, Any]] = None  # Stage 2 JSON

    # === Stage 3: Relation Inducer Agent ===
    concept_edges: Optional[Dict[str, Any]] = None  # Stage 3 JSON

    # === Stage 4: Layered View Synthesizer Agent ===
    concept_map: Optional[Dict[str, Any]] = None  # Stage 4 JSON

    # === Stage 5: Hierarchy / Grouping Agent ===
    hierarchy: Optional[Dict[str, Any]] = None  # Structured hierarchical groups

    # === Layout / Positioning inputs & outputs ===
    layout_hypergraph: Optional[Dict[str, Any]] = None  # Input structure for layout
    positions: Optional[Dict[str, List[float]]] = None  # Node positions from layout

    # === Optional evaluation or debug info ===
    logs: List[str] = Field(default_factory=list)
    errors: List[str] = Field(default_factory=list)
    error_history: List[Dict[str, Any]] = Field(default_factory=list)
    status: str = "running"  # running, completed, failed

    # === Utility methods ===
    def update_stage(self, stage: str, data: Dict[str, Any]):
        """Update workflow state after each agent execution."""
        self.current_stage = stage
        if stage == "discourse":
            self.discourse_output = data
        elif stage == "canonicalizer":
            self.concept_nodes = data
        elif stage == "relation":
            self.concept_edges = data
        elif stage == "synthesizer":
            self.concept_map = data
        elif stage == "hierarchy":
            self.hierarchy = data
        elif stage == "position":
            self.positions = data
        else:
            raise ValueError(f"Unknown stage name: {stage}")

    def to_json(self, path: Optional[str] = None) -> str:
        """Serialize the workflow state to JSON (optionally save to file)."""
        json_str = self.json(indent=2, ensure_ascii=False)
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(json_str)
        return json_str

    @classmethod
    def from_json(cls, json_str: str) -> "WorkflowState":
        """Load a workflow state from a JSON string."""
        return cls.parse_raw(json_str)

    class Config:  # pydantic model config
        arbitrary_types_allowed = True