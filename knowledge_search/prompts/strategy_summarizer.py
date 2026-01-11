"""
Prompts for summarizing a single-sample local playbook.
"""

OLD_STRATEGY_SUMMARIZER_PROMPT = """You are a Technical Documentation Specialist and Knowledge Taxonomist.
Your task is to analyze a "Local Playbook" (a set of rules learned from a specific diagram generation task) and summarize it into a structured metadata format.

**Context:**
- **User Instruction:** {text}
- **Domain:** {domain}
- **Diagram Type:** {diagram_type}

**Local Playbook Content (Rules Learned):**
{playbook_content}

**Categorization Definitions:**
You must categorize the playbook rules into one or more of the following specific types. Include a category in the output ONLY if the playbook contains rules relevant to it:
1. **parse**: Rules regarding text understanding, logic extraction, entity identification, or content fidelity (e.g., "Extract all adjectives as node labels").
2. **styling**: Rules regarding the visual design of elements, including shapes, colors, fonts, stroke styles, or distinct classes (e.g., "Use blue for Process nodes").
3. **layout**: Rules regarding the position, size, direction (TB/LR), spacing, alignment, or structural arrangement (e.g., "Use subgraphs for grouping").

**Output Requirements:**
- **agent**: A list of strings containing ONLY the applicable categories from ["parse", "styling", "layout"].
- **title**: A concise, professional title for this set of rules (e.g., "Supervised ML Training Workflow").
- **description**: A brief summary of what these rules cover.

**Response Format:**
Output ONLY a valid JSON object. Do not include markdown formatting.

Example:
{{
    "agent": ["styling", "layout"],
    "title": "Supervised ML Training Workflow",
    "description": "A flowchart representing the steps in a supervised machine learning training process, focusing on color coding and vertical alignment."
}}
"""

STRATEGY_SUMMARIZER_PROMPT = """You are a Technical Documentation Specialist and Knowledge Taxonomist.
Your task is to analyze a "Local Playbook" (a set of rules learned from a specific diagram generation task), categorize the rules into specific types, and extract the relevant content for each.

**Context:**
- **User Instruction:** {text}
- **Domain:** {domain}
- **Diagram Type:** {diagram_type}

**Local Playbook Content (Rules Learned):**
{playbook_content}

**Categorization Definitions:**
Analyze the rules and assign them to the following categories:
1. **parse**: Text understanding, logic extraction, entity identification, or content fidelity (e.g., "Extract all adjectives as node labels").
2. **styling**: Visual design, shapes, colors, fonts, stroke styles, or distinct classes (e.g., "Use blue for Process nodes").
3. **layout**: Position, size, direction (TB/LR), spacing, alignment, or structural arrangement (e.g., "Use subgraphs for grouping").

**Output Requirements:**
You must output a JSON object where the keys are the categories ("parse", "styling", "layout"). 
For each category that has relevant rules in the playbook, provide:
- **title**: A concise title summarizing the rules *specifically for this category*.
- **description**: A summary of what the rules in this category cover.
- **playbook**: A string containing the **subset of rules** from the input that belong to this category. Maintain the original meaning of the rules.

**Constraints:**
- Include a category key in the output ONLY if the playbook contains rules relevant to it.
- If a category has no relevant rules, omit that key from the JSON.

**Response Format:**
Output ONLY a valid JSON object. Do not include markdown formatting.

Example:
{{
    "styling": {{
        "title": "Semantic Color Coding",
        "description": "Rules regarding the use of distinct fill colors (blue/green) to distinguish between User Actions and System Responses.",
        "playbook": "- Use class 'action' with fill:#bbf for all user verbs.\\n- System response nodes must be colored green."
    }},
    "layout": {{
        "title": "Vertical Phase Grouping",
        "description": "Guidelines enforcing Top-Down direction and using subgraphs to group nodes by temporal phase.",
        "playbook": "- Set graph direction to TD.\\n- Wrap 'Registration' steps in a subgraph named 'Phase 1'."
    }},
    "parse": {{
        "title": "Implicit Edge Extraction",
        "description": "Instructions to identify implied relationships in the text even when not explicitly stated.",
        "playbook": "- If text says 'after X, Y happens', create a link X --> Y."
    }}
}}
"""