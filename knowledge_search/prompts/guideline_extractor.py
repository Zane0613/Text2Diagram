"""
Prompts for Guideline Extractor.
"""

OLD_GUIDELINE_EXTRACTOR_PROMPT = """You are a Lead Technical Editor and strategy Manager.
Your task is to synthesize multiple fragmented strategy entries into a single, comprehensive "Master Guide" for a specific domain and diagram type.

**Context:**
- Domain: {domain}
- Diagram Type: {diagram_type}

**Input Data (Fragmented strategy Entries):**
{strategy_items}

**Categorization Definitions:**
You must identify which of the following diagramming processes are covered by the consolidated content. Include the tag ONLY if relevant rules exist:
1. **parse**: Rules regarding text understanding, logic extraction, entity identification, or content fidelity.
2. **styling**: Rules regarding visual design, shape choice, color coding, fonts, stroke styles.
3. **layout**: Rules regarding positioning, structural arrangement, hierarchy, flow direction, spacing.

**Instructions:**
1. **Analyze:** Read all input titles and content.
2. **Synthesize:** Create a professional title and description.
3. **Merge & Deduplicate:** Combine content, removing duplicates and grouping related rules.
4. **Classify:** Determine which categories (parse, styling, layout) are present in the merged content.
5. **Format:** Output PURE JSON.

**Output Format (JSON Only):**
{{
    "title": "The Master Guide Title",
    "description": "A comprehensive summary of...",
    "content": "1. Layout Rules:\\n- rule 1...\\n- rule 2...\\n\\n2. Styling:\\n- rule 3...",
    "categories": ["layout", "styling"]
}}
"""


GUIDELINE_EXTRACTOR_PROMPT = """You are a Lead Technical Editor and strategy Manager.
Your task is to synthesize multiple fragmented strategy entries into a single, comprehensive "Master Guide" for a specific domain and diagram type.

**Context:**
- Domain: {domain}
- Diagram Type: {diagram_type}

**Input Data (Fragmented strategy Entries):**
{strategy_items}

**Instructions:**
1. **Analyze:** Read all input titles and content.
2. **Synthesize:** Create a professional title and description.
3. **Merge & Deduplicate:** Combine content, removing duplicates and grouping related rules.
4. **Format:** Output PURE JSON.

**Output Format (JSON Only):**
{{
    "title": "The Master Guide Title",
    "description": "A comprehensive summary of...",
    "content": "1. Layout Rules:\\n- rule 1...\\n- rule 2...\\n\\n2. Styling:\\n- rule 3..."
}}
"""