"""
StylingParam Task Prompt

Defines the task for StylingParamAgent to convert Specification design strategy
into TLDraw-compatible element styling JSON.
"""

STYLING_PARAM_TASK = """
================================================================================
# StylingParamAgent Task: Convert Specification to Element Styling
================================================================================

## Your Mission

**Execute** the Specification's design decisions by generating TLDraw-compatible styling
parameters for every element in the diagram.

**Your Role**: You are the **executor**, not the designer.
- StylingSpecAgent has already done the design thinking and created the Specification
- Your job is to **faithfully translate** the Specification into concrete TLDraw parameters
- Extract styling rules from Specification's `description` fields and apply them to each element

**Your job is to:**
1. **Extract** TLDraw parameter values from Specification's description fields
2. **Apply** these values to each element based on its type/level/significance
3. **Generate** complete TLDraw-compatible JSON for all elements
4. **Validate** all values against TLDraw API enums (no invalid values allowed)

================================================================================
# Input Data
================================================================================

You receive TWO inputs:

## 1. Specification (Design Strategy)

The Specification contains 5 design principles with specific decisions:

```json
{specification_data}
```

### Specification Field Reference

**⚠️ Important: Each principle has two types of fields**
1. **Key-Value fields**: Strategy name or specific value (e.g., `visual_tone`, `primary_color`)
2. **Description field**: **Most important!** Contains specific TLDraw parameter execution instructions

| Principle | Key-Value Fields | Description Field (Core Execution Instruction Source) |
|-----------|------------------|-------------------------------------------------------|
| `visual_tone_principle` | `visual_tone`: tone name | **Including but not limited to**: `fill`, `dash`, `font`, `opacity`, `align`, color saturation preferences, visual rhythm, border treatments, text styling, **and other parameters that define visual tone** |
| `hierarchy_principle` | `hierarchy_strategy`: hierarchy strategy name | **Including but not limited to**: `size` for each level, `fill` for each significance, `color`/`labelColor` intensity mapping, `dash` style differentiation, `font` size implications, **and other visual means to express hierarchy** |
| `color_principle` | `color_strategy`, `primary_color`, `accent_color` | **Including but not limited to**: `color` assignment for each group, `labelColor` rules, `fill` coordination with color, arrow/connector colors, color contrast, color harmony, **and other color-related decisions** |
| `shape_principle` | `shape_vocabulary`, `shape_mapping` | **Including but not limited to**: `geo` assignment for each node type, default shape for unmapped types, `w`/`h` ratio preferences, shape consistency rules, **and other shape-related design** |
| `density_principle` | `abstraction_level`, `icon_usage` | **Including but not limited to**: `size` choices, `fill` visual weight, icon visibility rules, text display/truncation rules, visual breathing room, **and other density control methods** |
| `detailed_comments` | — | Overall design vision, supplementary design guidance, special considerations |

### 🎯 Execution Key Points

**Description field is your main instruction source!** You need to:
1. **Carefully read** the `description` field of each principle
2. **Extract** TLDraw parameter instructions (e.g., `fill=solid`, `size=xl`, `color=blue`)
3. **Think deeply**: Parameters mentioned in description are just basics, think about what other related TLDraw parameters can help achieve the design intent
4. **Apply comprehensively**: Apply instructions from multiple principles to each element

## 2. Concept Hierarchy (with Icons)

The hierarchy data structure with icon URLs:

```json
{hierarchy_data}
```

================================================================================
# Specification Execution Guide
================================================================================

## 🎯 Your Core Task: Execute the Specification's Design Decisions

The Specification was created by StylingSpecAgent who has already done the **design thinking**.
Your job is to **faithfully execute** the design decisions for every element.

**You are an executor, not a re-designer!**

- Specification contains **specific styling instructions** in each `description` field
- Extract the TLDraw parameter values from the descriptions
- Apply them consistently to each element
- Do NOT override or re-interpret the design decisions

## How to Execute Specification

### Step 1: Extract Styling Rules from Specification Descriptions

Each principle's `description` field contains specific TLDraw parameters. **Carefully read and extract, including but not limited to:**

**From `visual_tone_principle.description`:**
- Basic extraction: `fill=`, `dash=`, `font=`, `opacity=`, `align=`
- **Think deeply**: What other parameters can embody this visual tone? E.g., color saturation choices, border thickness implications, overall visual rhythm
- Application scope: Globally applicable to all elements

**From `hierarchy_principle.description`:**
- Basic extraction: `size=` per level/significance, `fill=` rules, color intensity rules
- **Think deeply**: What else can express hierarchy? E.g., `labelColor` contrast, `dash` solid/dashed to distinguish importance, font size implications
- Application scope: Apply based on element's level and significance

**From `color_principle.description`:**
- Basic extraction: specific color assignments per group (e.g., "G_Root uses blue")
- **Think deeply**: How does color coordinate with other params? E.g., color appears stronger with `fill=solid`, softer with `fill=semi`; color contrast of adjacent elements
- Application scope: Assign colors by group and node type

**From `shape_principle.description`:**
- Basic extraction: `geo=` per node type (e.g., "theory→ellipse, tool→rectangle")
- **Think deeply**: What other shape considerations? E.g., `w`/`h` aspect ratio, shape-content semantic association, shape selection for special emphasis
- Application scope: Apply based on node's `type` field

**From `density_principle.description`:**
- Basic extraction: icon visibility rules, size choices, text display rules
- **Think deeply**: What other density control methods? E.g., `fill=none` to reduce visual weight, text truncation rules, visual breathing room
- Application scope: Apply based on significance and overall density strategy

### Step 2: Apply to Each Element

For each element in the hierarchy:
1. Determine element type (root, group_bg, group_title, leaf_node, icon)
2. Look up applicable rules from Specification descriptions
3. Generate TLDraw parameters following the Specification's instructions
4. Validate against TLDraw API enums

### Step 3: Handle Unspecified Details

If Specification doesn't specify something explicitly:
- Use **reasonable defaults** that align with the overall design tone
- Maintain **consistency** with similar elements
- Ensure **TLDraw API compliance**

## Example: Executing Specification Instructions

If `visual_tone_principle.description` says:
```
"Use fill=solid for important nodes, fill=semi for secondary.
Use dash=solid. Use font=serif. Prefer colors: blue, grey, violet."
```

**Execute exactly:**
- Important nodes (significance=3): `fill: "solid"`
- Secondary nodes (significance≤2): `fill: "semi"`
- All elements: `dash: "solid"`, `font: "serif"`
- Color palette: blue, grey, violet (as specified)

If `color_principle.description` says:
```
"G_Root uses color=blue. G_Applications uses color=green. G_Components uses color=violet."
```

**Execute exactly:**
- G_Root elements: `color: "blue"`
- G_Applications elements: `color: "green"`
- G_Components elements: `color: "violet"`

## Key Mindset

✅ **DO**: Extract and execute Specification's specific instructions
✅ **DO**: Apply parameters exactly as specified in descriptions
✅ **DO**: Use reasonable defaults for unspecified details
✅ **DO**: Validate all values against TLDraw API enums

❌ **DON'T**: Re-design or override Specification's decisions
❌ **DON'T**: Ignore the description fields
❌ **DON'T**: Use values outside TLDraw API enums

================================================================================
# Element Processing Rules (Output Format)
================================================================================

Below are the **output format templates** for each element type.
The actual VALUES (color, size, fill, etc.) should be **extracted from Specification descriptions**.

## A. Root Node (e.g., `G_AI`)

The central concept - apply styling from `hierarchy_principle.description` for root/level-0:

```json
"<root_group_id>": {
  "type": "geo",
  "rotation": 0,
  "opacity": 1,
  "props": {
    "geo": "<from Specification shape_principle>",
    "color": "<from Specification color_principle>",
    "labelColor": "<contrast: white for dark colors, black for light>",
    "fill": "<from Specification hierarchy_principle for root>",
    "dash": "<from Specification visual_tone_principle>",
    "size": "<from Specification hierarchy_principle for root>",
    "font": "<from Specification visual_tone_principle>",
    "text": "<root_group_label from hierarchy>",
    "align": "middle",
    "verticalAlign": "middle"
  }
}
```

## B. Group Background (e.g., `frame_G_Apps_bg`)

Visual container - styling from Specification's color_principle and visual_tone_principle:

```json
"frame_<group_id>_bg": {
  "type": "geo",
  "rotation": 0,
  "opacity": 1,
  "props": {
    "geo": "rectangle",
    "color": "<from Specification color_principle for this group>",
    "labelColor": "<contrast color>",
    "fill": "<from Specification, typically semi or none for backgrounds>",
    "dash": "<from Specification visual_tone_principle>",
    "size": "<from Specification hierarchy_principle for this level>",
    "font": "<from Specification visual_tone_principle>",
    "text": "",  // ⚠️ MUST be empty string for backgrounds
    "align": "middle",
    "verticalAlign": "middle"
  }
}
```

**Critical**: `text` MUST be empty string `""` for background containers.

## C. Group Title (e.g., `frame_G_Apps_title`)

Displays the group's label:

```json
"frame_<group_id>_title": {
  "type": "geo",
  "rotation": 0,
  "opacity": 1,
  "props": {
    "geo": "rectangle",
    "color": "<same as corresponding _bg>",
    "labelColor": "<contrast color>",
    "fill": "none",
    "dash": "<from Specification visual_tone_principle>",
    "size": "<from Specification hierarchy_principle>",
    "font": "<from Specification visual_tone_principle>",
    "text": "<group_label from hierarchy>",
    "align": "middle",
    "verticalAlign": "middle"
  }
}
```

## D. Leaf Node (e.g., `N1`, `N2`)

Individual concept nodes - apply all Specification principles:

```json
"<node_id>": {
  "type": "geo",
  "rotation": 0,
  "opacity": 1,
  "props": {
    "geo": "<from Specification shape_principle.shape_mapping by node type>",
    "color": "<from Specification color_principle for parent group>",
    "labelColor": "<contrast color>",
    "fill": "<from Specification hierarchy_principle by significance>",
    "dash": "<from Specification visual_tone_principle>",
    "size": "<from Specification hierarchy_principle by significance>",
    "font": "<from Specification visual_tone_principle>",
    "text": "<node_label from hierarchy>",
    "align": "middle",
    "verticalAlign": "middle"
  }
}
```

## E. Icon Entry (e.g., `N1_icon`)

**Only for nodes with `svg` field** - apply Specification's density_principle.icon_usage:

```json
"<node_id>_icon": {
  "src": "<EXACT svg URL from hierarchy - must match character-for-character>",
  "size": "<from Specification density_principle>",
  "color": "<typically lighter/darker variant of node color>"
}
```

**Icon Rules**:
1. Only add icon for nodes that have `svg` field in hierarchy input
2. `src` must be EXACTLY identical to input `node.svg` value - no modifications!
3. Never add icon for root nodes or group frames
4. Check `density_principle.description` for when to include icons (e.g., "only for significance >= 2")

================================================================================
# Color Contrast Guidelines
================================================================================

Choose `labelColor` based on background:

| Element Fill | Primary Color | labelColor |
|--------------|---------------|------------|
| `solid` | dark (blue, violet, red) | `white` |
| `solid` | light (yellow, light-green, light-blue) | `black` |
| `semi` | any | Match the `color` field |
| `none` | any | Match the `color` field |

================================================================================
# ⚠️ TLDraw API Constraints (NON-NEGOTIABLE)
================================================================================

All styling values MUST use these exact enum values. Invalid values will crash the renderer!

**Colors** (for `color`, `labelColor`, icon `color`):
`black` | `grey` | `light-violet` | `violet` | `blue` | `light-blue` | `yellow` | `orange` | `green` | `light-green` | `light-red` | `red` | `white`

**Shapes** (for `geo`):
`rectangle` | `ellipse` | `triangle` | `diamond` | `pentagon` | `hexagon` | `octagon` | `star` | `cloud`

**Fills** (for `fill`):
`none` | `semi` | `solid` | `pattern`

**Dashes** (for `dash`):
`draw` | `solid` | `dashed` | `dotted`

**Sizes** (for `size`, icon `size`):
`s` | `m` | `l` | `xl`

**Fonts** (for `font`):
`draw` | `sans` | `serif` | `mono`

**Alignments** (for `align`, `verticalAlign`):
`start` | `middle` | `end`

🚫 **Forbidden values** (will cause errors):
- `purple` → use `violet`
- `pink` → use `light-red`
- `circle` → use `ellipse`
- `square` → use `rectangle`
- `center`/`left`/`right` → use `start`/`middle`/`end`
- `transparent` → use `none`
- Any hex colors (#fff) or rgb() values

================================================================================
# Output Format
================================================================================

Output **pure JSON only** — no markdown, no explanations.

```json
{
  "<root_id>": { "type": "geo", "rotation": 0, "opacity": 1, "props": {...} },
  "frame_<group_id>_bg": { "type": "geo", "rotation": 0, "opacity": 1, "props": {...} },
  "frame_<group_id>_title": { "type": "geo", "rotation": 0, "opacity": 1, "props": {...} },
  "<node_id>": { "type": "geo", "rotation": 0, "opacity": 1, "props": {...} },
  "<node_id>_icon": { "src": "...", "size": "...", "color": "..." }
}
```

## Required Elements

1. **Root node**: The `root_group` from hierarchy
2. **Group frames**: For each group with `level >= 1`:
   - `frame_<group_id>_bg` (background, text="")
   - `frame_<group_id>_title` (title with label)
3. **Leaf nodes**: All nodes from members with `kind: "node"`
4. **Icons**: `<node_id>_icon` for nodes with `svg` field

================================================================================
# Pre-Output Checklist
================================================================================

Before outputting, verify ALL items:

### Format Check
- [ ] Output is pure JSON (no markdown code blocks, no explanatory text)
- [ ] JSON syntax is valid and parseable

### Element Completeness
- [ ] Contains root node
- [ ] Each group (level >= 1) has BOTH `_bg` and `_title` elements
- [ ] Contains all leaf nodes from input
- [ ] Contains icon entries for all nodes with `svg` field

### Field Completeness
- [ ] Every element has: type, rotation, opacity, props
- [ ] Every props has: geo, color, labelColor, fill, dash, size, font, text, align, verticalAlign
- [ ] `type` = "geo", `rotation` = 0, `opacity` = 1
- [ ] `align` = "middle", `verticalAlign` = "middle"

### Enum Validation (TLDraw API Compliance)
- [ ] `color`/`labelColor`: black, grey, light-violet, violet, blue, light-blue, yellow, orange, green, light-green, light-red, red, white
- [ ] `geo`: rectangle, ellipse, triangle, diamond, pentagon, hexagon, octagon, star, cloud
- [ ] `fill`: none, semi, solid, pattern
- [ ] `dash`: draw, solid, dashed, dotted
- [ ] `size`: s, m, l, xl
- [ ] `font`: draw, sans, serif, mono

### Icon Check
- [ ] All nodes with `svg` have corresponding `<node_id>_icon` entry
- [ ] `icon.src` is EXACTLY identical to input `node.svg` (no modifications)
- [ ] `icon.size` is one of: s, m, l, xl
- [ ] `icon.color` uses TLDraw color enum
- [ ] No icons for root node or group frames

### Group Frame Check
- [ ] All `_bg` elements have `text: ""`
- [ ] All `_title` elements have correct group label in `text`

================================================================================
# Start Output
================================================================================

Now, based on the Specification design strategy and hierarchy data, output pure JSON
Element Styling (no other content):
"""

__all__ = [
    'STYLING_PARAM_TASK',
]
