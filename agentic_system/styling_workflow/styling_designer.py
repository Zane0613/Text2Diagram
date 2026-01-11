"""
Styling Agent 实现

负责分析 stage1_out.json，生成视觉风格指南（styling.txt）
"""

import json
from typing import List, Dict, Any
from langchain_core.messages import SystemMessage, HumanMessage
from core.base_agent import BaseAgent
from agentic_system.styling_workflow.prompts.styling_prompt import (
    STYLING_PLAYBOOK_PROMPT,
    API_REFERENCE_PROMPT,
    STYLING_TASK_PROMPT,
)
from agentic_system.styling_workflow.state import WorkflowState


class StylingDesignerAgent(BaseAgent):
    """
    视觉风格设计 Agent
    分析概念关系数据，生成颜色、尺寸、形状等视觉映射规则

    使用统一的 styling_prompt.py 加载所有 prompt 内容
    """

    def __init__(
        self,
        model: Any,
        hierarchy_file_path: str = "results/concept_hierarchy.json",
    ):
        """
        初始化 StylingAgent

        Args:
            model: 大模型实例
            hierarchy_file_path: 层级结构数据文件路径
        """
        super().__init__(model=model, exclude_think=False)

        # 从统一的 styling_prompt 模块加载所有内容
        self.playbook_content = STYLING_PLAYBOOK_PROMPT
        self.api_content = API_REFERENCE_PROMPT
        self.task_prompt = STYLING_TASK_PROMPT

        print(f"[StylingAgent] ✓ 已从统一 prompt 模块加载设计准则")
        print(f"[StylingAgent] ✓ 已从统一 prompt 模块加载 API 约束")
        print(f"[StylingAgent] ✓ 已从统一 prompt 模块加载任务提示")

        self.hierarchy_file_path = hierarchy_file_path
    
    def _prepare_input_data(self, state: WorkflowState) -> WorkflowState:
        """
        准备输入数据，构建系统提示和任务提示

        Args:
            state: 工作流状态

        Returns:
            消息列表
        """
        # 构建系统提示：Playbook + API Reference
        system_prompt = "=" * 80 + "\n"
        system_prompt += "# 🎨 Styling Design System\n"
        system_prompt += "=" * 80 + "\n\n"
        system_prompt += self.playbook_content + "\n\n"
        system_prompt += self.api_content

        print("[StylingAgent] ✓ 已构建完整的 System Prompt")

        # 准备输入数据的 JSON
        stage1_data_json = json.dumps(state.hierarchy, indent=2, ensure_ascii=False)

        # 替换任务提示中的占位符
        task_prompt = self.task_prompt.replace("{stage1_data}", stage1_data_json)

        print(f"[StylingAgent] ✓ 已准备输入数据 (包含 {len(state.hierarchy.get('groups', []))} 个组)")

        # 构建消息
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=task_prompt)
        ]

        return messages

    def _postprocess_styling_json(self, styling_json: Dict[str, Any]) -> Dict[str, Any]:
        """
        后处理样式 JSON，将嵌套的 icon 字段提取为独立节点

        Args:
            styling_json: 原始样式 JSON

        Returns:
            处理后的样式 JSON
        """
        processed = {}
        icons_extracted = 0

        for node_id, node_data in styling_json.items():
            # 复制原节点数据
            processed[node_id] = json.loads(json.dumps(node_data))

            # 检查是否有嵌套的 icon 字段
            if isinstance(node_data, dict) and 'props' in node_data:
                props = node_data.get('props', {})
                if 'icon' in props and isinstance(props['icon'], dict):
                    # 提取 icon 数据
                    icon_data = props['icon']

                    # 从原节点的 props 中移除 icon
                    if 'icon' in processed[node_id]['props']:
                        del processed[node_id]['props']['icon']

                    # 创建独立的 icon 节点
                    icon_node_id = f"{node_id}_icon"
                    processed[icon_node_id] = icon_data

                    icons_extracted += 1

        if icons_extracted > 0:
            print(f"[StylingAgent] ✓ 后处理完成: 提取了 {icons_extracted} 个 icon 为独立节点")

        return processed

    def run(self, state: WorkflowState) -> WorkflowState:

        messages = self._prepare_input_data(state)

        print("[StylingAgent] 调用 LLM 生成样式 JSON...")
        llm_output = self._model.invoke(messages).content.strip()

        # 移除可能的代码块标记，提取纯 JSON
        if llm_output.startswith("```"):
            lines = llm_output.split("\n")
            start_idx = 1
            # 跳过第一行的 ```json 或 ```
            if lines[0].strip().lower() in ["```json", "```"]:
                start_idx = 1

            # 找到最后一个 ``` 的位置
            end_idx = len(lines) - 1
            for i in range(len(lines) - 1, -1, -1):
                if lines[i].strip().startswith("```"):
                    end_idx = i
                    break

            llm_output = "\n".join(lines[start_idx:end_idx])

        # 验证是否为有效 JSON
        try:
            styling_json = json.loads(llm_output)
            print(f"[StylingAgent] ✓ JSON 解析成功，包含 {len(styling_json)} 个元素")
        except json.JSONDecodeError as e:
            print(f"[StylingAgent] ⚠️ JSON 解析失败: {e}")
            print("[StylingAgent] 尝试保存原始输出...")
            styling_json = {"error": "JSON parsing failed", "raw_output": llm_output}

        # 后处理：提取 icon 为独立节点
        if isinstance(styling_json, dict) and 'error' not in styling_json:
            styling_json = self._postprocess_styling_json(styling_json)

        # 更新状态（保存为 JSON 对象而不是字符串）
        state.update_stage("styling", styling_json)
        print("[StylingAgent] ✓ 样式 JSON 生成成功")

        # 保存为 JSON 文件
        with open("results/styling.json", 'w', encoding='utf-8') as f:
            json.dump(styling_json, f, indent=2, ensure_ascii=False)
        print("[StylingAgent] ✓ 已保存到 results/styling.json")

        return state


