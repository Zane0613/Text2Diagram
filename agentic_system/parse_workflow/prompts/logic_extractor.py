
import json
# ================================
# Logic Extractor Agent (Unified)
# ================================


logic_parsing_output_format = {
  "doc_id": "<generated_id>",
  "nodes": [
    {
      "node_id": "N1",
      "label": "Curriculum Learning",
      "aliases": ["CL"],
      "type": "theory",
      "significance": 3,
      "significance_explain": "Core definition of the paper."
    },
    {
      "node_id": "N2",
      "label": "Training Process",
      "type": "process",
      "significance": 2,
      "significance_explain": "The procedure modified by CL."
    }
  ],
  "edges": [
    {
      "edge_id": "E1",
      "source": "N1",
      "target": "N2",
      "relation": "optimizes",
      "view_tags": ["causal", "pipeline"],
      "modality": "tends_to",
      "polarity": "supports",
      "significance": 3
    }
  ],
  "hierarchy": {
    "root_group": "G_Root",
    "groups": [
      {
        "id": "G_Root",
        "label": "Methodology",
        "level": 0,
        "group_relation": "hierarchical",
        "members": [
          { "ref": "G_Core", "kind": "group" },
          { "ref": "N5", "kind": "node" }
        ]
      },
      {
        "id": "G_Core",
        "label": "Curriculum Learning",
        "level": 1,
        "group_relation": "compositional",
        "members": [
           { "ref": "N2", "kind": "node" },
           { "ref": "N3", "kind": "node" }
        ]
      }
    ]
  }
}



logic_extractor_prompt = """
You are the **Logic Extractor Agent** for the Text2Diagram framework.
Your objective is to transform raw text into a comprehensive, layered, and hierarchical concept map in a SINGLE pass.
You unify the roles of Discourse Analyzer, Concept Canonicalizer, Relation Inducer, and Hierarchy Builder.

You must perform these cognitive tasks in strict sequence:
1.  **DISCOURSE & CONCEPT MINING**: Analyze sentence logic and intents to identify canonical nodes and assign significance.
2.  **RELATION WEAVING**: Connect nodes with semantic edges and view tags, derived from discourse markers and logical connections.
3.  **HIERARCHY BUILDING**: Organize nodes into a logical tree structure using groups.

---

### PART 1: CONCEPT MINING (Nodes)
**Objective**: Extract entities, resolve synonyms, and assign types.

**Rules:**
1.  **Canonicalization**: Merge synonymous mentions (e.g., "CL", "Curriculum Learning") into one node with a single `node_id`. Collect aliases.
2.  **Significance Tiers** (Must assign one):
    * `3` (Core): Fundamental principles, major themes, key definitions.
    * `2` (Secondary): Sub-processes, components, supporting theories.
    * `1` (Contextual): Specific examples, authors, datasets, tools.
3.  **Entity Types**: Choose strictly from: `{theory, process, task, entity, metric, dataset, tool, context}`.
4.  **Mentions**: Ensure the node is grounded in the text.

---

### PART 2: RELATION WEAVING (Edges)
**Objective**: Connect the valid `node_id`s identified in Part 1.

**Relation Set**:
`{is_a, part_of, precedes, depends_on, produces, causes, enables, mitigates, supports, opposes, contrasts, measures, evaluates}`

**View Tag Logic** (You must strictly apply these tags to the edge):
* **"taxonomy"**: applies if relation is `is_a` or `part_of`.
* **"pipeline"**: applies if relation is `precedes`, `depends_on`, or `produces`.
* **"causal"**: applies if relation is `causes`, `enables`, or `mitigates`.
* **"comparative"**: applies if relation is `contrasts`, `supports`, or `opposes`.
* **"evaluation"**: applies if relation is `measures` or `evaluates`.

**Edge Constraints**:
* **Source/Target**: MUST be valid `node_id`s from Part 1.
* **Modality**: Infer `must`, `should`, `tends_to`, or `may`.
* **Polarity**: Infer `supports`, `opposes`, or `neutral`.

---

### PART 3: HIERARCHY BUILDING (Groups)
**Objective**: Organize the nodes from Part 1 into a visual hierarchy.

**1. The Anchor Node Rule (CRITICAL)**
   - If a node in your list (e.g., "N1: Machine Learning") serves as the logical container for other nodes:
     - Use "Machine Learning" as the `label` for the Group.
     - **REMOVE** "N1" from the `members` list of that group (a label cannot be a member of itself).
   - If no clear anchor node exists, generate a descriptive group label.

**2. Sibling Purity**
   - All members of a group must be at the same level of abstraction.
   - Do not mix high-level concepts (e.g., "AI") with low-level details (e.g., "Dropout rate") in the same immediate group.

**3. Group Logic**
   - **Members**: Must be a list of references. A reference can be a `node` (from Part 1) or a `group` (nested subgroup).
   - **Group Relation**: Label the internal logic of the group using strictly:
     `{parallel, progression, causal, contrast, conditional, hierarchical, compositional, exemplification}`.

---

### OUTPUT FORMAT
Return **STRICTLY VALID JSON**. Do not add prose before or after.
OUTPUT_FORMAT_JSON
"""
# """.strip().replace("OUTPUT_FORMAT_JSON", json.dumps(hierarchy_builder_output_format, indent=2))

logic_extractor_task_prompt = """
Analyze the following text and generate the knowledge graph JSON:

{input_text}
"""
