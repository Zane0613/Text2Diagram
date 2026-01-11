"""
StylingSpecAgent Implementation

Analyzes input data and generates a design Specification.
This is the first stage of the styling pipeline after IconAdder.

Input:
    - system_prompt (shared): API description + hierarchy + svg + input_text
    - styleDesignKnowledge: Design knowledge base
    - DesignPrinciples: Design principles
    - StylingSpec_task: Task prompt

Output:
    - Specification (JSON): Design decisions and strategies
"""

import json
from typing import Any, Dict, List, Optional

from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.language_models import BaseChatModel

from core.base_agent import BaseAgent
from agentic_system.styling_workflow_v2.prompts.system_prompt import build_system_prompt
from agentic_system.styling_workflow_v2.prompts.styleDesignKnowledge import STYLE_DESIGN_KNOWLEDGE
from agentic_system.styling_workflow_v2.prompts.DesignPrinciples import DESIGN_PRINCIPLES
from agentic_system.styling_workflow_v2.prompts.StylingSpec_task import STYLING_SPEC_TASK
from agentic_system.styling_workflow_v2.state import WorkflowState


class StylingSpecAgent(BaseAgent):
    """
    StylingSpecAgent - Design Specification Generator

    Analyzes the concept hierarchy and generates a design Specification
    containing chart type selection, color palette, visual hierarchy,
    and styling strategies.
    """

    def __init__(
        self,
        model: BaseChatModel,
        tools: Optional[List[Any]] = None,
        **kwargs: Any,
    ) -> None:
        """
        Initialize StylingSpecAgent.

        Args:
            model: LLM instance for agent operations
            tools: Optional list of tools (not used in this agent)
            **kwargs: Additional arguments passed to BaseAgent
        """
        super().__init__(
            model=model,
            tools=tools,
            exclude_think=kwargs.get("exclude_think", False),
            **kwargs
        )

        # Load prompt components
        self.style_design_knowledge = STYLE_DESIGN_KNOWLEDGE
        self.design_principles = DESIGN_PRINCIPLES
        self.task_prompt = STYLING_SPEC_TASK

        print("[StylingSpecAgent] Initialized")
        print("[StylingSpecAgent] - Loaded styleDesignKnowledge")
        print("[StylingSpecAgent] - Loaded DesignPrinciples")
        print("[StylingSpecAgent] - Loaded StylingSpec_task")

    def _prepare_messages(self, state: WorkflowState) -> List:
        """
        Prepare the message list for LLM invocation.

        Args:
            state: Current workflow state

        Returns:
            List of messages for LLM
        """
        # Build shared system prompt with dynamic data
        system_prompt = build_system_prompt(
            hierarchy_data=state.hierarchy,
            input_text=state.input_text or ""
        )

        # Combine all prompt components for the human message
        human_message_content = f"""
{self.style_design_knowledge}

{self.design_principles}

{self.task_prompt}
"""

        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=human_message_content)
        ]

        return messages

    def _parse_specification(self, llm_output: str) -> Dict[str, Any]:
        """
        Parse LLM output into Specification JSON.

        Args:
            llm_output: Raw LLM output string

        Returns:
            Parsed Specification dictionary
        """
        # Remove possible code block markers
        output = llm_output.strip()
        if output.startswith("```"):
            lines = output.split("\n")
            start_idx = 1
            if lines[0].strip().lower() in ["```json", "```"]:
                start_idx = 1

            end_idx = len(lines) - 1
            for i in range(len(lines) - 1, -1, -1):
                if lines[i].strip().startswith("```"):
                    end_idx = i
                    break

            output = "\n".join(lines[start_idx:end_idx])

        # Parse JSON
        try:
            specification = json.loads(output)
            print(f"[StylingSpecAgent] Specification parsed successfully")
            return specification
        except json.JSONDecodeError as e:
            print(f"[StylingSpecAgent] Warning: JSON parse failed: {e}")
            return {"error": "JSON parsing failed", "raw_output": output}

    def run(self, state: WorkflowState) -> WorkflowState:
        """
        Run the StylingSpecAgent to generate a design Specification.

        Args:
            state: Current workflow state with hierarchy data

        Returns:
            Updated workflow state with specification
        """
        print("[StylingSpecAgent] Starting Specification generation...")

        # Prepare messages
        messages = self._prepare_messages(state)
        print(f"[StylingSpecAgent] Prepared {len(messages)} messages")

        # Invoke LLM
        print("[StylingSpecAgent] Invoking LLM...")
        llm_output = self._model.invoke(messages).content.strip()

        # Parse Specification
        specification = self._parse_specification(llm_output)

        # Update state
        state.update_stage("specification", specification)
        print("[StylingSpecAgent] Specification generation completed")

        return state


