# Export existing prompt components (avoid import errors if system/task prompt files don't exist)
from .styling_prompt import STYLING_TASK_PROMPT, PLAYBOOK_WRAPPER_TEMPLATE


__all__ = ['STYLING_TASK_PROMPT', 'PLAYBOOK_WRAPPER_TEMPLATE']

