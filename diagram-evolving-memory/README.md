# Diagram Evolving Memory

该目录用于构建与图表设计相关的知识向量库，并提供检索接口（见 `DiagramDesignMemory`、`DiagramDesignRetriever` 等模块）。

## 路径说明

- 绝对路径：`/home/ubuntu/tfwang/code/docvis/diagram-evolving-memory`
- 主要文件：
	- `memory_storage_workflow.py`：将本目录下 `data/` 中的知识写入 Chroma 向量库并做简单检索测试
	- `diagram_design_memory.py`：向量库读写与统计
	- `diagram_design_retriever.py`：基于向量库的检索逻辑

## 使用的 Conda 环境


```bash
conda activate llm
```


## 启动 workflow 的命令

1. 激活 conda 环境：

```bash
conda activate llm
```

2. 进入上级目录：

```bash
cd /home/ubuntu/tfwang/code/docvis
```

3. 启动内置的存储与检索 workflow：

```bash
python -m diagram-evolving-memory.memory_storage_workflow
```

