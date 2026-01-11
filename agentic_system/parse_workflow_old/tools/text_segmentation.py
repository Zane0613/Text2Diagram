"""
Text segmentation tool for discourse analysis.
Provides sentence segmentation using spaCy with fallback to simple splitting.
"""

import logging
from typing import List, Dict, Any
from pydantic import BaseModel, Field
from langchain_core.tools import StructuredTool

logger = logging.getLogger(__name__)


class TextSegmentationInput(BaseModel):
    """Input schema for text segmentation tool."""
    text: str = Field(..., description="The text to segment into sentences")


class TextSegmentationOutput(BaseModel):
    """Output schema for text segmentation tool."""
    sentences: List[str] = Field(..., description="List of segmented sentences")


def segment_text_into_sentences(text: str) -> Dict[str, List[str]]:
    """
    Segment text into sentences using spaCy with fallback to simple splitting.
    
    Args:
        text: The input text to segment
        
    Returns:
        Dictionary with 'sentences' key containing list of sentence strings
    """
    try:
        import spacy
        nlp = spacy.load("en_core_web_sm")
        doc = nlp(text)
        sentences = [sent.text.strip() for sent in doc.sents]
        logger.info(f"Segmented text into {len(sentences)} sentences using spaCy")
    except ImportError:
        logger.warning("spaCy not found, falling back to simple splitting.")
        sentences = [s.strip() for s in text.split(".") if s.strip()]
    except OSError:
        logger.warning("spaCy model 'en_core_web_sm' not found, falling back to simple splitting.")
        sentences = [s.strip() for s in text.split(".") if s.strip()]
    
    return {"sentences": sentences}


# Create the structured tool
text_segmentation_tool = StructuredTool.from_function(
    func=segment_text_into_sentences,
    name="text_segmentation",
    description=(
        "Segments input text into individual sentences. "
        "Uses spaCy's sentence tokenizer when available, "
        "otherwise falls back to simple period-based splitting. "
        "Useful for preprocessing text before discourse analysis."
    ),
    args_schema=TextSegmentationInput,
    return_direct=False
)


if __name__ == "__main__":
    # Test the tool
    # python -m agentic_system.parse_workflow.tools.text_segmentation
    test_text = "Hello world. This is a test. Another sentence here."
    result = segment_text_into_sentences(test_text)
    print(f"Segmented {len(result['sentences'])} sentences:")
    for i, sent in enumerate(result['sentences'], 1):
        print(f"  {i}. {sent}")

    # usage case of text_segmentation_tool
    result = text_segmentation_tool.invoke({"text": test_text})
    print(result)