import sys
from unittest.mock import MagicMock, patch
import pytest

# Mock spacy
sys.modules["spacy"] = MagicMock()

print("Importing schemas...")
from agentic_system.parse_workflow.schemas import (
    RelationInducerInput, RelationInducerOutput, RelationEdge,
    ConceptCanonicalizerOutput, ConceptNode, DiscourseChunk, DiscourseSentence
)
print("Importing RelationInducerAgent...")
from agentic_system.parse_workflow.relation_inducer import RelationInducerAgent
print("Imports done.")

class MockLLM:
    def __init__(self, response_content):
        self.response_content = response_content

    def invoke(self, *args, **kwargs):
        return MagicMock(content=self.response_content)

def test_relation_inducer_validation():
    """Test that RelationInducerAgent filters out edges with non-existent nodes."""
    
    # Setup input data
    discourse_output = DiscourseChunk(sentences=[])
    concept_nodes = ConceptCanonicalizerOutput(
        doc_id="test",
        nodes=[
            ConceptNode(node_id="c1", label="Concept 1", aliases=[], type="entity", mentions=[], definition_source=[], significance=1, significance_explain=""),
            ConceptNode(node_id="c2", label="Concept 2", aliases=[], type="entity", mentions=[], definition_source=[], significance=1, significance_explain="")
        ]
    )
    
    input_data = RelationInducerInput(
        discourse_output=discourse_output,
        concept_nodes=concept_nodes
    )
    
    # Mock LLM response with one valid edge and one invalid edge
    valid_edge = {
        "edge_id": "e1", "source": "c1", "target": "c2", "relation": "related_to", 
        "modality": "asserted", "polarity": "positive", "intent_source": "s1", 
        "cue_tokens": [], "significance": 1, "significance_explain": ""
    }
    invalid_edge = {
        "edge_id": "e2", "source": "c1", "target": "c999", "relation": "related_to", 
        "modality": "asserted", "polarity": "positive", "intent_source": "s1", 
        "cue_tokens": [], "significance": 1, "significance_explain": ""
    }
    
    response_json = f'{{"doc_id": "test", "edges": [{str(valid_edge).replace(chr(39), chr(34))}, {str(invalid_edge).replace(chr(39), chr(34))}]}}'
    
    mock_llm = MagicMock()
    mock_llm.invoke.return_value = MagicMock(content=response_json)
    
    agent = RelationInducerAgent(model=mock_llm)
    
    # Run agent
    output = agent.run(input_data)
    
    # Verify only valid edge remains
    assert len(output.edges) == 1
    assert output.edges[0].edge_id == "e1"
    assert output.edges[0].target == "c2"

if __name__ == "__main__":
    try:
        print("Running test_relation_inducer_validation...")
        test_relation_inducer_validation()
        print("PASS")
    except Exception as e:
        print(f"Test failed: {e}")
        import traceback
        traceback.print_exc()
