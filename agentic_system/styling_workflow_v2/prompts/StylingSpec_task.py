"""
StylingSpec Task Prompt

Defines the task for StylingSpecAgent to generate a design Specification
based on the 5 design principles.
"""

STYLING_SPEC_TASK = """
================================================================================
# StylingSpecAgent Task: Generate Design Specification
================================================================================

## Your Mission

Analyze the input content (original text, concept hierarchy, and icons) and create
a comprehensive design Specification based on the **5 Design Principles** provided.

## How to Work

1. **Study the Input**: Carefully read the original text, understand the logical
   structure from the concept hierarchy, and note which nodes have icons (svg field).

2. **Apply Design Principles**: For each of the 5 principles, select or create a
   strategy that best fits the content. You may reference the "Example Options
   (including but not limited to)" provided, but you are free to create your own strategies.

3. **Write Design Instructions (NOT Justifications)**: For each principle's `description` field:
   - ❌ DON'T explain WHY you chose the strategy (e.g., "This tone fits because...")
   - ✅ DO explain HOW to implement the strategy using TLDraw styling parameters
   - **Think deeply**: Each description template lists some relevant TLDraw params, but these are just starting points — you should think creatively about what OTHER styling aspects are relevant for this principle
   - **Including but not limited to**: The description should include the suggested params AND any other styling considerations you think are important
   - The description should be comprehensive, actionable styling instructions that downstream agents can follow

4. **Provide Holistic Commentary**: In the detailed_comments section, describe the
   overall design vision and any additional aesthetic considerations.

================================================================================
# Output: Specification.json
================================================================================

Output a valid JSON object with the following structure:

```json
{
  "styling_design_principle": {
    "visual_tone_principle": {
      "visual_tone": "<your_choice>",
      "description": "<Describe HOW to achieve this tone. Including but not limited to: `fill` style, `dash` style, `font` choice, `opacity` levels, color saturation preferences, `align` preferences, visual rhythm rules, border treatments, text styling, and any other styling aspects that define this tone's visual character>"
    },
    "hierarchy_principle": {
      "hierarchy_strategy": "<your_choice>",
      "description": "<Describe HOW to show hierarchy visually. Including but not limited to: `size` progression per level, `fill` rules per significance, `color`/`labelColor` intensity mapping, `dash` style for different importance levels, `font` size implications, visual weight distribution, and any other params that communicate hierarchy>"
    },
    "color_principle": {
      "color_strategy": "<your_choice>",
      "primary_color": "<main TLDraw color>",
      "accent_color": "<secondary TLDraw color>",
      "description": "<Describe HOW to apply colors throughout the diagram. Including but not limited to: `color` assignments per group/node type, `labelColor` rules, `fill` color behavior (solid vs semi), arrow/connector colors, color contrast rules, color harmony considerations, and any other color-related styling decisions>"
    },
    "shape_principle": {
      "shape_vocabulary": "<your_choice>",
      "shape_mapping": {
        "<node_type_1>": "<TLDraw geo>",
        "<node_type_2>": "<TLDraw geo>"
      },
      "description": "<Describe HOW to use shapes semantically. Including but not limited to: `geo` assignments per node type, default shape for unmapped types, `w`/`h` ratio preferences, shape consistency rules, when to deviate from mapping, and any other shape-related design decisions>"
    },
    "density_principle": {
      "abstraction_level": "<your_choice>",
      "icon_usage": "<when and how to use icons>",
      "description": "<Describe HOW to control visual density and detail level. Including but not limited to: `size` choices for density control, `fill` choices for visual weight, icon visibility rules, text display/truncation rules, visual breathing room guidelines, and any other params affecting information density>"
    },
    "detailed_comments": {
      "Source_A_StylingDesignAgent_generated": "<overall diagram vision + aesthetic notes + supplementary design guidance>",
      "Source_B_StylingReflector_Summary": ""
    }
  }
}
```

## Field Guidelines

### 5 Principles (Required)

| Principle | Key Fields | Description: Including but not limited to (Think Deeply!) |
|-----------|------------|----------------------------------------------------------|
| `visual_tone_principle` | `visual_tone`, `description` | `fill`, `dash`, `font`, `opacity`, `align`, color saturation, visual rhythm, border treatments, text styling, **+ other style elements you consider relevant** |
| `hierarchy_principle` | `hierarchy_strategy`, `description` | `size` per level, `fill` per significance, `color`/`labelColor` intensity, `dash` style, `font` implications, **+ other ways to express hierarchy** |
| `color_principle` | `color_strategy`, `primary_color`, `accent_color`, `description` | `color` per group, `labelColor`, `fill` behavior, arrow colors, color contrast, color harmony, **+ other color-related decisions** |
| `shape_principle` | `shape_vocabulary`, `shape_mapping`, `description` | `geo` per type, default shape, `w`/`h` ratios, shape consistency, **+ other shape-related design** |
| `density_principle` | `abstraction_level`, `icon_usage`, `description` | `size`, `fill` weight, icon visibility, text rules, breathing room, **+ other density control methods** |

### detailed_comments (Required)

- **Source_A_StylingDesignAgent_generated**: Write your holistic design vision here:
  - Overall description of the diagram's aesthetic direction
  - Supplementary design guidance beyond the 5 principles
  - Special considerations (e.g., emphasis points, visual flow, breathing room)
  - Any creative touches that enhance beauty and clarity

- **Source_B_StylingReflector_Summary**: Leave empty (`""`) - will be filled by downstream agent

## TLDraw Constraints (Must Follow)

**Available Colors**: `black`, `grey`, `light-violet`, `violet`, `blue`, `light-blue`,
`yellow`, `orange`, `green`, `light-green`, `light-red`, `red`, `white`

**Available Shapes**: `rectangle`, `ellipse`, `triangle`, `diamond`, `pentagon`,
`hexagon`, `octagon`, `star`, `cloud`, `arrowLeft`, `arrowRight`, `arrowUp`, `arrowDown`

================================================================================
# Output Format
================================================================================

Output **pure JSON only** - no markdown code blocks, no explanations before or after.
The output must be a valid JSON object that can be parsed directly.

================================================================================
# Example: Good vs Bad Description
================================================================================

**BAD description (explains WHY - ❌ Don't write like this):**
```
"description": "The content covers foundational AI concepts suitable for educational contexts. A formal academic tone ensures clarity and credibility."
```

**GOOD description (specifies HOW with TLDraw params - ✅ Write like this):**

For `visual_tone_principle` (including but not limited to basic params, think deeply about other related styles):
```
"description": "For academic_formal tone: Use fill=solid for important nodes, fill=semi for secondary. Use dash=solid for clean precise lines. Use font=serif for formal text. Keep opacity=1 for clarity. Prefer muted colors (blue, grey, violet). Use align=middle for all text. Maintain consistent visual rhythm with uniform spacing. Border treatments should be clean and uncluttered. Text should be concise and professionally formatted."
```

For `hierarchy_principle` (think about all visual means to express hierarchy):
```
"description": "Level-0 (root): size=xl, fill=solid, color=blue, font implied larger. Level-1 groups: size=l, fill=solid, slightly lighter colors. Level-2 nodes: size=m, fill=semi. Significance 3→fill=solid, bold presence; Significance 2→fill=semi; Significance 1→fill=none, subtle. labelColor=black for contrast. Consider dash=solid for important, dash=dashed for secondary relationships."
```

For `color_principle` (think about all color application scenarios):
```
"description": "G_Root uses color=blue (primary). G_Applications uses color=green. G_Components uses color=violet. G_Ethics uses color=orange (accent). All labelColor=black for readability. Arrows/connectors use color=grey with dash=dashed. When fill=solid, color appears strong; when fill=semi, color appears muted. Ensure sufficient contrast between adjacent elements. Maintain color harmony across the diagram."
```

For `shape_principle` (think about shape semantics and visual consistency):
```
"description": "Node type 'theory'→geo=ellipse (conceptual/abstract). Node type 'tool'→geo=rectangle (structural/concrete). Node type 'entity'→geo=diamond (data-centric). Node type 'context'→geo=cloud (ambient/environmental). Default unmapped→geo=rectangle. Prefer w:h≈2:1 for rectangles for readability. Maintain shape consistency within same node types. Consider geo=pentagon for special emphasis nodes."
```

For `density_principle` (think about all factors affecting visual density):
```
"description": "Use size=m as baseline. size=l for important nodes, size=s for minor details. Show icons for nodes with svg field when significance>=2. Full label text for significance>=2, truncate to 20 chars for significance=1. Use fill=none for low-importance to reduce visual weight. Ensure generous breathing room between elements. Avoid visual clutter by limiting icon usage in dense areas."
```

================================================================================
# 🎯 Key Reminder: Including but not limited to
================================================================================

The examples above show SOME relevant TLDraw params, but you should **think deeply** about:
- What OTHER styling aspects are relevant for this principle?
- What visual effects would best communicate this design intent?
- Are there any TLDraw params not listed that could enhance the design?

Your description should be **comprehensive and creative**, not just a mechanical checklist.

================================================================================
"""

__all__ = [
    'STYLING_SPEC_TASK',
]
