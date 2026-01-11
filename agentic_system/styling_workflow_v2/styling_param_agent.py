"""
StylingParamAgent Implementation

Converts the Specification from StylingSpecAgent into final TLDraw-compatible JSON.
This is the second stage of the styling pipeline after StylingSpecAgent.

Input:
    - system_prompt (shared): API description + hierarchy + svg + input_text
    - Specification: Design decisions from StylingSpecAgent
    - StylingParam_task: Task prompt

Output:
    - styling.json: Final TLDraw-compatible styling JSON
"""

import json
from typing import Any, Dict, List, Optional

from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.language_models import BaseChatModel

from core.base_agent import BaseAgent
from agentic_system.styling_workflow_v2.prompts.system_prompt import build_system_prompt
from agentic_system.styling_workflow_v2.prompts.StylingParam_task import STYLING_PARAM_TASK
from agentic_system.styling_workflow_v2.state import WorkflowState


class StylingParamAgent(BaseAgent):
    """
    StylingParamAgent - TLDraw Styling Generator

    Takes the Specification from StylingSpecAgent and generates
    the final TLDraw-compatible styling JSON.
    """

    def __init__(
        self,
        model: BaseChatModel,
        tools: Optional[List[Any]] = None,
        **kwargs: Any,
    ) -> None:
        """
        Initialize StylingParamAgent.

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

        # Load task prompt
        self.task_prompt = STYLING_PARAM_TASK

        print("[StylingParamAgent] Initialized")
        print("[StylingParamAgent] - Loaded StylingParam_task")

    def _prepare_messages(self, state: WorkflowState) -> List:
        """
        Prepare the message list for LLM invocation.

        Args:
            state: Current workflow state with specification

        Returns:
            List of messages for LLM
        """
        # Build shared system prompt with dynamic data
        system_prompt = build_system_prompt(
            hierarchy_data=state.hierarchy,
            input_text=state.input_text or ""
        )

        # Format Specification and Hierarchy as JSON
        specification_json = json.dumps(state.specification, indent=2, ensure_ascii=False)
        hierarchy_json = json.dumps(state.hierarchy, indent=2, ensure_ascii=False)

        # Replace placeholders in task_prompt with actual data
        task_prompt_filled = self.task_prompt.replace(
            "{specification_data}", specification_json
        ).replace(
            "{hierarchy_data}", hierarchy_json
        )

        # Use the filled task_prompt directly as human message
        human_message_content = task_prompt_filled

        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=human_message_content)
        ]

        return messages

    def _parse_styling_json(self, llm_output: str) -> Dict[str, Any]:
        """
        Parse LLM output into styling JSON.

        Args:
            llm_output: Raw LLM output string

        Returns:
            Parsed styling dictionary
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
            styling_json = json.loads(output)
            print(f"[StylingParamAgent] Styling JSON parsed successfully")
            print(f"[StylingParamAgent] - Elements: {len(styling_json)}")
            return styling_json
        except json.JSONDecodeError as e:
            print(f"[StylingParamAgent] Warning: JSON parse failed: {e}")
            return {"error": "JSON parsing failed", "raw_output": output}

    def _postprocess_styling_json(self, styling_json: Dict[str, Any]) -> Dict[str, Any]:
        """
        Post-process styling JSON to extract nested icons as separate nodes.

        Args:
            styling_json: Original styling JSON

        Returns:
            Processed styling JSON with icon nodes extracted
        """
        processed = {}
        icons_extracted = 0

        for node_id, node_data in styling_json.items():
            # Copy original node data
            processed[node_id] = json.loads(json.dumps(node_data))

            # Check for nested icon field
            if isinstance(node_data, dict) and 'props' in node_data:
                props = node_data.get('props', {})
                if 'icon' in props and isinstance(props['icon'], dict):
                    # Extract icon data
                    icon_data = props['icon']

                    # Remove icon from original node's props
                    if 'icon' in processed[node_id]['props']:
                        del processed[node_id]['props']['icon']

                    # Create separate icon node
                    icon_node_id = f"{node_id}_icon"
                    processed[icon_node_id] = icon_data

                    icons_extracted += 1

        if icons_extracted > 0:
            print(f"[StylingParamAgent] Post-processing: extracted {icons_extracted} icons as separate nodes")

        return processed

    def run(self, state: WorkflowState) -> WorkflowState:
        """
        Run the StylingParamAgent to generate final styling JSON.

        Args:
            state: Current workflow state with specification

        Returns:
            Updated workflow state with styling_guide
        """
        print("[StylingParamAgent] Starting styling JSON generation...")

        # Validate specification exists
        if state.specification is None:
            raise ValueError("Specification is required. Run StylingSpecAgent first.")

        # Prepare messages
        messages = self._prepare_messages(state)
        print(f"[StylingParamAgent] Prepared {len(messages)} messages")

        # Invoke LLM
        print("[StylingParamAgent] Invoking LLM...")
        llm_output = self._model.invoke(messages).content.strip()

        # Parse styling JSON
        styling_json = self._parse_styling_json(llm_output)

        # Post-process: extract icons as separate nodes
        if isinstance(styling_json, dict) and 'error' not in styling_json:
            styling_json = self._postprocess_styling_json(styling_json)

        # Update state
        state.update_stage("styling", styling_json)
        print("[StylingParamAgent] Styling JSON generation completed")

        # Save to file (always save the final result)
        with open("results/styling.json", 'w', encoding='utf-8') as f:
            json.dump(styling_json, f, indent=2, ensure_ascii=False)
        print("[StylingParamAgent] Saved to results/styling.json")

        return state


