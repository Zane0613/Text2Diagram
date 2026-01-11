# code_tool.py 测试函数说明

## 新增的测试函数

### `test_converter()`

这是一个轻量级的测试函数，用于快速验证 `StylingToTldrawConverter` 的核心功能。

#### 功能
1. 读取 `results/output_styling.json`
2. 转换为 TLDraw snapshot 格式
3. 保存到 `results/snapshot_render.json` （使用 render 后缀）
4. 验证转换结果的正确性

#### 验证内容
- ✅ 结构完整性（document、session、store 等）
- ✅ 内容统计（assets、geo shapes、image shapes）
- ✅ Asset-Image 链接正确性

#### 使用方法

##### 1. 单独调用测试函数
```python
from agentic_system.styling_workflow.tools.code_tool import test_converter

# 运行测试
success = test_converter()
if success:
    print("测试通过！")
```

##### 2. 运行完整的 main 函数（包含测试）
```bash
python -m agentic_system.styling_workflow.tools.code_tool
```

这会：
1. 执行完整的转换流程（详细输出）
2. 保存到 `results/snapshot_render.json`
3. 自动运行 `test_converter()` 进行快速验证

#### 输出文件

| 文件名 | 说明 |
|--------|------|
| `results/snapshot_render.json` | 最终的 TLDraw snapshot 文件，可用于渲染 |

#### 输出示例

```
============================================================
🧪 StylingToTldrawConverter 测试
============================================================

[1] 检查输入文件: results/output_styling.json
   ✓ 文件存在

[2] 创建转换器实例
   ✓ 转换器创建成功

[3] 执行转换
   ✓ 转换完成

[4] 验证转换结果
   ✓ 结构验证通过
   - Assets: 14
   - Geo shapes: 21
   - Image shapes: 14
   - Total entries: 51
   ✓ 所有图标正确链接到 assets

[5] 保存结果到: results/snapshot_render.json
   ✓ 保存成功

============================================================
✅ 测试通过！
   输入: results/output_styling.json
   输出: results/snapshot_render.json
   格式: TLDraw snapshot (可用于渲染)
============================================================
```

#### 下一步

生成的 `snapshot_render.json` 可以直接用于 TLDraw 渲染服务：

```bash
# 使用 TLDraw 渲染服务生成图片
python agentic_system/render_workflow/utils/tldraw_render.py \
  --snapshot results/snapshot_render.json \
  -o output.png
```

## 修改的 main 函数

`main()` 函数也进行了更新：
- 输出文件名从 `snapshot_converted.json` 改为 `snapshot_render.json`
- 在最后自动调用 `test_converter()` 进行验证
- 提供更详细的输出统计

## 总结

- ✅ 添加了独立的 `test_converter()` 测试函数
- ✅ 更新了 `main()` 函数以使用 `snapshot_render.json` 作为输出
- ✅ 测试函数提供快速验证和清晰的反馈
- ✅ 所有输出文件使用 `render` 后缀，便于识别
