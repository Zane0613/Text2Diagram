import json
import logging
from typing import Any, Dict, List

from langchain_core.language_models import BaseChatModel
from knowledge_search.core.base_agent import BaseAgent

from knowledge_search.prompts.principle_synthesizer import (
    PRINCIPLE_SYNTHESIZER_PROMPT
)

logger = logging.getLogger(__name__)

class PrincipleSynthesizerAgent(BaseAgent):
    """
    Agent responsible for abstracting specific knowledge into general principles.
    """

    def __init__(self, model: BaseChatModel, **kwargs):
        super().__init__(
            model, 
            system_prompt="You are a strict JSON output generator for high-level abstractions.", 
            task_prompt=PRINCIPLE_SYNTHESIZER_PROMPT, 
            **kwargs
        )

    def run(self, knowledge_entries: List[Dict]) -> Dict[str, Any]:
        # 1. Prepare input text
        knowledge_text_blocks = []
        for idx, entry in enumerate(knowledge_entries):
            domains = ",".join(entry["tags"].get("domain", ["General"]))
            types = ",".join(entry["tags"].get("diagram_type", ["General"]))
            
            block = (
                f"--- Guide {idx+1} [Source: {domains} | {types}] ---\n"
                f"Title: {entry.get('title')}\n"
                f"Content: {entry.get('content')}\n"
            )
            knowledge_text_blocks.append(block)
        
        combined_knowledge = "\n".join(knowledge_text_blocks)

        # 2. Invoke LLM
        input_dict = {
            "all_knowledge": combined_knowledge
        }
        
        output = self.invoke(input_dict)

        # 3. Parse JSON
        return output
