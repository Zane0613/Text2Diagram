"""
Prompts for Principle Synthesis (Meta-Cognition).
"""

OLD_PRINCIPLE_SYNTHESIZER_PROMPT = """You are a Lead Design Philosopher and Systems Thinker.
Your task is to analyze a collection of specific knowledge guides from various domains and distill them into high-level **Universal Principles (Meta-Cognition)** for diagramming.

**Context:**
- Scope: General Diagramming and Data Visualization (Cross-Domain)
- Goal: Create a set of "First Principles" that apply regardless of the specific topic or diagram type.

**Input Materials (Collection of Specific Knowledge Guides):**
{all_knowledge}

**Categorization Definitions:**
For each principle, you MUST identify which aspect(s) of the diagram generation process it governs. Use ONLY the following tags:
1. **parse**: Principles regarding text understanding, logic extraction, entity identification, or content fidelity (e.g., "Semantic accuracy first").
2. **styling**: Principles regarding visual design, shape choice, color coding, fonts, or aesthetic consistency (e.g., "Use color to imply meaning").
3. **layout**: Principles regarding positioning, structural arrangement, hierarchy, flow direction, or spacing (e.g., "Spatial proximity implies relationship").

**Instructions:**
1. **Analyze:** Read the specific rules from different domains.
2. **Abstract:** Identify recurring themes.
3. **Synthesize:** Formulate 3-5 core principles.
4. **Classify:** Tag each principle with the relevant categories (parse, styling, layout).
5. **Format:** Output PURE JSON.

**Output Structure:**
{{
  "principles": [
    {{
      "title": "Visual Hierarchy of Data",
      "description": "Arrange elements to visually communicate their importance and relationship.",
      "content": "The spatial arrangement and visual weight of elements should directly reflect the logical hierarchy of the data...",
      "categories": ["layout", "styling"]
    }}
  ]
}}
"""

PRINCIPLE_SYNTHESIZER_PROMPT = """You are a Lead Design Philosopher and Systems Thinker.
Your task is to analyze a collection of specific knowledge guides from various domains and distill them into high-level **Universal Principles (Meta-Cognition)** for diagramming.

**Context:**
- Scope: General Diagramming and Data Visualization (Cross-Domain)
- Goal: Create a set of "First Principles" that apply regardless of the specific topic or diagram type.

**Input Materials (Collection of Specific Knowledge Guides):**
{all_knowledge}

**Instructions:**
1. **Analyze:** Read the specific rules from different domains.
2. **Abstract:** Identify recurring themes.
3. **Synthesize:** Formulate core principles.
4. **Format:** Output PURE JSON.

**Output Structure:**
{{
  "principles": [
    {{
      "title": "Visual Hierarchy of Data",
      "description": "Arrange elements to visually communicate their importance and relationship.",
      "content": "The spatial arrangement and visual weight of elements should directly reflect the logical hierarchy of the data..."
    }}
  ]
}}
"""