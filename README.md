# Text2Diagram

一个基于 AI 的文本到图表转换系统，使用 LLM 代理将自然语言文本转换为结构化的可视化图表。

## 快速开始

### 环境要求

- Python 3.8+
- Node.js 14+
- Conda（推荐）

### 安装

```bash
# 安装 Python 依赖
pip install -r requirements.txt

# 安装 Node.js 依赖（布局和渲染服务）
npm run install:all

# 配置环境变量
cp .env.example .env
# 编辑 .env 文件，填入 API 密钥（ANTHROPIC_API_KEY, OPENAI_API_KEY, DEEPSEEK_API_KEY, IFLOW_API_KEY）
```

### 运行

```bash
# 终端 1：启动渲染服务
cd agentic_system/render_workflow/utils && npm run dev

# 终端 2：运行主工作流
python workflow.py
```

### 测试

```bash
pytest tests/test_workflow.py      # 完整工作流测试
pytest tests/                      # 所有测试
```

---

## 目录结构

```
text2diagram-dev/
├── agentic_system/                          # 核心代理系统
│   ├── layout_workflow/                     # 布局工作流：计算图表元素的空间位置和尺寸
│   │   ├── tools/
│   │   │   ├── arrow_adder.py               # 箭头添加工具
│   │   │   ├── code_tool.py                 # 代码处理工具
│   │   │   ├── position_tool.py             # 位置计算工具
│   │   │   └── text_shape_estimator.py      # 文本形状估算工具
│   │   ├── utils/
│   │   │   ├── g6_layout.js                 # G6 图布局算法（Dagre/Force/Circular）
│   │   │   ├── layout_tools.py              # 矩形打包、碰撞检测等算法
│   │   │   └── tldraw_utils.py              # tldraw 格式转换
│   │   ├── prompts/
│   │   │   └── position_prompt.py           # 位置计算 LLM 提示词
│   │   ├── element_shape_estimator.py       # 元素形状估算代理
│   │   ├── position_agent.py                # 位置计算代理
│   │   ├── state.py                         # 布局工作流状态
│   │   └── workflow.py                      # 布局工作流编排
│   │
│   ├── parse_workflow/                      # 解析工作流：文本 → 概念图
│   │   ├── tools/
│   │   │   └── text_segmentation.py         # 文本分割工具
│   │   ├── utils/visualization/
│   │   │   ├── concept_map_visualizer.py    # 概念图可视化器
│   │   │   └── hierarchy_viewer.html        # 层次结构查看器
│   │   ├── prompts/
│   │   │   ├── concept_canonicalizer.py     # 概念规范化提示词
│   │   │   ├── discourse_analyzer.py        # 篇章分析提示词
│   │   │   ├── hierarchy_builder.py         # 层次结构构建提示词
│   │   │   ├── knowledge_architect.py       # 知识架构提示词
│   │   │   ├── logic_extractor.py           # 逻辑提取提示词（统一代理）
│   │   │   ├── relation_inducer.py          # 关系推导提示词
│   │   │   └── view_synthesizer.py          # 视图合成提示词
│   │   ├── schemas.py                       # 数据模型（ConceptNode, RelationEdge 等）
│   │   ├── state.py                         # 解析工作流状态
│   │   ├── logic_extractor.py               # 统一逻辑提取代理（新）
│   │   ├── workflow_one.py                  # 统一解析工作流（使用 LogicExtractorAgent）
│   │   ├── workflow.py                      # 多阶段解析工作流
│   │   ├── discourse_analyzer.py            # 篇章分析代理
│   │   ├── concept_canonicalizer.py         # 概念规范化代理
│   │   ├── relation_inducer.py              # 关系推导代理
│   │   ├── view_synthesizer.py              # 视图合成代理
│   │   ├── hierarchy_builder.py             # 层次结构构建代理
│   │   └── knowledge_architect.py           # 知识架构集成代理
│   │
│   ├── render_workflow/                     # 渲染工作流：tldraw → PNG
│   │   ├── tools/
│   │   │   ├── code_converter.py            # 代码转换工具
│   │   │   └── code_tool.py                 # 代码操作工具
│   │   ├── utils/                           # Next.js 渲染应用
│   │   │   ├── src/app/
│   │   │   │   ├── page.tsx                 # tldraw 编辑器页面
│   │   │   │   ├── components/
│   │   │   │   │   ├── ErrorBoundary.tsx
│   │   │   │   │   └── TldrawRenderer.tsx
│   │   │   │   └── api/generate-image/route.ts
│   │   │   ├── scripts/render-snapshot.ts   # Playwright 截图脚本
│   │   │   └── package.json
│   │   ├── code_validatior.py               # 代码验证器
│   │   ├── tldraw_render.py                 # tldraw 渲染代理
│   │   ├── state.py                         # 渲染工作流状态
│   │   └── workflow.py                      # 渲染工作流编排
│   │
│   ├── styling_workflow/                    # 样式工作流：视觉设计
│   │   ├── tools/
│   │   │   ├── code_tool.py                 # 样式代码工具
│   │   │   └── llm_factory.py               # LLM 工厂
│   │   ├── prompts/
│   │   │   ├── api.py                       # tldraw API 参考
│   │   │   ├── icon_adder_prompts.py        # 图标添加提示词
│   │   │   ├── intent2diagram_prompt.py     # 意图到图表类型提示词
│   │   │   ├── styling_playbook.py          # 样式设计手册
│   │   │   └── styling_prompt.py            # 核心样式提示词
│   │   ├── icon_adder.py                    # 图标添加代理（Material Design）
│   │   ├── styling_designer.py              # 样式设计代理
│   │   ├── state.py                         # 样式工作流状态
│   │   └── workflow.py                      # 样式工作流编排
│   │
│   └── workflow.py                          # 主工作流编排器
│
├── core/
│   ├── base_agent.py                        # 代理基类（重试逻辑、输出解析）
│   └── llm_factory.py                       # LLM 工厂（OpenAI/Anthropic/DeepSeek/Ollama）
│
├── config/
│   ├── loader.py                            # Hydra 配置加载器
│   ├── default.yaml                         # 默认配置
│   └── test.yaml                            # 测试配置
│
├── utils/
│   ├── llm_output.py                        # LLM 输出解析
│   └── utils.py                             # 通用工具函数
│
├── data/examples/                           # 示例数据
│   ├── ai_overview.txt
│   └── research_papers.jsonl
│
├── resources/fonts/                         # 字体文件（IBM Plex, Shantell Sans）
│
├── results/                                 # 输出目录
│
├── tests/                                   # 测试文件
│
├── workflow.py                              # 主程序入口
├── package.json                             # Node.js 安装脚本
├── requirements.txt                         # Python 依赖
└── .env.example                             # 环境变量模板
```

