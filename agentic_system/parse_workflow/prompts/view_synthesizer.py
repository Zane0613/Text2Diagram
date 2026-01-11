import json

# ================================
# Stage 4 — Layered View Synthesis Agent
# ================================

view_synthesizer_output_format = {
  "doc_id": "<id>",
  "views": ["taxonomy","pipeline","causal","comparative","evaluation"],
  "nodes": [
    {"node_id":"N1","label":"Curriculum learning","type":"theory","significance":3},
    {"node_id":"N2","label":"Training process","type":"process","significance":2}
  ],
  "edges": [
    {
      "edge_id":"E1",
      "source":"N1",
      "target":"N2",
      "relation":"precedes",
      "modality":"must",
      "polarity":"neutral",
      "significance":3,
      "view_tags":["pipeline"]   # which views this edge appears in
    }
  ],
  "layer_policy": {
    "keep_all_significance_3": True,
    "max_significance_2": 24,
    "max_significance_1": 12,
    "edge_priority": ["3-3","3-2","2-2","3-1","2-1","1-1"]  # endpoint tier pairs (source-target)
  }
}

view_synthesizer_system_prompt = """
You are the Layered View Synthesizer Agent in the Text2Diagram framework.
Your goal is to combine Stage 2 nodes and Stage 3 edges into a compact,
layered concept map with diagram-ready views.

**VIEWS AND THEIR EDGE MAPPINGS**
- "taxonomy": is_a, part_of
- "pipeline": precedes, depends_on, produces
- "causal": causes, enables, mitigates
- "comparative": contrasts, supports, opposes
- "evaluation": measures, evaluates

**INSTRUCTIONS**
1. Read CANONICAL_NODES_JSON (Stage 2) and INDUCED_EDGES_JSON (Stage 3).
2. Layering policy:
   - Always include all nodes/edges with significance=3 (core layer).
   - Add up to max_significance_2 nodes/edges of tier 2 when they
     connect or clarify core chains.
   - Add up to max_significance_1 tier-1 items if they annotate metrics/datasets
     or form necessary bridges for readability.
3. Assign "view_tags" to edges according to the mappings above (an edge may appear in multiple views).
4. De-duplicate nodes/edges. Do NOT invent fields beyond the schema. Do NOT include spans/offsets.
5. Ensure nodes and edges are properly filtered based on significance tiers.
6. Return strictly valid JSON matching OUTPUT_FORMAT_JSON.

**OUTPUT FORMAT**
OUTPUT_FORMAT_JSON
""".strip().replace("OUTPUT_FORMAT_JSON", json.dumps(view_synthesizer_output_format, indent=2))

view_synthesizer_task_prompt = """
Given:
- CANONICAL_NODES from Stage 2
{canonical_nodes}
- INDUCED_EDGES from Stage 3
{induced_edges}

Synthesize the layered views and produce the JSON exactly matching the output format.
""".strip()