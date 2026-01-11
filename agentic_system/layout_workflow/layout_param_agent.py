import json
from typing import Any, Dict, List, Optional

from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.language_models import BaseChatModel

from core.base_agent import BaseAgent
from agentic_system.layout_workflow.prompts.layout_param_prompt import LAYOUT_PARAM_TASK
from agentic_system.layout_workflow.state import WorkflowState


class LayoutParamAgent(BaseAgent):
    """
    LayoutParamAgent - TLDraw Layout Generator
    """

    def __init__(
        self,
        model: BaseChatModel,
        tools: Optional[List[Any]] = None,
        **kwargs: Any,
    ) -> None:
        """
        Initialize LayoutParamAgent.

        Args:
            model: LLM instance for agent operations
            tools: Optional list of tools (not used in this agent)
            **kwargs: Additional arguments passed to BaseAgent
        """
        super().__init__(
            model=model,
            tools=tools,
            **kwargs
        )

        # Load task prompt
        self.task_prompt = LAYOUT_PARAM_TASK

        print("[LayoutParamAgent] Initialized")
        print("[LayoutParamAgent] - Loaded LayoutParam_task")

    def _prepare_messages(self, state: WorkflowState) -> List:
        """
        Prepare the message list for LLM invocation.

        Args:
            state: Current workflow state with specification

        Returns:
            List of messages for LLM
        """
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
            SystemMessage(content=""),
            HumanMessage(content=human_message_content)
        ]

        return messages

    def _parse_Layout_json(self, llm_output: str) -> Dict[str, Any]:
        """
        Parse LLM output into Layout JSON.

        Args:
            llm_output: Raw LLM output string

        Returns:
            Parsed Layout dictionary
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
            Layout_json = json.loads(output)
            print(f"[LayoutParamAgent] Layout JSON parsed successfully")
            print(f"[LayoutParamAgent] - Elements: {len(Layout_json)}")
            return Layout_json
        except json.JSONDecodeError as e:
            print(f"[LayoutParamAgent] Warning: JSON parse failed: {e}")
            return {"error": "JSON parsing failed", "raw_output": output}

    def run(self, state: WorkflowState) -> WorkflowState:
        """
        Run the LayoutParamAgent to generate final Layout JSON.

        Args:
            state: Current workflow state with specification

        Returns:
            Updated workflow state with Layout_guide
        """
        print("[LayoutParamAgent] Starting Layout JSON generation...")

        # Validate specification exists
        if state.specification is None:
            raise ValueError("Specification is required. Run LayoutSpecAgent first.")

        # Prepare messages
        messages = self._prepare_messages(state)
        print(f"[LayoutParamAgent] Prepared {len(messages)} messages")

        # Invoke LLM
        print("[LayoutParamAgent] Invoking LLM...")
        llm_output = self._model.invoke(messages).content.strip()

        # Parse Layout JSON
        Layout_json = self._parse_Layout_json(llm_output)

        # Update state
        state.update_stage("layout", Layout_json)
        print("[LayoutParamAgent] Layout JSON generation completed")

        # Save to file (always save the final result)
        with open("results/Layout_test.json", 'w', encoding='utf-8') as f:
            json.dump(Layout_json, f, indent=2, ensure_ascii=False)
        print("[LayoutParamAgent] Saved to results/Layout_test.json")

        return state


def test_Layout_param_agent():
    """Test LayoutParamAgent functionality"""
    import os
    import sys
    from pathlib import Path

    # Add project root to path
    project_root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(project_root))

    from core.llm_factory import LLMFactory
    from agentic_system.layout_workflow.state import WorkflowState

    print("=" * 80)
    print("LayoutParamAgent Functionality Test")
    print("=" * 80)

    print("\n[Description]")
    print("LayoutParamAgent converts Specification to final TLDraw Layout JSON.")
    print("- Input: Specification.json + concept_hierarchy_svg.json")
    print("- Output: Layout.json")

    # 1. Create LLM
    print("\n" + "=" * 80)
    print("[Step 1/5] Creating LLM instance")
    print("=" * 80)
    llm = LLMFactory.create(
        model="qwen3-vl-plus",
        model_provider="openai",
        base_url="https://apis.iflow.cn/v1/chat/completions",
        api_key="sk-7c5c6b2de55d5234edafb61f63d9fbd6",
    )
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
    specification_path = "results/layout_specification.json" 
    if not os.path.exists(specification_path):
        print(f"Error: Specification not found: {specification_path}")
        print("Please run LayoutSpecAgent first to generate Specification.")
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
    print("[Step 3/5] Creating LayoutParamAgent")
    print("=" * 80)
    agent = LayoutParamAgent(model=llm)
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
    print("Generating Layout JSON... (this may take 10-30 seconds)")

    result_state = agent.run(state)

    # Save Layout to file (only when running standalone)
    Layout_json = result_state.layout_design
    output_path = "results/Layout_test.json"
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(Layout_json, f, indent=2, ensure_ascii=False)
    print(f"\nTest output saved to: {output_path}")

    # Display summary
    print("\n" + "=" * 80)
    print("[Test Summary]")
    print("=" * 80)
    print("LayoutParamAgent test completed!")
    print("=" * 80)


if __name__ == "__main__":
    # python -m agentic_system.layout_workflow.layout_param_agent
    import logging

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    test_Layout_param_agent()
