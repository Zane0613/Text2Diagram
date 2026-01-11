# -*- coding: utf-8 -*-
"""
Styling Workflow v2 - Orchestrates the complete styling pipeline

Stages:
1. IconAdderAgent - Adds Material Icons to concept nodes
2. StylingSpecAgent - Generates design Specification
3. StylingParamAgent - Converts Specification to final TLDraw styling JSON
"""

import sys
from pathlib import Path

# Add project root to path to enable imports
project_root = Path(__file__).resolve().parents[2]
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

import logging
from typing import Optional

from langgraph.graph import StateGraph, END
from langchain_core.language_models import BaseChatModel

from agentic_system.styling_workflow_v2.icon_adder import IconAdderAgent
from agentic_system.styling_workflow_v2.styling_spec_agent import StylingSpecAgent
from agentic_system.styling_workflow_v2.styling_param_agent import StylingParamAgent
from agentic_system.styling_workflow_v2.state import WorkflowState

logger = logging.getLogger(__name__)


class StylingWorkflow:
    """
    Defines the workflow for styling concept maps.

    Pipeline:
    IconAdderAgent -> StylingSpecAgent -> StylingParamAgent
    """

    def __init__(self, model: BaseChatModel):
        """
        Initialize the styling workflow with its stages.

        Args:
            model: LLM instance for agent operations
        """
        # Initialize agents for each stage
        self.icon_adder = IconAdderAgent(model=model)
        self.styling_spec = StylingSpecAgent(model=model)
        self.styling_param = StylingParamAgent(model=model)

        # Initialize workflow graph
        self.workflow = StateGraph(WorkflowState)
        self.graph = None

    def _run_icon_adder(self, state: WorkflowState) -> WorkflowState:
        """
        Stage 1: Add icons to concept hierarchy nodes

        Args:
            state: Current workflow state

        Returns:
            Updated state with icons added to hierarchy
        """
        logger.info("[Stage 1/3] Running IconAdderAgent...")

        # IconAdderAgent expects concept_data in the format from parse_workflow
        # It will add icon URLs to the hierarchy
        updated_hierarchy = self.icon_adder.run(state.hierarchy)

        # Update state
        state.update_stage("hierarchy", updated_hierarchy)

        logger.info("[Stage 1/3] IconAdderAgent completed")
        return state

    def _run_styling_spec(self, state: WorkflowState) -> WorkflowState:
        """
        Stage 2: Generate design Specification

        Args:
            state: Current workflow state with hierarchy

        Returns:
            Updated state with Specification
        """
        import json

        logger.info("[Stage 2/3] Running StylingSpecAgent...")

        # StylingSpecAgent generates Specification
        updated_state = self.styling_spec.run(state)

        # Save Specification to file
        if updated_state.specification:
            with open("results/specification.json", 'w', encoding='utf-8') as f:
                json.dump(updated_state.specification, f, indent=2, ensure_ascii=False)
            logger.info("[Stage 2/3] Specification saved to results/specification.json")

        logger.info("[Stage 2/3] StylingSpecAgent completed")
        return updated_state

    def _run_styling_param(self, state: WorkflowState) -> WorkflowState:
        """
        Stage 3: Convert Specification to final TLDraw styling JSON

        Args:
            state: Current workflow state with Specification

        Returns:
            Updated state with styling_guide (final JSON)
        """
        logger.info("[Stage 3/3] Running StylingParamAgent...")

        # StylingParamAgent generates final styling.json
        updated_state = self.styling_param.run(state)

        logger.info("[Stage 3/3] StylingParamAgent completed")
        return updated_state

    def _build_workflow(self):
        """Construct the workflow graph with nodes and edges."""
        workflow = self.workflow

        # Add nodes for each stage
        workflow.add_node("icon_adder", self._run_icon_adder)
        workflow.add_node("styling_spec", self._run_styling_spec)
        workflow.add_node("styling_param", self._run_styling_param)

        # Set entry point
        workflow.set_entry_point("icon_adder")

        # Add edges to connect stages sequentially
        workflow.add_edge("icon_adder", "styling_spec")
        workflow.add_edge("styling_spec", "styling_param")
        workflow.add_edge("styling_param", END)

        return workflow.compile()

    def run(self, state: WorkflowState) -> WorkflowState:
        """
        Run the complete styling workflow.

        Args:
            state: Initial workflow state with hierarchy data

        Returns:
            Completed workflow state with styling guide

        Raises:
            ValueError: If initial state is invalid
        """
        logger.info("=" * 80)
        logger.info("Starting Styling Workflow v2...")
        logger.info("=" * 80)

        # Validate initial state
        if state.hierarchy is None:
            raise ValueError("Initial state must contain hierarchy data")

        # Build and compile workflow graph if not already done
        if self.graph is None:
            logger.info("Building workflow graph...")
            self.graph = self._build_workflow()
            logger.info("Workflow graph built successfully")

        # Run the workflow
        logger.info("\nExecuting workflow stages...")
        result_dict = self.graph.invoke(state)

        # Convert the result dict back to WorkflowState
        result = WorkflowState(**result_dict) if isinstance(result_dict, dict) else result_dict

        logger.info("\n" + "=" * 80)
        logger.info("Styling Workflow v2 completed successfully!")
        logger.info("=" * 80)
        logger.info("Final stage: %s", result.current_stage)
        logger.info("Output files:")
        logger.info("  - results/concept_hierarchy_svg.json (hierarchy with icons)")
        logger.info("  - results/specification.json (design Specification)")
        logger.info("  - results/styling.json (final styling)")

        return result


