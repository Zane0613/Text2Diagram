# -*- coding: utf-8 -*-
"""
Styling Workflow - Orchestrates the complete styling pipeline

Stages:
1. IconAdderAgent - Adds Material Icons to concept nodes
2. StylingDesignerAgent - Generates visual styling (colors, sizes, shapes)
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

from agentic_system.styling_workflow.icon_adder import IconAdderAgent
from agentic_system.styling_workflow.styling_designer import StylingDesignerAgent
from agentic_system.styling_workflow.state import WorkflowState

logger = logging.getLogger(__name__)


class StylingWorkflow:
    """Defines the workflow for styling concept maps."""

    def __init__(self, model: BaseChatModel):
        """
        Initialize the styling workflow with its stages.

        Args:
            model: LLM instance for agent operations
        """
        # Initialize agents for each stage
        self.icon_adder = IconAdderAgent(model=model)
        self.styling_designer = StylingDesignerAgent(model=model)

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
        logger.info("[Stage 1/2] Running IconAdderAgent...")

        # IconAdderAgent expects concept_data in the format from parse_workflow
        # It will add icon URLs to the hierarchy
        updated_hierarchy = self.icon_adder.run(state.hierarchy)

        # Update state
        state.update_stage("hierarchy", updated_hierarchy)

        logger.info("[Stage 1/2] IconAdderAgent completed")
        return state

    def _run_styling_designer(self, state: WorkflowState) -> WorkflowState:
        """
        Stage 2: Generate visual styling for diagram elements

        Args:
            state: Current workflow state

        Returns:
            Updated state with styling guide (JSON format)
        """
        logger.info("[Stage 2/2] Running StylingDesignerAgent...")

        # StylingDesignerAgent generates styling.json
        updated_state = self.styling_designer.run(state)

        logger.info("[Stage 2/2] StylingDesignerAgent completed")
        return updated_state

    def _build_workflow(self):
        """Construct the workflow graph with nodes and edges."""
        workflow = self.workflow

        # Add nodes for each stage
        workflow.add_node("icon_adder", self._run_icon_adder)
        workflow.add_node("styling_designer", self._run_styling_designer)

        # Set entry point
        workflow.set_entry_point("icon_adder")

        # Add edges to connect stages sequentially
        workflow.add_edge("icon_adder", "styling_designer")
        workflow.add_edge("styling_designer", END)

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
        logger.info("Starting Styling Workflow...")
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
        logger.info("Styling Workflow completed successfully!")
        logger.info("=" * 80)
        logger.info("Final stage: %s", result.current_stage)
        logger.info("Output files:")
        logger.info("  - results/concept_hierarchy_svg.json (hierarchy with icons)")
        logger.info("  - results/styling.json (styling guide)")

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

    from agentic_system.styling_workflow.tools.llm_factory import StylingLLMFactory

    print("=" * 80)
    print("Testing Styling Workflow")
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

    # 3. Create workflow
    print("\n[3] Creating StylingWorkflow...")
    workflow = create_styling_workflow(model=llm)
    print("Workflow created")

    # 4. Initialize state
    print("\n[4] Initializing workflow state...")
    initial_state = WorkflowState(hierarchy=hierarchy_data)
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
    print("  - Styling guide: %s" % ('OK' if result_state.styling_guide else 'MISSING'))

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
    print("Styling Workflow test completed successfully!")
    print("=" * 80)


if __name__ == "__main__":
    import logging

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    test_styling_workflow()
