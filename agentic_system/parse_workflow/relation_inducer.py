import json
import logging
from typing import Any, Dict, Optional

from langchain_core.language_models import BaseChatModel
from pydantic import ValidationError

from core.base_agent import BaseAgent
from agentic_system.parse_workflow.schemas import (
    ConceptEdges, 
    ConceptNodes, 
    DiscourseChunk
)
from agentic_system.parse_workflow.prompts.relation_inducer import (
    relation_inducer_system_prompt,
    relation_inducer_task_prompt
)

logger = logging.getLogger(__name__)

class RelationInducerAgent(BaseAgent):
    """
    Agent responsible for generating semantic relations between canonical nodes.
    """

    def __init__(self, model: BaseChatModel, **kwargs):
        super().__init__(
            model, 
            system_prompt=relation_inducer_system_prompt, 
            task_prompt=relation_inducer_task_prompt, 
            **kwargs
        )

    def run(self, discourse_output: DiscourseChunk, concept_nodes: ConceptNodes) -> ConceptEdges:
        """
        Run the Relation Inducer Agent.

        Args:
            discourse_output: The discourse analysis output.
            concept_nodes: The canonical concept nodes.

        Returns:
            ConceptEdges: The list of semantic relations.
        """
        logger.info("Running Relation Inducer Agent...")
        
        # Prepare prompt input
        discourse_json = discourse_output # discourse_output.model_dump_json(indent=2)
        concepts_json = concept_nodes # concept_nodes.model_dump_json(indent=2)
        
        input_dict = {
            "segmented_sentences": discourse_json,
            "canonical_nodes": concepts_json
        }
        
        # Invoke LLM
        output = self.invoke(input_dict)
        
        # Validate output using Pydantic - this will automatically filter invalid edges
        # because Pydantic will raise ValidationError if required fields are missing
        try:
            validated_output = ConceptEdges.model_validate(output)
            
            # Additional semantic validation: filter edges with non-existent nodes
            valid_node_ids = {node["node_id"] for node in concept_nodes["nodes"]}
            valid_edges = [
                edge for edge in validated_output.edges
                if edge.source in valid_node_ids and edge.target in valid_node_ids
            ]
            
            invalid_count = len(validated_output.edges) - len(valid_edges)
            if invalid_count > 0:
                logger.warning(f"Filtered {invalid_count} edges with invalid node references.")
            
            validated_output.edges = valid_edges
            
        except ValidationError as e:
            logger.error(f"Validation failed: {e}")
            raise
        
        logger.info("Relation Inducer Agent completed successfully.")
        return validated_output

if __name__ == "__main__":
    # Simple test
    pass
