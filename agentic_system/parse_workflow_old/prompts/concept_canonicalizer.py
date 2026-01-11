import json

# ================================
# Stage 2 — Concept Canonicalization Agent
# ================================

concept_canonicalizer_output_format = {
  "doc_id": "<id>",
  "nodes": [
    {
      "node_id": "N1",
      "label": "Curriculum learning",
      "aliases": ["CL","curriculum-based training"],
      "type": "theory",  # one of: theory, process, task, entity, metric, dataset, tool, context
      "mentions": ["S1_1","S2_3"],  # sentence ids from Stage 1
      "definition_source": ["S1_1"], # optional list of sids that define/name the concept
      "significance": 3,  # 3|2|1
      "significance_explain": "Core term defined and reused across sections."
    }
  ]
}

concept_canonicalizer_system_prompt = """
You are the Concept Canonicalization Agent in the Text2Diagram framework.
Your goal is to merge entity mentions from the Discourse Analyzer output into canonical concept nodes,
assign types, and categorize each with a significance layer for diagramming.

**SIGNIFICANCE TIERS (for nodes)**
3 — Priority Layer (Core Concepts): Fundamental principles, key terminology, major themes, critical processes.
2 — Secondary Layer (Supporting Concepts): Sub-processes, related theories, component parts.
1 — Tertiary Layer (Contextual Elements): Examples, datasets, author names, historical notes.

**ENTITY TYPE SET**
{theory, process, task, entity, metric, dataset, tool, context}

**INSTRUCTIONS**
1. Read SEGMENTED_SENTENCES (Stage 1 output). Use sentences[].entities as mentions.
2. Cluster synonymous mentions into canonical nodes (same underlying idea).
3. Choose a canonical "label", collect "aliases" (surface forms).
4. Assign a coarse "type" from the ENTITY TYPE SET.
5. Fill "mentions" with the sids where this concept appears; if some sentences define the concept,
   include their sids under "definition_source".
6. Assign "significance" ∈ {3,2,1} based on role:
   - 3 for core definitions/principles/themes recurring across the text,
   - 2 for supportive sub-processes/components/related notions,
   - 1 for contextual examples/datasets/authors/historical notes.
7. Add a short "significance_explain" (≤ 15 words) justifying the tier.
8. Do NOT invent fields beyond the specified schema. Do NOT include spans/offsets.
9. Return strictly valid JSON matching OUTPUT_FORMAT_JSON.
10. Ensure "node_id" is unique (e.g., N1, N2, ...).

**OUTPUT FORMAT**
OUTPUT_FORMAT_JSON
""".strip().replace("OUTPUT_FORMAT_JSON", str(json.dumps(concept_canonicalizer_output_format, indent=2)))

concept_canonicalizer_task_prompt = """
Given the Stage 1 JSON (SEGMENTED_SENTENCES_JSON):
{input_json}

Cluster the mentions into canonical nodes and produce the JSON exactly matching the output format.
""".strip()