def test_styling_spec_agent():
    """Test StylingSpecAgent functionality"""
    import os
    import sys
    from pathlib import Path

    # Add project root to path
    project_root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(project_root))

    from agentic_system.styling_workflow_v2.tools.llm_factory import StylingLLMFactory
    from agentic_system.styling_workflow_v2.state import WorkflowState

    print("=" * 80)
    print("StylingSpecAgent Functionality Test")
    print("=" * 80)

    print("\n[Description]")
    print("StylingSpecAgent generates a design Specification from concept hierarchy.")
    print("- Input: concept_hierarchy_svg.json (with icons)")
    print("- Output: Specification.json (design decisions)")

    # 1. Create LLM
    print("\n" + "=" * 80)
    print("[Step 1/5] Creating LLM instance")
    print("=" * 80)
    llm = StylingLLMFactory.create_default()
    print("LLM created successfully")

    # 2. Load test data
    print("\n" + "=" * 80)
    print("[Step 2/5] Loading input data")
    print("=" * 80)
    hierarchy_path = "results/concept_hierarchy_svg.json"
    if not os.path.exists(hierarchy_path):
        hierarchy_path = "results/concept_hierarchy.json"
        print("Warning: concept_hierarchy_svg.json not found, using concept_hierarchy.json")

    if not os.path.exists(hierarchy_path):
        print(f"Error: Test data not found: {hierarchy_path}")
        return

    with open(hierarchy_path, "r", encoding="utf-8") as f:
        hierarchy_data = json.load(f)

    print(f"Loaded: {hierarchy_path}")
    print(f"  - Groups: {len(hierarchy_data.get('groups', []))}")

    # Load input text if available
    input_text = ""
    input_text_path = "results/input_text.txt"
    if os.path.exists(input_text_path):
        with open(input_text_path, "r", encoding="utf-8") as f:
            input_text = f.read()
        print(f"  - Input text loaded ({len(input_text)} chars)")

    # 3. Create Agent
    print("\n" + "=" * 80)
    print("[Step 3/5] Creating StylingSpecAgent")
    print("=" * 80)
    agent = StylingSpecAgent(model=llm)
    print("Agent created")

    # 4. Prepare state
    print("\n" + "=" * 80)
    print("[Step 4/5] Preparing WorkflowState")
    print("=" * 80)
    state = WorkflowState(
        hierarchy=hierarchy_data,
        input_text=input_text
    )
    print("State prepared")

    # 5. Run Agent
    print("\n" + "=" * 80)
    print("[Step 5/5] Running Agent")
    print("=" * 80)
    print("Generating Specification... (this may take 10-30 seconds)")

    result_state = agent.run(state)

    # Save Specification to file (only when running standalone)
    specification = result_state.specification
    output_path = "results/specification.json"
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(specification, f, indent=2, ensure_ascii=False)
    print(f"\nSpecification saved to: {output_path}")

    # Display summary
    print("\n" + "=" * 80)
    print("[Test Summary]")
    print("=" * 80)
    print("StylingSpecAgent test completed!")
    print(f"  - Output: {output_path}")
    if isinstance(specification, dict) and 'error' not in specification:
        print(f"  - Specification keys: {list(specification.keys())}")
    print("=" * 80)


if __name__ == "__main__":
    # python -m agentic_system.styling_workflow_v2.styling_spec_agent
    import logging

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    test_styling_spec_agent()
