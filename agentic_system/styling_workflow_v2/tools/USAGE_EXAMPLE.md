# StylingToTldrawConverter 使用示例

## 快速开始

### 1. 作为 Python 模块使用

```python
from agentic_system.styling_workflow.tools.code_tool import StylingToTldrawConverter

# 创建转换器实例
converter = StylingToTldrawConverter(
    styling_json_path="results/output_styling.json"
)

# 执行转换
snapshot = converter.convert()

# 保存结果
converter.save_snapshot(output_path="results/snapshot_converted.json")
```

### 2. 直接运行测试

```bash
# 在项目根目录下运行
python -m agentic_system.styling_workflow.tools.code_tool
```

这将：
1. 加载 `results/output_styling.json`
2. 转换为 TLDraw snapshot 格式
3. 保存到 `results/snapshot_converted.json`
4. 显示详细的转换统计信息

## 输入格式要求

输入文件应该是 `output_styling.json` 格式，包含：

### 常规元素 (Geo Shapes)
```json
{
  "N13": {
    "type": "geo",
    "rotation": 0,
    "opacity": 1,
    "props": {
      "geo": "rectangle",
      "color": "green",
      "labelColor": "green",
      "fill": "semi",
      "dash": "solid",
      "size": "m",
      "font": "draw",
      "text": "Healthcare",
      "align": "middle",
      "verticalAlign": "middle",
      "w": 325.994375,
      "h": 68
    },
    "x": 100,
    "y": 200
  }
}
```

### 图标元素 (Icon Elements)
```json
{
  "N13_icon": {
    "src": "https://cdn.jsdelivr.net/npm/@material-design-icons/svg/filled/medical_services.svg",
    "size": "m",
    "color": "green",
    "props": {
      "w": 48,
      "h": 48
    },
    "x": 100,
    "y": 250
  }
}
```

**重要说明**：
- 图标元素的 ID 必须是对应常规元素的 ID 加上 `_icon` 后缀
- 例如：`N13` 的图标元素 ID 应该是 `N13_icon`

## 输出格式

输出是完整的 TLDraw snapshot 格式，包含：

### Document 结构
```json
{
  "document": {
    "store": {
      "document:document": { ... },
      "page:page": { ... },
      "asset:hash1": { ... },      // SVG 图标资源
      "shape:N13": { ... },        // Geo 形状
      "shape:N13_icon": { ... }    // Image 形状 (图标)
    },
    "schema": { ... }
  }
}
```

### Session 结构
```json
{
  "session": {
    "version": 0,
    "currentPageId": "page:page",
    "exportBackground": true,
    "isFocusMode": false,
    "isDebugMode": false,
    "isToolLocked": false,
    "isGridMode": false,
    "pageStates": [ ... ]
  }
}
```

## 转换过程

转换器会自动完成以下步骤：

1. **分离元素**
   - 将输入数据分为常规元素和图标元素
   - 常规元素：不以 `_icon` 结尾的元素
   - 图标元素：以 `_icon` 结尾的元素

2. **创建 Assets**
   - 为每个唯一的图标 URL 创建一个 asset 条目
   - 使用 MD5 hash 生成唯一的 asset ID
   - Asset 包含图标的 URL、尺寸、MIME 类型等信息

3. **创建 Geo Shapes**
   - 将常规元素转换为 TLDraw geo shapes
   - 保留原始的坐标 (x, y) 和尺寸 (w, h)
   - 保留所有样式属性 (color, fill, dash, size 等)

4. **创建 Image Shapes**
   - 将图标元素转换为 TLDraw image shapes
   - 链接到对应的 asset
   - 使用图标元素的坐标和尺寸

5. **配对处理**
   - 自动将每个常规元素与对应的图标元素配对
   - 例如：`N13` 与 `N13_icon` 配对

## 验证

转换完成后，可以验证：

### 结构验证
```python
assert 'document' in snapshot
assert 'session' in snapshot
assert 'store' in snapshot['document']
assert 'schema' in snapshot['document']
```

### 链接验证
```python
store = snapshot['document']['store']
for shape_id in store:
    if store[shape_id].get('type') == 'image':
        asset_id = store[shape_id]['props']['assetId']
        assert asset_id in store  # 确保 asset 存在
```

## 常见问题

### Q: 为什么有些节点没有图标？
A: 只有在输入数据中包含对应的 `_icon` 元素时，节点才会有图标。检查 `output_styling.json` 中是否有 `NodeID_icon` 条目。

### Q: 转换后的坐标和原始数据不一致？
A: 转换器直接使用输入数据中的 x, y 坐标，不做任何修改。如果坐标不符合预期，请检查 `output_styling.json` 中的坐标值。

### Q: 如何自定义图标尺寸？
A: 图标尺寸由两个因素决定：
1. `size` 字段 (s/m/l/xl) - 映射到预定义的尺寸
2. `props.w` 和 `props.h` - 如果提供，将覆盖默认尺寸

## 下一步

转换完成后，可以使用 TLDraw 渲染服务将 snapshot 渲染为图片：

```bash
# 使用 TLDraw 渲染服务
python agentic_system/render_workflow/utils/tldraw_render.py \
  --snapshot results/snapshot_converted.json \
  -o output.png
```

或者在 TLDraw 编辑器中导入 snapshot 进行进一步编辑。
