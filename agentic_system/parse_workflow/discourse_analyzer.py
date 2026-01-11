import json
import logging
from typing import Any, Dict, Optional

from langchain_core.language_models import BaseChatModel

from core.base_agent import BaseAgent
from agentic_system.parse_workflow.schemas import DiscourseChunk
from agentic_system.parse_workflow.prompts.discourse_analyzer import (
    discourse_analyzer_system_prompt,
    discourse_analyzer_task_prompt
)
from agentic_system.parse_workflow.tools.text_segmentation import text_segmentation_tool

logger = logging.getLogger(__name__)

class DiscourseAnalyzerAgent(BaseAgent):
    """
    Agent responsible for analyzing discourse structure in the input text.
    It segments text into sentences and identifies intents, entities, and cue tokens.
    """

    def __init__(self, model: BaseChatModel, **kwargs):
        super().__init__(
            model, 
            system_prompt=discourse_analyzer_system_prompt, 
            task_prompt=discourse_analyzer_task_prompt, 
            **kwargs
        )

    def run(self, text: str) -> DiscourseChunk:
        """
        Run the Discourse Analyzer Agent.
        
        Args:
            text: The text to analyze.
            
        Returns:
            DiscourseChunk: The analyzed discourse structure.
        """
        logger.info("Running Discourse Analyzer Agent...")
        
        # Pre-process text
        segmented_json = text_segmentation_tool.invoke({"text": text})
        
        # Prepare prompt input
        input_dict = {"input_text": json.dumps(segmented_json, indent=2)}
        
        # Invoke LLM
        output = self.invoke(input_dict)
        
        # Validate output using Pydantic
        validated_output = DiscourseChunk.model_validate(output)
        
        logger.info("Discourse Analyzer Agent completed successfully.")
        return validated_output

if __name__ == "__main__":
    # Simple test
    # python -m agentic_system.parse_workflow.discourse_analyzer
    from core.llm_factory import LLMFactory
    from config.loader import load_config

    config = load_config(config_name="test", config_module="config")
    model = LLMFactory.from_config(config.llm)
    agent = DiscourseAnalyzerAgent(model)
    with open(f"{config.data_dir}/input_text.txt", "r") as f:
        text = f.read()
    result = agent.run(text)
    print(result)
    with open(f"{config.data_dir}/discourse_analyzer_output.json", "w") as f:
        json.dump(result.model_dump(), f, indent=2)