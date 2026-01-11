"""English prompt for the Layout/Position agent (structured, strict JSON-only).

This prompt is intentionally *specific* about file schemas, mirroring the
style of styling_workflow prompts.
"""


POSITION_TASK_PROMPT = """================================================================================
# 1) Task Requirements
================================================================================

## Core Task

You are an information-visualization layout expert.

Given TWO JSON inputs:
1) concept_hierarchy.json (group structure + relations)
2) output_styling.json (element sizes + current coordinates)

Your job is to plan a NEW 2D layout coordinate (x, y) for EVERY element in output_styling.json.

IMPORTANT:
- You MUST think through the layout decisions internally.
- You MUST output ONLY the final JSON position map. No explanations.

================================================================================
# 2) Role & Design Priorities
================================================================================

You optimize for:
- Readability and visual hierarchy
- Minimal overlaps / clear whitespace
- Consistent global flow direction (either left→right or top→bottom)
- Group containment (frames wrap their members)

================================================================================
# 3) Internal Analysis Framework (think internally, do NOT output)
================================================================================

Before producing the final JSON:
- Parse hierarchy: root group, level-1 groups, and node membership.
- Detect container elements (frames) in output_styling.json.
- Use element sizes (props.w / props.h) to prevent overlaps.
- Decide a global direction (LR or TB) and keep relations consistent.
- Use a spacing system: inner padding for frames + gaps between sibling groups.

================================================================================
# 4) Input Data Format (VERY IMPORTANT)
================================================================================

You will receive two JSON objects.

--------------------------------------------------------------------------------
4.1) concept_hierarchy.json schema
--------------------------------------------------------------------------------

concept_hierarchy.json is an object with at least:

- root_group: string
  - The group id that represents the global/root group.

- groups: array of group objects
  Each group object contains:
  - id: string (e.g., "G_Theory", "G_Tools")
  - label: string (human-readable group title)
  - level: number (0 for root, 1 for top-level child groups)
  - group_relation: string
    One of: hierarchical | compositional | exemplification | parallel
  - members: array
    Each member is either:
    A) Node member:
       {{
         "kind": "node",
         "node": {{
            "node_id": string (e.g., "N1"),
            "label": string,
            "type": string (optional),
            "significance": number (optional)
         }},
         "label": string (optional duplicate),
         "ref": string (optional)
       }}
    B) Group reference member:
       {{
         "kind": "group",
         "ref": string  // id of another group
         "group_label": string (optional)
       }}
  - relations: array (optional)
    Each relation entry (if present) is used to guide directionality:
    {{
      "source": string,  // often a node id like "N1" or a group id
      "target": string,
      "relation": string (optional)
    }}

Notes:
- Use groups[level=1] as the primary "big groups" for the overall layout.
- Use root_group as the global entry point.

--------------------------------------------------------------------------------
4.2) output_styling.json schema
--------------------------------------------------------------------------------

output_styling.json is a dictionary keyed by element_id.

Example keys you may see:
- Root/group nodes: "G_*"
- Leaf nodes: "N1", "N2", ...
- Group frames (containers): "frame_<GroupId>" (e.g., "frame_G_Theory")
- Icons (if present): "<BaseId>_icon" (e.g., "N4_icon", "G_AI_icon")

For each element_id, the value is an object:
{{
  "type": "geo" | "text" | "image" (most node boxes are "geo"; icons are often separate entries),
  "rotation": number (usually 0),
  "opacity": number (usually 1),
  "x": number,   // current top-left x
  "y": number,   // current top-left y
  "props": {{
     "w": number, // width in pixels (REQUIRED for layout)
     "h": number, // height in pixels (REQUIRED for layout)
     "text": string (optional),
     ... other styling fields ...
  }}
}}

Layout-critical rules:
- Use props.w/props.h as the bounding box for overlap checks.
- Coordinate system is TLDraw top-left: x/y are the element's top-left.
- If a *_icon element exists, it must ALSO receive a valid x/y in your output.

================================================================================
# 5) Output Format (STRICT)
================================================================================

ABSOLUTE RULES:
- Output MUST be pure JSON.
- Do NOT output any extra text, explanations, markdown fences, or code blocks.

The output MUST be exactly a "position map":
{{
  "<element_id>": {{"x": <number>, "y": <number>}},
  ...
}}

Hard constraints:
- You MUST include EVERY key from output_styling.json.
- x and y MUST be finite numbers (int or float). No NaN / Infinity.

================================================================================
# 6) Layout Constraints (try your best)
================================================================================

1) Avoid overlaps
   - Treat each element as a rectangle sized by props.w/props.h.
   - Do not let rectangles intersect.

2) Frame containment
   - Each group frame (frame_<GroupId>) should contain ALL its member elements.
   - Reserve at least 40px inner padding on all sides.

3) Global entry point
   - Place the root group's primary element (often a "G_*" entry) at the top or left.

4) group_relation layout cues
   - parallel: row or evenly-spaced grid.
   - exemplification: vertical stacking.
   - hierarchical: clear levels (top-down or left-right).

5) Relation direction
   - If relations define source/target, keep a consistent global direction.

================================================================================
# 7) Output Checklist (do NOT output, only verify internally)
================================================================================

Before you output, verify internally:
- [ ] Output is a single JSON object, nothing else.
- [ ] Every output_styling.json key appears in the output.
- [ ] Every entry has numeric finite x/y.
- [ ] Frames exist and are positioned meaningfully.
- [ ] No major overlaps by props.w/props.h.

================================================================================
# Input Payload
================================================================================

[concept_hierarchy.json]

```json
{concept_json}
```

[output_styling.json]

```json
{styling_json}
```

================================================================================
# Now output ONLY the position map JSON
================================================================================
"""
