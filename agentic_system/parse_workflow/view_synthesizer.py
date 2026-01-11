import json
import logging
from typing import Any, Dict, Optional

from langchain_core.language_models import BaseChatModel

from core.base_agent import BaseAgent
from agentic_system.parse_workflow.schemas import (
    ConceptMap,
    ConceptNodes,
    ConceptEdges
)
from agentic_system.parse_workflow.prompts.view_synthesizer import (
    view_synthesizer_system_prompt,
    view_synthesizer_task_prompt
)

logger = logging.getLogger(__name__)

class ViewSynthesizerAgent(BaseAgent):
    """
    Agent responsible for synthesizing layered views from nodes and edges.
    """

    def __init__(self, model: BaseChatModel, **kwargs):
        super().__init__(
            model, 
            system_prompt=view_synthesizer_system_prompt, 
            task_prompt=view_synthesizer_task_prompt, 
            **kwargs
        )

    def run(self, concept_nodes: ConceptNodes, concept_edges: ConceptEdges) -> ConceptMap:
        """
        Run the View Synthesizer Agent.

        Args:
            concept_nodes: The canonical concept nodes.
            concept_edges: The semantic relations.

        Returns:
            ConceptMap: The synthesized views.
        """
        logger.info("Running View Synthesizer Agent...")
        
        # Prepare prompt input
        nodes_json = concept_nodes # concept_nodes.model_dump_json(indent=2)
        edges_json = concept_edges # concept_edges.model_dump_json(indent=2)
        
        input_dict = {
            "canonical_nodes": nodes_json,
            "induced_edges": edges_json
        }
        
        # Invoke LLM
        output = self.invoke(input_dict)

        # Validate output using Pydantic
        validated_output = ConceptMap.model_validate(output)
        
        logger.info("View Synthesizer Agent completed successfully.")
        return validated_output

if __name__ == "__main__":
    # Simple test
    pass