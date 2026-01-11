# 导出现有的 prompt 组件（系统/任务 prompt 文件不存在，避免导入错误）
from .styling_prompt import STYLING_TASK_PROMPT, PLAYBOOK_WRAPPER_TEMPLATE


__all__ = ['STYLING_TASK_PROMPT', 'PLAYBOOK_WRAPPER_TEMPLATE']

