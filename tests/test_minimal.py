import sys
import os
sys.path.append(os.getcwd())

print("Starting minimal test...")
try:
    from core.base_agent import BaseAgent
    print("Imported BaseAgent successfully")
except Exception as e:
    print(f"Failed to import BaseAgent: {e}")
    import traceback
    traceback.print_exc()
