# position_calculate

基于 AntV G6 布局算法的坐标计算工具集

本仓库提供一组小工具，用于把超图 / 图结构转换为 G6 风格的节点/边，然后使用常见布局算法（dagre、d3-force、circular 等）计算节点坐标。适合将抽象的超图或关系数据转换为可视化坐标，或在无浏览器环境下预计算布局。

## 主要功能

- 使用 `dagre` 计算 DAG/层次布局
- 使用 `d3-force` 计算力导向布局（force）
- 支持简单的 `circular` 与网格回退布局
- 提供：
	- `g6_layout.js`：可作为命令行工具，接受 stdin JSON 并输出位置 JSON
	- `g6_layout_server.js`：启动 HTTP 服务，POST /layout 返回位置
	- `position_tool.py`：将超图转换为 G6 格式并调用 node 脚本的 Python 接口 / LangChain 工具封装

## 目录与文件说明

- `g6_layout.js` - 命令行工具（stdin/stdout）：输入 JSON 包含 nodes/edges/layout，输出 {positions: {...}}
- `g6_layout_server.js` - 一个轻量的 express 服务，监听 POST /layout
- `position_tool.py` - Python 中的封装：超图到 G6 的转换、调用 node 脚本并返回坐标；包含 LangChain / LangGraph 的 StructuredTool 接口
- `picture_render.py` - 把 TLDraw JSON 发送到本地渲染服务并保存返回的图片（示例）
- `package.json` - Node 依赖和启动脚本

## 先决条件

- Node.js (>=14) 与 npm
- Python 3.8+

Python 依赖（示例）：

- pydantic
- typing_extensions
- requests
- （可选/项目相关）langchain_core, langgraph（如果你要使用 `position_tool.py` 中的 LangChain / LangGraph 集成）

Node 依赖已在 `package.json` 中声明：`dagre`, `d3-force`, `express`, `body-parser`。

## 安装

1. 安装 Node 依赖

```bash
cd /path/to/position_calculate
npm install
```

2. （可选）为 Python 安装常见依赖：

```bash
python -m pip install pydantic typing-extensions requests
# 如果要使用 LangChain/LangGraph 的集成，请确保相应包已安装并在 PYTHONPATH 中可用
```

## 使用说明

1. 直接作为命令行工具（stdin/stdout）

输入示例（nodes/edges）：

```json
{
  "layout": "dagre",
  "nodes": [{"id": "a"}, {"id": "b"}, {"id": "c"}],
  "edges": [{"source": "a", "target": "b"}, {"source": "b", "target": "c"}]
}
```

命令：（把上面的 JSON 保存为 `in.json` 或通过 echo/pipes 传入）

```bash
cat in.json | node g6_layout.js
# 或者
echo '{"layout":"dagre","nodes":[{"id":"a"},{"id":"b"}],"edges":[{"source":"a","target":"b"}]}' | node g6_layout.js
```

输出示例：

```json
{"positions":{"a":[100,120],"b":[100,200],"c":[100,280]}}
```

2. 启动 HTTP 服务（适合远程/并发请求）

```bash
npm start
# 或者
node g6_layout_server.js
```

POST 请求示例：

```bash
curl -X POST http://localhost:3000/layout -H 'Content-Type: application/json' -d @in.json
```

将返回同样格式的 JSON：`{"positions": {...}}`。

3. 在 Python 中使用 `position_tool.py`

`position_tool.py` 提供了：

- 把超图（hypergraph）转换为 G6 图（支持 `rules.mode` = `star` 或 `clique`）
- 调用本地的 `g6_layout.js`（通过 node 进程）并返回位置字典

示例：

```bash
python position_tool.py
```

脚本内含示例 hypergraph，直接运行会打印计算到的位置（JSON）。在代码中你也可以导入并使用 `make_layout_tool()` 或 `_layout_tool_fn`。

```

## /layout 接口：输入与输出约定

请求 body（JSON）示例：

```json
{
  "layout": "dagre",        // 可选: dagre | force | circular
  "nodes": [{"id":"a","label":"A","width":100,"height":40}, ...],
  "edges": [{"source":"a","target":"b"}, ...]
}
```

响应：

```json
{ "positions": {"nodeId": [x, y], ...} }
```

说明：输出坐标以节点中心为准（对 dagre/d3-force 的常规输出）。

## 常见问题与注意事项

- `position_tool.py` 中会调用 `node` 可执行文件，请确保 `node` 在 PATH 中且 `g6_layout.js` 路径正确（默认 `./g6_layout.js`）。
- 若使用 `g6_layout_server.js`，可通过环境变量 `PORT` 改变监听端口。
- 对于较大的图，力导向算法（force）可能需要更多迭代以收敛；脚本中默认做了有限步数迭代以保证命令行下的快速返回。

## 许可

MIT（请在需要时添加 LICENSE 文件）