def create_styling_workflow(model: BaseChatModel) -> StylingWorkflow:
    """
    Factory function to create a StylingWorkflow instance.

    Args:
        model: LLM instance for agent operations

    Returns:
        Configured StylingWorkflow instance
    """
    return StylingWorkflow(model=model)


# Test function
def test_styling_workflow():
    """Test the complete styling workflow"""
    import json
    import sys
    from pathlib import Path

    # Add project root to path
    project_root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(project_root))

    from agentic_system.styling_workflow_v2.tools.llm_factory import StylingLLMFactory

    print("=" * 80)
    print("Testing Styling Workflow v2")
    print("=" * 80)

    # 1. Create LLM
    print("\n[1] Creating LLM instance...")
    llm = StylingLLMFactory.create_default()
    print("LLM created: %s" % StylingLLMFactory.DEFAULT_MODEL)

    # 2. Load test data
    print("\n[2] Loading test hierarchy data...")
    hierarchy_path = "results/concept_hierarchy.json"

    if not Path(hierarchy_path).exists():
        print("WARNING: Test data not found: %s" % hierarchy_path)
        print("Please run parse_workflow first to generate hierarchy data")
        return

    with open(hierarchy_path, 'r', encoding='utf-8') as f:
        hierarchy_data = json.load(f)
    print("Loaded hierarchy with %d groups" % len(hierarchy_data.get('groups', [])))

    # Load input text if available
    input_text = ""
    input_text_path = "results/input_text.txt"
    if Path(input_text_path).exists():
        with open(input_text_path, 'r', encoding='utf-8') as f:
            input_text = f.read()
        print("Loaded input text (%d chars)" % len(input_text))

    # 3. Create workflow
    print("\n[3] Creating StylingWorkflow v2...")
    workflow = create_styling_workflow(model=llm)
    print("Workflow created with 3 stages:")
    print("  1. IconAdderAgent")
    print("  2. StylingSpecAgent")
    print("  3. StylingParamAgent")

    # 4. Initialize state
    print("\n[4] Initializing workflow state...")
    initial_state = WorkflowState(
        hierarchy=hierarchy_data,
        input_text=input_text
    )
    print("State initialized")

    # 5. Run workflow
    print("\n[5] Running complete workflow...")
    print("   (This may take a few minutes...)")
    result_state = workflow.run(initial_state)
    print("Workflow execution completed")

    # 6. Display results
    print("\n[6] Results Summary:")
    print("  - Current stage: %s" % result_state.current_stage)
    print("  - Hierarchy: %s" % ('OK' if result_state.hierarchy else 'MISSING'))
    print("  - Specification: %s" % ('OK' if result_state.specification else 'MISSING'))
    print("  - Styling guide: %s" % ('OK' if result_state.styling_guide else 'MISSING'))

    if result_state.specification:
        specification = result_state.specification
        if isinstance(specification, dict):
            print("\n  Specification details:")
            print("    - Keys: %s" % list(specification.keys()))

    if result_state.styling_guide:
        styling = result_state.styling_guide
        if isinstance(styling, dict):
            # Count different types of elements
            shape_nodes = [k for k in styling.keys() if not k.endswith('_icon')]
            icon_nodes = [k for k in styling.keys() if k.endswith('_icon')]
            print("\n  Styling details:")
            print("    - Shape nodes: %d" % len(shape_nodes))
            print("    - Icon nodes: %d" % len(icon_nodes))
            print("    - Total elements: %d" % len(styling))

    print("\n" + "=" * 80)
    print("Styling Workflow v2 test completed successfully!")
    print("=" * 80)


