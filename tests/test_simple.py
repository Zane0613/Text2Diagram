print("Hello from simple test")
import sys
print(sys.path)
try:
    from agentic_system.parse_workflow.schemas import DiscourseInput
    print("Imported DiscourseInput")
except Exception as e:
    print(f"Import failed: {e}")