---

## 核心工作流

```
输入文本
    ↓
┌─────────────────────────────────────────┐
│   ParseWorkflow（解析工作流）            │
│  └─ LogicExtractorAgent（统一代理）      │
│     或多阶段：篇章分析→概念规范化→关系推导 │
│     →视图合成→层次构建                   │
│  输出：concept_hierarchy.json            │
└─────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────┐
│   StylingWorkflow（样式工作流）          │
│  └─ 图标添加 → 样式设计                 │
│  输出：styling.json                      │
└─────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────┐
│   LayoutWorkflow（布局工作流）           │
│  └─ 形状估算 → 位置计算 → 格式转换       │
│     → 箭头添加                          │
│  输出：output_snapshot.json              │
└─────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────┐
│   RenderWorkflow（渲染工作流）           │
│  └─ tldraw渲染 → PNG截取               │
│  输出：rendered_diagram.png              │
└─────────────────────────────────────────┘
```

---

## 数据模型

### 解析工作流（parse_workflow/schemas.py）

| 模型 | 说明 |
|------|------|
| `DiscourseSentence` | 句子分析结果（意图、线索词、实体） |
| `ConceptNode` | 概念节点（标签、别名、类型、重要性 1-3） |
| `RelationEdge` | 概念关系（源→目标、关系类型、情态性、极性） |
| `Group` | 分组（ID、标签、层级、成员） |
| `ConceptHierarchy` | 层次化概念结构 |

### 工作流状态（各 workflow 的 state.py）

每个工作流都有独立的 `WorkflowState`，包含：
- 输入数据
- 中间结果
- 最终输出
- 错误信息

---

## 配置

### config/default.yaml

```yaml
environment: dev
debug: true
log_level: INFO

llm:
  provider: deepseek              # LLM 提供商
  model_name: deepseek-chat       # 模型名称
  base_url: null                  # 自定义 API 地址
  api_key: ${oc.env:DEEPSEEK_API_KEY}
  timeout: 60
  temperature: 0.7

embedding:
  provider: huggingface
  model_name: sentence-transformers/all-mpnet-base-v2
```

### 环境变量（.env）

```bash
ANTHROPIC_API_KEY=your_key
OPENAI_API_KEY=your_key
DEEPSEEK_API_KEY=your_key
IFLOW_API_KEY=your_key
```

---

## 代理模式

所有代理继承自 `BaseAgent`：

1. 在 `prompts/` 目录定义提示词
2. 实现 `run(state)` 方法
3. 返回 Pydantic 模型进行验证
4. 内置重试机制（3次，指数退避）

---

## 输出文件

| 文件 | 来源 | 说明 |
|------|------|------|
| `concept_hierarchy.json` | ParseWorkflow | 概念层次结构 |
| `styling.json` | StylingWorkflow | 视觉样式定义 |
| `output_snapshot.json` | LayoutWorkflow | tldraw 格式快照 |
| `output_snapshot_with_arrows.json` | LayoutWorkflow | 带箭头的快照 |
| `rendered_diagram.png` | RenderWorkflow | 最终 PNG 图像 |

---

## 技术栈

### Python
- LangChain / LangGraph - 代理框架和工作流编排
- Pydantic - 数据验证
- Hydra - 配置管理
- Tenacity - 重试机制
- Spacy - 自然语言处理

### Node.js
- Next.js 15 - 渲染服务框架
- tldraw 3.15 - 图表编辑库
- Playwright - 浏览器自动化截图
- Dagre / D3-Force - 图布局算法

---

## 开发指南

### 添加新代理

1. 在对应 workflow 目录创建 `new_agent.py`
2. 在 `prompts/` 目录添加提示词
3. 在 `schemas.py` 定义数据模型（如需）
4. 在 `workflow.py` 集成到 LangGraph

### 修改提示词

- 编辑 `prompts/` 目录下的 `.py` 文件
- 提示词包含系统提示和任务提示两部分

### 调整布局算法

- 修改 `layout_workflow/utils/layout_tools.py`
- 或在 `g6_layout.js` 中调整图布局参数

### 自定义样式

- 编辑 `styling_workflow/prompts/styling_playbook.py` 中的设计指南
- 或修改 `styling_prompt.py` 的样式提示
