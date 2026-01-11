import os
import json
import logging
from pathlib import Path
from typing import Any, Dict, List

from langgraph.graph import StateGraph, END
from langchain_core.language_models import BaseChatModel

from .element_shape_estimator import ElementShapeEstimatorAgent
from .position_agent import PositionLayoutAgent
from .state import WorkflowState

logger = logging.getLogger(__name__)


class LayoutWorkflow:
    """Defines the workflow for layout."""

    def __init__(self, model: BaseChatModel):
        """Initialize the Layout workflow with its stages."""
        # Initialize agents for each stage
        self.element_shape_estimator = ElementShapeEstimatorAgent(model=model)
        self.position_agent = PositionLayoutAgent(model=model)
        self.workflow = StateGraph(WorkflowState)
        self._root_dir = Path(__file__).resolve().parent
        self._project_root = self._root_dir.parent.parent
        self._results_dir = self._project_root / "results"
        self._results_dir.mkdir(parents=True, exist_ok=True)
        self._concept_path = self._results_dir / "concept_hierarchy.json"
        self._styling_input_path = self._results_dir / "styling.json"
        self._shape_output_path = self._results_dir / "output_styling.json"
        self._layouted_styling_path = self._results_dir / "output_styling_layouted.json"
        self.graph = self._build_workflow()

    def _build_workflow(self):
        """Construct the workflow graph with nodes and edges."""
        workflow = self.workflow
        workflow.add_node("element_shape_estimator", self._run_shape_stage)
        workflow.add_node("position_agent", self._run_position_stage)
        workflow.set_entry_point("element_shape_estimator")
        workflow.add_edge("element_shape_estimator", "position_agent")
        workflow.add_edge("position_agent", END)
        return workflow.compile()

    def _run_shape_stage(self, state: WorkflowState) -> WorkflowState:
        """Run shape estimator and persist output under results/."""
        state = self._ensure_state_inputs(state)
        state = self.element_shape_estimator.run(state)
        if not state.styling_design:
            raise ValueError("ElementShapeEstimator produced empty styling_design.")
        self._write_results_json(state.styling_design, self._shape_output_path)
        logger.info("Saved shape estimation output to %s", self._shape_output_path)
        return state

    def _run_position_stage(self, state: WorkflowState) -> WorkflowState:
        """Run LLM-based position agent and persist layouted styling."""
        state = self._ensure_state_inputs(state)
        # IMPORTANT: position layout must run on the output of element_shape_estimator.
        # We re-load from disk to avoid accidentally using the original styling.json.
        if self._shape_output_path.exists():
            state.styling_design = self._load_results_json(self._shape_output_path)

        try:
            state = self.position_agent.run(state)
        except Exception:
            logger.exception("PositionLayoutAgent failed; falling back to shape-estimator styling without x/y layout.")

        if not state.styling_design:
            raise ValueError("PositionLayoutAgent produced empty styling_design.")
        self._write_results_json(state.styling_design, self._layouted_styling_path)
        state.current_stage = "position"
        logger.info("Saved layouted styling to %s", self._layouted_styling_path)
        return state

    def _ensure_state_inputs(self, state: WorkflowState) -> WorkflowState:
        """Populate hierarchy and styling from results/ if missing."""
        if state.hierarchy is None:
            state.hierarchy = self._load_results_json(self._concept_path)
        if state.styling_design is None:
            state.styling_design = self._load_results_json(self._styling_input_path)
        return state

    def _load_results_json(self, path: Path) -> Dict[str, Any]:
        if not path.exists():
            raise FileNotFoundError(f"Required input file not found: {path}")
        with open(path, "r", encoding="utf-8") as fp:
            return json.load(fp)

    def _write_results_json(self, payload: Dict[str, Any], path: Path) -> None:
        with open(path, "w", encoding="utf-8") as fp:
            json.dump(payload, fp, ensure_ascii=False, indent=2)

    def run(self, state: WorkflowState) -> WorkflowState:
        """Run the complete workflow."""
        logger.info("Starting layout workflow...")

        result_dict = self.graph.invoke(state)

        # Convert the result dict back to WorkflowState
        result = WorkflowState(**result_dict)

        logger.info("Workflow completed successfully")
        return result


def test_layout_workflow() -> None:
    """Test the complete layout workflow end-to-end using sample artifacts."""
    import json
    from core.llm_factory import LLMFactory

    print("=" * 80)
    print("Testing Layout Workflow")
    print("=" * 80)

    hierarchy_path = Path("results/concept_hierarchy.json")
    styling_path = Path("results/styling.json")
    shape_output_path = Path("results/output_styling.json")
    layouted_styling_path = Path("results/output_styling_layouted.json")
    if not hierarchy_path.exists():
        print(f"WARNING: Test hierarchy not found at {hierarchy_path}.")
        print("Run parse_workflow to generate tmp_concept_hierarchy.json first.")
        return
    if not styling_path.exists():
        print(f"WARNING: Test styling data not found at {styling_path}.")
        print("Run styling_workflow to generate styling.json first.")
        return

    with open(hierarchy_path, "r", encoding="utf-8") as fp:
        hierarchy_data = json.load(fp)
    with open(styling_path, "r", encoding="utf-8") as fp:
        styling_design = json.load(fp)

    print("\n[1] Creating LLM instance via LLMFactory...")
    llm = LLMFactory.create(
        model="glm-4.6",
        model_provider="openai",
        base_url="https://apis.iflow.cn/v1/chat/completions",
        api_key=os.getenv("IFLOW_API_KEY"),
    )
    print("LLM created successfully.")

    print("\n[2] Creating LayoutWorkflow...")
    workflow = LayoutWorkflow(model=llm)
    print("Workflow created.")

    print("\n[3] Initializing workflow state...")
    initial_state = WorkflowState(
        hierarchy=hierarchy_data,
        styling_design=styling_design,
        icon_location = "left",
        newline_metric = "median"
    )
    print("State initialized.")
    print("\n[4] Running layout workflow (this may take a moment)...")
    result_state = workflow.run(initial_state)
    print("Workflow execution completed.")

    print("\n[5] Results Summary:")
    print(f"  - Current stage: {result_state.current_stage}")
    has_positions = bool(result_state.positions)
    print(f"  - Positions computed: {'YES' if has_positions else 'NO'}")
    if has_positions:
        print(f"  - Total positioned nodes: {len(result_state.positions)}")

    print("\nSaved artifacts:")
    for label, path in (
        ("Shape estimation", shape_output_path),
        ("Positioned styling", layouted_styling_path),
    ):
        status = "FOUND" if path.exists() else "MISSING"
        print(f"  - {label}: {path} ({status})")

    print("\n" + "=" * 80)
    print("Layout Workflow test completed successfully!")
    print("=" * 80)


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )
    test_layout_workflow()
