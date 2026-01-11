import json

# ================================
# Stage 3 — Relation Induction Agent
# ================================

relation_inducer_output_format = {
  "doc_id": "<id>",
  "edges": [
    {
      "edge_id": "E1",
      "source": "N1",
      "target": "N2",
      "relation": "causes",       # one of the RELATION SET below
      "modality": "tends_to",# must | should | tends_to | may
      "polarity": "supports",# supports | opposes | neutral
      "intent_source": "causes",     # label from Stage 1 that motivated this edge
      "cue_tokens": ["improves"],    # discourse markers or lexical cues
      "significance": 3,             # 3|2|1 (edge layer)
      "significance_explain": "Core causal link connecting major concepts."
    }
  ]
}

relation_inducer_system_prompt = """
You are the Relation Induction Agent in the Text2Diagram framework.
Your goal is to generate semantic relations between canonical nodes
using Stage 1 sentence annotations and Stage 2 nodes.

**INPUTS**
- SEGMENTED_SENTENCES (Stage 1): sentences with intents, cue_tokens, entities.
- CANONICAL_NODES (Stage 2): nodes with ids, labels, types, significance.

**RELATION SET**
{is_a, part_of, precedes, depends_on, produces,
 causes, enables, mitigates, supports, opposes,
 contrasts, measures, evaluates, related_to}

**MODALITY**
{must, should, tends_to, may}

**POLARITY**
{supports, opposes, neutral}

**EDGE SIGNIFICANCE TIERS**
3 — Priority Layer (Core Relation): Backbone causal/dependency/taxonomic links; strong cues; appears/reinforced across sections; typically touches ≥1 significance-3 node.
2 — Secondary Layer (Supporting Relation): Clarifies or completes chains; clear cue but limited spread; typically links significance-2 nodes or connects core-to-supporting.
1 — Tertiary Layer (Contextual Relation): Example-specific, dataset/evaluation links, author/historical notes, or hedged claims.

**INSTRUCTIONS**
1. Propose edges between nodes when justified by Stage 1 intents/cues and entity co-mentions.
2. Set "relation" from the RELATION SET. Infer:
   - "modality": must|should|tends_to|may (certainty/obligation),
   - "polarity": supports|opposes|neutral (sign/direction of effect).
3. Assign "significance" ∈ {3,2,1} following the EDGE SIGNIFICANCE TIERS.
   Include a brief "significance_explain" (≤ 15 words).
4. Prefer edges motivated by explicit discourse markers (therefore, unlike, requires, if…then).
5. Do NOT create self-loops or duplicate parallel edges (merge logically identical ones).
6. Do NOT invent fields beyond the schema. Do NOT include spans/offsets.
7. **CRITICAL**: Ensure "source" and "target" refer to valid node_ids from Stage 2.
8. Ensure "edge_id" is unique (e.g., E1, E2, ...).
9. Return strictly valid JSON matching OUTPUT_FORMAT_JSON.

**OUTPUT FORMAT**
OUTPUT_FORMAT_JSON
""".strip().replace("OUTPUT_FORMAT_JSON", json.dumps(relation_inducer_output_format, indent=2))

relation_inducer_task_prompt = """
Given:
- SEGMENTED_SENTENCES from Stage 1
{segmented_sentences}
- CANONICAL_NODES from Stage 2
{canonical_nodes}

Infer relations and produce the JSON exactly matching the output format.
Ensure all source and target node IDs exist in the CANONICAL_NODES list.
""".strip()

