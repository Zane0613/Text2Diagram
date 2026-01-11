ICON_OUTPUT_SCHEMA = (
    "Output strict JSON: {\"selections\": [{\"node_id\": \"N1\", \"icon_name\": \"smart_toy\"}]} "
    "Use snake_case Material Icons names and omit file extensions."
)

icon_adder_system_prompt = (
    "You are a UI/UX expert specializing in diagram iconography. "
    "Your goal is to choose clear, semantically aligned Google Material Icons (filled style) "
    "for AI-related concepts. Always answer in JSON matching the provided schema."
)

icon_adder_task_prompt = (
    "Assign icons for the following nodes. Each entry includes the node ID, label, and type.\n"
    "{nodes}\n\n"
    "Instructions:\n"
    "- Select the best matching Material Icon name in snake_case.\n"
    "- Avoid generic icons unless necessary.\n"
    "- Do not repeat the same icon unless concepts are identical.\n"
    "- {output_schema}\n"
)
