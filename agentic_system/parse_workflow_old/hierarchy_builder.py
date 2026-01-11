import json
import logging
from typing import Any, Dict, Optional

from langchain_core.language_models import BaseChatModel
from pydantic import ValidationError

from core.base_agent import BaseAgent
from agentic_system.parse_workflow.schemas import ConceptHierarchy, ConceptMap
from agentic_system.parse_workflow.prompts.hierarchy_builder import (
    hierarchy_builder_system_prompt,
    hierarchy_builder_task_prompt
)

logger = logging.getLogger(__name__)

class HierarchyBuilderAgent(BaseAgent):
    """
    Agent responsible for building hierarchical groups from the concept map.
    """

    def __init__(self, model: BaseChatModel, **kwargs):
        super().__init__(
            model, 
            system_prompt=hierarchy_builder_system_prompt, 
            task_prompt=hierarchy_builder_task_prompt, 
            **kwargs
        )

    def run(self, concept_map: ConceptMap) -> ConceptHierarchy:
        """
        Run the Hierarchy Builder Agent.

        Args:
            concept_map: The synthesized concept map.

        Returns:
            ConceptHierarchy: The built hierarchy.
        """
        logger.info("Running Hierarchy Builder Agent...")
        
        # Prepare prompt input
        concept_map_json = concept_map # concept_map.model_dump_json(indent=2)
        
        input_dict = {
            "input_json": concept_map_json
        }
        
        # Invoke LLM
        output = self.invoke(input_dict)
        
        # Validate output using Pydantic
        try:
            validated_output = ConceptHierarchy.model_validate(output)

            # Additional semantic validation: filter groups with invalid member refs
            valid_refs = {node["node_id"] for node in concept_map["nodes"]}
            group_ids = {group.id for group in validated_output.groups}
            valid_refs.update(group_ids)
            
            valid_groups = []
            for group in validated_output.groups:
                # Filter valid members
                valid_members = [
                    member for member in group.members
                    if member.ref in valid_refs
                ]
                
                if valid_members:
                    group.members = valid_members
                    
                    # Filter valid relations (source/target must be in members)
                    member_refs = {m.ref for m in valid_members}
                    valid_relations = [
                        rel for rel in group.relations
                        if rel.source in member_refs and rel.target in member_refs
                    ]
                    group.relations = valid_relations
                    
                    valid_groups.append(group)
                else:
                    logger.warning(f"Group {group.id} has no valid members, removing.")
            
            invalid_count = len(validated_output.groups) - len(valid_groups)
            if invalid_count > 0:
                logger.warning(f"Filtered {invalid_count} groups with invalid members.")
            
            validated_output.groups = valid_groups
            
        except ValidationError as e:
            logger.error(f"Validation failed: {e}")
            raise
        
        logger.info("Hierarchy Builder Agent completed successfully.")
        return validated_output

if __name__ == "__main__":
    # Simple test
    pass