def test_styling_param_agent():
    """Test StylingParamAgent functionality"""
    import os
    import sys
    from pathlib import Path

    # Add project root to path
    project_root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(project_root))

    from agentic_system.styling_workflow_v2.tools.llm_factory import StylingLLMFactory
    from agentic_system.styling_workflow_v2.state import WorkflowState

    print("=" * 80)
    print("StylingParamAgent Functionality Test")
    print("=" * 80)

    print("\n[Description]")
    print("StylingParamAgent converts Specification to final TLDraw styling JSON.")
    print("- Input: Specification.json + concept_hierarchy_svg.json")
    print("- Output: styling.json")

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

    # Load hierarchy
    hierarchy_path = "results/concept_hierarchy_svg.json"
    if not os.path.exists(hierarchy_path):
        hierarchy_path = "results/concept_hierarchy.json"
        print("Warning: concept_hierarchy_svg.json not found, using concept_hierarchy.json")

    if not os.path.exists(hierarchy_path):
        print(f"Error: Hierarchy data not found: {hierarchy_path}")
        return

    with open(hierarchy_path, "r", encoding="utf-8") as f:
        hierarchy_data = json.load(f)
    print(f"Loaded hierarchy: {hierarchy_path}")

    # Load Specification
    specification_path = "results/specification.json"
    if not os.path.exists(specification_path):
        print(f"Error: Specification not found: {specification_path}")
        print("Please run StylingSpecAgent first to generate Specification.")
        return

    with open(specification_path, "r", encoding="utf-8") as f:
        specification_data = json.load(f)
    print(f"Loaded specification: {specification_path}")

    # Load input text if available
    input_text = ""
    input_text_path = "results/input_text.txt"
    if os.path.exists(input_text_path):
        with open(input_text_path, "r", encoding="utf-8") as f:
            input_text = f.read()
        print(f"Loaded input text ({len(input_text)} chars)")

    # 3. Create Agent
    print("\n" + "=" * 80)
    print("[Step 3/5] Creating StylingParamAgent")
    print("=" * 80)
    agent = StylingParamAgent(model=llm)
    print("Agent created")

    # 4. Prepare state
    print("\n" + "=" * 80)
    print("[Step 4/5] Preparing WorkflowState")
    print("=" * 80)
    state = WorkflowState(
        hierarchy=hierarchy_data,
        input_text=input_text,
        specification=specification_data
    )
    print("State prepared")

    # 5. Run Agent
    print("\n" + "=" * 80)
    print("[Step 5/5] Running Agent")
    print("=" * 80)
    print("Generating styling JSON... (this may take 10-30 seconds)")

    result_state = agent.run(state)

    # Save styling to file (only when running standalone)
    styling_json = result_state.styling_guide
    output_path = "results/styling_test.json"
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(styling_json, f, indent=2, ensure_ascii=False)
    print(f"\nTest output saved to: {output_path}")

    # Display summary
    print("\n" + "=" * 80)
    print("[Test Summary]")
    print("=" * 80)
    print("StylingParamAgent test completed!")
    if isinstance(styling_json, dict) and 'error' not in styling_json:
        print(f"  - Elements: {len(styling_json)}")
        # Count element types
        frames_bg = [k for k in styling_json.keys() if k.endswith('_bg')]
        frames_title = [k for k in styling_json.keys() if k.endswith('_title')]
        nodes = [k for k in styling_json.keys() if k.startswith('N') and not k.endswith('_icon')]
        icons = [k for k in styling_json.keys() if k.endswith('_icon')]
        print(f"  - Frame backgrounds: {len(frames_bg)}")
        print(f"  - Frame titles: {len(frames_title)}")
        print(f"  - Nodes: {len(nodes)}")
        print(f"  - Icons: {len(icons)}")
    print(f"  - Output: results/styling.json")
    print("=" * 80)


if __name__ == "__main__":
    # python -m agentic_system.styling_workflow_v2.styling_param_agent
    import logging

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    test_styling_param_agent()