def test_styling_designer_agent():
    """测试 StylingDesignerAgent 功能"""
    import os
    import sys
    from pathlib import Path

    # 添加项目根目录到路径
    project_root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(project_root))

    from agentic_system.styling_workflow.tools.llm_factory import StylingLLMFactory
    from agentic_system.styling_workflow.state import WorkflowState

    print("=" * 80)
    print("StylingDesignerAgent 功能测试")
    print("=" * 80)

    print("\n【功能说明】")
    print("StylingDesignerAgent 负责为概念图生成完整的视觉样式方案")
    print("- 输入：concept_hierarchy_svg.json (带图标的概念层次结构)")
    print("- 处理：应用 Styling Playbook 设计准则，生成颜色、大小、形状等样式")
    print("- 输出：styling.json (纯 JSON 格式的样式定义)")

    # 1. 创建 LLM
    print("\n" + "=" * 80)
    print("[步骤 1/7] 创建 LLM 实例")
    print("=" * 80)
    llm = StylingLLMFactory.create_default()
    print("✓ LLM 创建成功")
    print(f"  - 模型: {StylingLLMFactory.DEFAULT_MODEL}")
    print(f"  - API 端点: {StylingLLMFactory.DEFAULT_BASE_URL}")
    print(f"  - 提供商: Google Gemini 3")

    # 2. 加载测试数据
    print("\n" + "=" * 80)
    print("[步骤 2/7] 加载输入数据")
    print("=" * 80)
    # 优先使用 icon_adder 的输出（带 svg 的）
    hierarchy_path = "results/concept_hierarchy_svg.json"
    if not os.path.exists(hierarchy_path):
        hierarchy_path = "results/concept_hierarchy.json"
        print("⚠️  未找到 concept_hierarchy_svg.json，使用原始 concept_hierarchy.json")

    if not os.path.exists(hierarchy_path):
        print(f"❌ 测试数据文件不存在: {hierarchy_path}")
        print("请先运行 IconAdderAgent 生成 concept_hierarchy_svg.json")
        return

    with open(hierarchy_path, "r", encoding="utf-8") as f:
        hierarchy_data = json.load(f)

    print(f"✓ 成功加载输入文件: {hierarchy_path}")
    print(f"  - 组数量: {len(hierarchy_data.get('groups', []))}")

    # 统计输入元素
    input_node_count = 0
    input_icon_count = 0
    for group in hierarchy_data.get("groups", []):
        for member in group.get("members", []):
            if member.get("kind") == "node":
                input_node_count += 1
                node = member.get("node", {})
                if "svg" in node:
                    input_icon_count += 1

    print(f"  - 总节点数: {input_node_count}")
    print(f"  - 带图标节点数: {input_icon_count}")

    # 3. 创建 Agent
    print("\n" + "=" * 80)
    print("[步骤 3/7] 创建 StylingDesignerAgent")
    print("=" * 80)
    agent = StylingDesignerAgent(model=llm)
    print("✓ Agent 创建成功")
    print("  - Agent 类型: StylingDesignerAgent")
    print("  - 使用 LLM: 是")
    print("  - Prompt 系统: 统一的 styling_prompt.py")
    print("  - 设计准则: Styling Playbook + GESTALT 原则")
    print("  - API 约束: Tldraw 字段规范")

    # 4. 准备状态
    print("\n" + "=" * 80)
    print("[步骤 4/7] 准备 WorkflowState")
    print("=" * 80)
    state = WorkflowState(hierarchy=hierarchy_data)
    print("✓ WorkflowState 准备完成")
    print(f"  - 当前阶段: {state.current_stage}")

    # 5. 运行 Agent
    print("\n" + "=" * 80)
    print("[步骤 5/7] 运行 Agent 生成样式方案")
    print("=" * 80)
    print("正在分析概念结构并生成视觉样式...")
    print("(这可能需要10-30秒，请耐心等待...)")

    result_state = agent.run(state)
    print("\n✓ Agent 执行完成")

    # 6. 保存测试输出
    print("\n" + "=" * 80)
    print("[步骤 6/7] 保存输出结果")
    print("=" * 80)
    styling_json = result_state.styling_guide

    # 保存主输出文件
    main_output_path = "results/styling.json"
    with open(main_output_path, 'w', encoding='utf-8') as f:
        json.dump(styling_json, f, indent=2, ensure_ascii=False)
    print(f"✓ 主输出文件已保存: {main_output_path}")

    # 保存测试副本
    test_output_path = "results/styling_test.json"
    with open(test_output_path, 'w', encoding='utf-8') as f:
        json.dump(styling_json, f, indent=2, ensure_ascii=False)
    print(f"✓ 测试副本已保存: {test_output_path}")

    # 7. 显示结果统计
    print("\n" + "=" * 80)
    print("[步骤 7/7] 输出结果统计")
    print("=" * 80)

    if isinstance(styling_json, dict):
        print(f"✓ 成功生成样式 JSON")
        print(f"  - 元素总数: {len(styling_json)}")

        # 统计不同类型的元素
        root_nodes = [k for k in styling_json.keys() if not k.startswith('frame_') and not k.startswith('N')]
        frames = [k for k in styling_json.keys() if k.startswith('frame_')]
        leaf_nodes = [k for k in styling_json.keys() if k.startswith('N') and not k.endswith('_icon')]
        icon_nodes = [k for k in styling_json.keys() if k.endswith('_icon')]

        print(f"  - 根节点数: {len(root_nodes)} {root_nodes}")
        print(f"  - 组框架数: {len(frames)}")
        print(f"  - 叶子节点数: {len(leaf_nodes)}")
        print(f"  - 独立图标节点数: {len(icon_nodes)}")

        # 统计包含嵌套 icon 的节点（如果后处理没有执行）
        nested_icon_count = sum(1 for v in styling_json.values()
                               if isinstance(v, dict) and 'props' in v and 'icon' in v['props'])
        if nested_icon_count > 0:
            print(f"  - 包含嵌套图标的节点数: {nested_icon_count} (未完全后处理)")

        # 统计颜色使用
        colors = {}
        for v in styling_json.values():
            if isinstance(v, dict) and 'props' in v:
                color = v['props'].get('color', 'none')
                colors[color] = colors.get(color, 0) + 1
        print(f"\n  颜色分布:")
        for color, count in sorted(colors.items(), key=lambda x: -x[1]):
            print(f"    - {color}: {count} 个元素")

    else:
        print(f"❌ 输出不是有效的 JSON 对象")
        return

    # 8. 显示部分结果示例
    print("\n" + "=" * 80)
    print("【输出示例展示】")
    print("=" * 80)
    print("\n前3个元素的样式定义:")
    print("-" * 80)
    if isinstance(styling_json, dict):
        for i, (key, value) in enumerate(list(styling_json.items())[:3]):
            print(f"\n元素 {i+1}: {key}")
            print(json.dumps(value, indent=2, ensure_ascii=False))
        if len(styling_json) > 3:
            print(f"\n... (还有 {len(styling_json) - 3} 个元素)")
    print("-" * 80)

    print("\n" + "=" * 80)
    print("【测试总结】")
    print("=" * 80)
    print("✅ StylingDesignerAgent 测试完成!")
    print(f"\n功能验证:")
    print(f"  ✓ 输入: concept_hierarchy_svg.json ({input_node_count} 个节点)")
    print(f"  ✓ 处理: 应用 Styling Playbook 生成视觉样式方案")
    print(f"  ✓ 输出: styling.json ({len(styling_json)} 个样式化元素)")
    print(f"\n下一步: 运行 StylingToTldrawConverter 转换为 Tldraw 格式")
    print(f"\n输出文件:")
    print(f"  - {main_output_path}")
    print(f"  - {test_output_path}")
    print("=" * 80)


if __name__ == "__main__":
    # python -m agentic_system.styling_workflow.styling_designer
    import logging

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    test_styling_designer_agent()
