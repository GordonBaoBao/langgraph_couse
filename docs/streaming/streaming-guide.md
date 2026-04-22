# LangGraph Streaming 

## 概述

LangGraph 的流式输出能力让应用可以在图执行过程中**实时获取中间结果**，而不是等待整个图执行完毕。这对于构建响应式 AI 应用至关重要。

```
传统调用（invoke）:
  用户输入 ──→ [图执行: 5秒] ──→ 一次性返回全部结果

流式调用（stream）:
  用户输入 ──→ [节点A: 0.5秒] → 立即返回 A 的结果
               [节点B: 2秒]   → 逐步返回 B 的 token
               [节点C: 1秒]   → 立即返回 C 的结果
               [END]          → 完成
```

### 为什么需要流式？

| 场景 | 无流式 | 有流式 |
|------|--------|--------|
| LLM 生成文本 | 等待 10 秒后显示全部 | 逐 token 显示，用户即时看到内容 |
| 多步骤 Agent | 等待所有步骤完成 | 实时显示每个步骤的进度 |
| 工具调用 | 看不到中间过程 | 知道正在调用哪个工具 |
| 子图执行 | 黑盒等待 | 追踪子图内部每个节点 |
| 用户反馈 | 不知道 Agent 在想什么 | 实时看到思考和推理过程 |

---

## 一、七种流式模式总览

| 模式 | 发射内容 | 数据格式 | 适用场景 |
|------|---------|---------|---------|
| `values` | 每步后的完整状态 | `State` 字典 | 需要完整状态快照 |
| `updates` | 每步的增量更新 | `{node_name: delta}` | 追踪节点输出 |
| `messages` | LLM 逐 token | `(AIMessageChunk, metadata)` | 打字机效果 |
| `custom` | 节点自定义数据 | 任意对象 | 进度条、中间结果 |
| `checkpoints` | 检查点事件 | `{"checkpoint": {...}, "metadata": {...}}` | 状态持久化追踪 |
| `tasks` | 任务开始/结束事件 | 开始: `{"id", "name", "input", "triggers"}` / 结束: `{"id", "name", "error", "result", "interrupts"}` | 监控、调试 |
| `debug` | checkpoints + tasks | 组合事件 | 开发调试 |


---



## 流式模式选择指南

```
我需要...                           → 使用模式
─────────────────────────────────────────────────────────
看到每步的完整状态                     → values
只关心节点的输出变化                  → updates
LLM 逐字显示（打字机效果）            → messages
自定义进度/中间结果                   → custom
追踪检查点创建                       → checkpoints
看任务开始/结束                       → tasks
开发调试，要最详细信息                → debug
多类型同时追踪                       → [updates, custom]
子图内部也要看到                      → updates + subgraphs=True
结合 LLM token + 自定义事件           → [messages, custom]
生产环境 API 流式输出                → updates + SSE
```

---

## 注意事项与最佳实践

###  流式 vs invoke 的选择

| 场景 | 推荐方式 |
|------|---------|
| 简单脚本、批量处理 | `graph.invoke()` |
| 用户界面实时反馈 | `graph.stream()` |
| 需要 LLM token 级流式 | `stream_mode="messages"` |
| 需要前端打字机效果 | `messages` + SSE |
| 生产 API 服务 | `stream()` + FastAPI SSE |

### 流式输出格式总结

```python
# values:     完整的 State 字典
# updates:    {node_name: update_dict}
# messages:   (AIMessageChunk, metadata_dict)
# custom:     任意对象（StreamWriter.write 的参数）
# checkpoints: {"checkpoint": {...}, "metadata": {...}, "parent_config": {...}}
# tasks:      开始: {"id", "name", "input", "triggers"} / 结束: {"id", "name", "error", "result", "interrupts"}
# debug:      {"checkpoints": ...} 或 {"tasks": ...}
```

### 异步流式

```python
# 所有流式方法都有异步版本
async for chunk in graph.astream(input, stream_mode="updates"):
    ...

async for chunk in graph.astream(
    input,
    stream_mode=["updates", "custom"],
    subgraphs=True
):
    ...
```

### 流式与持久化

```python
# 流式输出不影响检查点创建
# 即使使用 stream()，每个节点执行后仍会自动创建 checkpoint
checkpointer = InMemorySaver()
graph = builder.compile(checkpointer=checkpointer)

for chunk in graph.stream(input, config, stream_mode="updates"):
    ...

# 执行完成后仍可查询历史
history = list(graph.get_state_history(config))
```

### 流式与子图

```python
# 关键：subgraphs=True 是显式参数，默认不包含子图事件
# 默认行为
for chunk in graph.stream(input, stream_mode="updates"):
    # 只包含父图事件

# 包含子图
for chunk in graph.stream(input, stream_mode="updates", subgraphs=True):
    # 包含父图和所有子图事件
```

---

## 总结

```
LangGraph 流式输出核心要点：

1. stream_mode 控制发射内容类型
2. 可同时使用多个模式: stream_mode=["updates", "custom"]
3. 多模式时返回 (mode, data) 元组
4. subgraphs=True 暴露子图内部事件
5. 流式与 invoke 互斥，只能选一种
6. 异步版本: astream()
7. 生产环境常用: stream() + SSE (FastAPI)
8. astream_events 提供更细粒度的事件控制
```
