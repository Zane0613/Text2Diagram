import json
import logging
from typing import Any, Dict, Optional, List

from langchain_core.language_models import BaseChatModel
from knowledge_search.core.base_agent import BaseAgent
from knowledge_search.utils.playbook_utils import extract_json_from_text, apply_curator_operations

from knowledge_search.prompts.playbook_curator import (
    PLAYBOOK_CURATOR_PROMPT
)

logger = logging.getLogger(__name__)

class PlaybookCuratorAgent(BaseAgent):

    def __init__(self, model: BaseChatModel, **kwargs):
        super().__init__(
            model, 
            system_prompt="", 
            task_prompt=PLAYBOOK_CURATOR_PROMPT, 
            **kwargs
        )

    def run(self, text: str, domain: str, diagram_type: str, img_url: str, reflector_output: Dict, playbook_str: str, next_global_id: int) -> Dict[str, Any]:

        # The prompt expects string input for {reflector_feedback}
        reflector_str = json.dumps(reflector_output, indent=2)

        input_dict = {
            "text": text,
            "domain": domain,
            "diagram_type": diagram_type,
            "reflector_output": reflector_str,
            "current_playbook": playbook_str
        }
        
        # Invoke LLM
        output = self.invoke(input_dict)

        operations_info = self._extract_and_validate_operations(output)
        
        operations = operations_info["operations"]
        print(f"✅ Curator JSON schema validated successfully: {len(operations)} operations")
        print("oprations:", operations)
        
        # Apply operations to playbook
        updated_playbook, next_global_id = apply_curator_operations(
            playbook_str, operations, next_global_id
        )

        return updated_playbook, next_global_id
    
    def _extract_and_validate_operations(
        self,
        response: str
    ) -> Dict[str, Any]:
        """
        Extract and validate operations from curator response.
        
        Args:
            response: The curator's response
            
        Returns:
            Dictionary with 'reasoning' and 'operations' keys
            
        Raises:
            ValueError: If JSON is invalid or missing required fields
        """
        
        # Validate operations structure
        for i, op in enumerate(response["operations"]):

            op_type = op["type"]
            
            # Currently only ADD operations are fully supported
            # Note: You can add support for UPDATE, MERGE, DELETE operations here
            if op_type not in ["ADD", "UPDATE", "MERGE", "DELETE", "CREATE_META"]:
                print(f"Warning: Operation type '{op_type}' may not be fully supported")
            
            # Validate ADD operation structure
            if op_type == "ADD":
                required_fields = {"type", "section", "content"}
                missing_fields = required_fields - set(op.keys())
                if missing_fields:
                    raise ValueError(f"ADD operation {i} missing fields: {list(missing_fields)}")
        
        return response
        

if __name__ == "__main__":
    # Simple test
    pass
