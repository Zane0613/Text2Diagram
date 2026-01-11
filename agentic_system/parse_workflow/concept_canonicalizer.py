import json
import logging
from typing import Any, Dict, Optional

from langchain_core.language_models import BaseChatModel

from core.base_agent import BaseAgent
from agentic_system.parse_workflow.schemas import ConceptNodes, DiscourseChunk
from agentic_system.parse_workflow.prompts.concept_canonicalizer import (
    concept_canonicalizer_system_prompt,
    concept_canonicalizer_task_prompt
)

logger = logging.getLogger(__name__)

class ConceptCanonicalizerAgent(BaseAgent):
    """
    Agent responsible for merging entity mentions into canonical concept nodes.
    """

    def __init__(self, model: BaseChatModel, **kwargs):
        super().__init__(
            model, 
            system_prompt=concept_canonicalizer_system_prompt, 
            task_prompt=concept_canonicalizer_task_prompt, 
            **kwargs
        )

    def run(self, discourse_output: DiscourseChunk) -> ConceptNodes:
        """
        Run the Concept Canonicalizer Agent.

        Args:
            discourse_output: The discourse analysis output.

        Returns:
            ConceptNodes: The list of canonical concepts.
        """
        logger.info("Running Concept Canonicalizer Agent...")
        
        # Prepare prompt input
        discourse_json = discourse_output # discourse_output.model_dump_json(indent=2)
        input_dict = {"input_json": discourse_json}

        # Invoke LLM
        output = self.invoke(input_dict)
        
        # Validate output using Pydantic
        validated_output = ConceptNodes.model_validate(output)
        
        logger.info("Concept Canonicalizer Agent completed successfully.")
        return validated_output

if __name__ == "__main__":
    # Simple test
    pass