def test_icon_and_spec_only():
    """
    只运行 IconAdder + StylingSpec，输出 Specification.json

    用于生成设计规格而不生成最终样式。
    """
    import json
    from pathlib import Path

    from agentic_system.styling_workflow_v2.tools.llm_factory import StylingLLMFactory

    print("=" * 80)
    print("Running IconAdder + StylingSpec (输出 Specification)")
    print("=" * 80)

    # 1. Create LLM
    print("\n[1] Creating LLM instance...")
    llm = StylingLLMFactory.create_default()
    print("LLM created: %s" % StylingLLMFactory.DEFAULT_MODEL)

    # 2. Load hierarchy
    print("\n[2] Loading hierarchy data...")
    hierarchy_path = "results/concept_hierarchy.json"

    if not Path(hierarchy_path).exists():
        print("ERROR: Hierarchy data not found: %s" % hierarchy_path)
        print("Please run parse_workflow first to generate hierarchy data")
        return

    with open(hierarchy_path, 'r', encoding='utf-8') as f:
        hierarchy_data = json.load(f)
    print("Loaded hierarchy with %d groups" % len(hierarchy_data.get('groups', [])))

    # 3. Load input text
    input_text = ""
    input_text_path = "results/input_text.txt"
    if Path(input_text_path).exists():
        with open(input_text_path, 'r', encoding='utf-8') as f:
            input_text = f.read()
        print("Loaded input text (%d chars)" % len(input_text))

    # 4. Run IconAdder
    print("\n[3] Running IconAdderAgent...")
    icon_adder = IconAdderAgent(model=llm)
    enriched_hierarchy = icon_adder.run(
        hierarchy_data,
        output_path="results/concept_hierarchy_svg.json"
    )
    print("  -> Saved: results/concept_hierarchy_svg.json")

    # 5. Run StylingSpec
    print("\n[4] Running StylingSpecAgent...")
    styling_spec = StylingSpecAgent(model=llm)
    state = WorkflowState(
        hierarchy=enriched_hierarchy,
        input_text=input_text
    )
    result_state = styling_spec.run(state)

    # 6. Save Specification
    with open("results/specification.json", 'w', encoding='utf-8') as f:
        json.dump(result_state.specification, f, indent=2, ensure_ascii=False)
    print("  -> Saved: results/specification.json")

    # 7. Summary
    print("\n" + "=" * 80)
    print("完成! 输出文件:")
    print("  - results/concept_hierarchy_svg.json (带图标的层级结构)")
    print("  - results/specification.json (设计规格)")
    print("=" * 80)

    return result_state


if __name__ == "__main__":
    import logging
    import argparse

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    parser = argparse.ArgumentParser(description="Run Styling Workflow v2")
    parser.add_argument(
        "--mode",
        type=str,
        choices=["full", "specification"],
        default="full",
        help="Run mode: 'full' for complete workflow (default), 'specification' for IconAdder+StylingSpec only"
    )
    args = parser.parse_args()

    if args.mode == "specification":
        test_icon_and_spec_only()
    else:
        test_styling_workflow()
