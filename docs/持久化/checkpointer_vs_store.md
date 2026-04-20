# Checkpointer vs Store 对比

## 核心区别

```
┌─────────────────────────────────────────────────────────────┐
│                        Graph Execution                        │
├─────────────────────────────────────────────────────────────┤
│                                                               │
│   Thread-1 (会话1)          Thread-2 (会话2)                 │
│   ┌─────────────┐           ┌─────────────┐                 │
│   │ Checkpoint  │           │ Checkpoint  │                 │
│   │   A → B → C │           │   A → B → D │                 │
│   └─────────────┘           └─────────────┘                 │
│         ↑                         ↑                         │
│         │ 隔离                     │ 隔离                    │
│         │                         │                         │
│   ══════════════════════════════════════════════════════    │
│         │                         │                         │
│         └──────────┬──────────────┘                         │
│                    ↓                                        │
│              ┌───────────┐                                  │
│              │   Store   │  ← 跨 Thread 共享                 │
│              │ (用户画像) │                                  │
│              └───────────┘                                  │
│                                                               │
└─────────────────────────────────────────────────────────────┘
```

| 特性 | Checkpointer | Store |
|------|-------------|-------|
| **作用域** | Thread 内（会话级） | 跨 Thread（用户级/全局） |
| **数据类型** | 图状态快照（完整 State） | 任意键值对（自定义结构） |
| **生命周期** | 随图执行自动创建/更新 | 手动 put/get/search |
| **隔离性** | Thread 之间完全隔离 | 可跨 Thread 共享 |
| **查询方式** | 时间序列、checkpoint_id | 命名空间、语义搜索 |
| **时间旅行** | ✅ 支持 | ❌ 不支持 |
| **主要用途** | 会话记忆、断点续传、重放 | 用户画像、长期记忆、知识库 |

---

###  数据流向

```
用户请求
    │
    ▼
┌─────────────────────────────────────────────┐
│                  Graph Node                  │
├─────────────────────────────────────────────┤
│                                             │
│  1. 从 Store 读取长期记忆                     │
│     └─ runtime.store.get/search             │
│                                             │
│  2. 从 Checkpointer 读取当前会话状态          │
│     └─ 自动注入到 state 参数                 │
│                                             │
│  3. 处理逻辑                                 │
│                                             │
│  4. 写入 Store（长期记忆更新）                │
│     └─ runtime.store.put                    │
│                                             │
│  5. 返回状态更新                             │
│     └─ 自动写入 Checkpointer                │
│                                             │
└─────────────────────────────────────────────┘
    │
    ▼
响应结果
```

---

## 选择指南

### 1 使用 Checkpointer 当：

| 场景 | 原因 |
|------|------|
| 多轮对话 | 需要保持会话上下文 |
| Human-in-the-loop | 需要中断、审批、恢复 |
| 错误恢复 | 需要从失败点重启 |
| 调试审计 | 需要时间旅行、重放历史 |
| 断点续传 | 长任务分多次完成 |

### 2 使用 Store 当：

| 场景 | 原因 |
|------|------|
| 用户画像 | 跨所有会话保存用户信息 |
| 偏好设置 | 用户选择的配置、主题等 |
| 长期记忆 | 用户提及的重要事实 |
| 知识库检索 | 语义搜索相关内容 |
| 缓存数据 | 避免重复计算/API调用 |

### 3 同时使用当：

| 场景 | Checkpointer 用途 | Store 用途 |
|------|------------------|-----------|
| 智能助手 | 会话对话历史 | 用户画像、偏好 |
| 客服机器人 | 当前工单流程 | 客户档案、历史问题 |
| 编程助手 | 当前编程会话 | 用户习惯、常用配置 |

---

## 代码对比

### 1 数据操作

```python
# ============ Checkpointer ============

# 自动保存（每次 invoke 自动创建 checkpoint）
graph.invoke(state, config)

# 读取当前状态
snapshot = graph.get_state(config)
print(snapshot.values)  # 完整的 state dict

# 读取历史
history = list(graph.get_state_history(config))
for h in history:
    print(f"Step {h.metadata['step']}: {h.values}")

# 更新状态
graph.update_state(config, {"key": "value"})

# ============ Store ============

# 手动保存
store.put(namespace, key, value)

# 读取
item = store.get(namespace, key)
print(item.value)  # 存储的值

# 搜索
results = store.search(namespace, query="...", limit=10)

# 删除
store.delete(namespace, key)
```

### 2 访问方式

```python
# ============ Checkpointer ============

# 方式1: 自动注入到 state 参数
def node(state: State) -> dict:
    # state 包含 checkpoint 恢复的状态
    return {"key": "value"}

# 方式2: 手动获取
snapshot = graph.get_state(config)
current_state = snapshot.values

# ============ Store ============

# 方式1: 通过 Runtime 访问
def node(state: State, runtime: Runtime) -> dict:
    item = runtime.store.get(namespace, key)
    return {"key": "value"}

# 方式2: 直接访问 store 对象
item = store.get(namespace, key)
```

### 3 数据结构

```python
# ============ Checkpointer 数据结构 ============

# 保存的是完整的 State TypedDict
StateSnapshot(
    values={
        'messages': ['Hi', 'Hello', 'How are you?'],
        'count': 3,
        'status': 'active'
    },
    next=(),
    config={...},
    metadata={'step': 5, 'source': 'loop'},
    created_at='2024-01-15T10:30:00',
    parent_config={...},
    tasks=()
)

# ============ Store 数据结构 ============

# 保存的是自定义键值对
Item(
    key='user-preference-001',
    value={
        'language': 'chinese',
        'theme': 'dark',
        'notifications': True
    },
    namespace=['user_123', 'preferences'],
    created_at='2024-01-15T10:30:00',
    updated_at='2024-01-15T11:00:00'
)
```

---

## 完整对比表

| 维度 | Checkpointer | Store |
|------|-------------|-------|
| **保存时机** | 自动（每个 super-step） | 手动（调用 put） |
| **读取时机** | 自动（invoke 时恢复） | 手动（调用 get/search） |
| **数据结构** | 固定（State TypedDict） | 自由（任意 dict） |
| **作用域** | Thread（会话级） | Namespace（跨会话） |
| **隔离性** | 完全隔离 | 可共享 |
| **历史版本** | ✅ 完整历史 | ❌ 仅当前值 |
| **时间旅行** | ✅ 支持 | ❌ 不支持 |
| **语义搜索** | ❌ 不支持 | ✅ 支持（配置 embedding） |
| **并发安全** | Thread 级别 | Namespace 级别 |
| **典型用途** | 会话记忆、断点续传 | 用户画像、长期记忆 |
| **生产推荐** | PostgresSaver | 持久化 Store |

---

## 常见误区

### 1 ❌ 错误：用 Checkpointer 跨会话共享

```python
# 错误示例
config_1 = {"configurable": {"thread_id": "session-1"}}
config_2 = {"configurable": {"thread_id": "session-2"}}

graph.invoke({"user_pref": "chinese"}, config_1)

# session-2 无法访问 session-1 的数据
state = graph.get_state(config_2)
print(state.values)  # 没有 user_pref
```

### 2 ✅ 正确：用 Store 跨会话共享

```python
# 正确示例
store.put(("user_123", "preferences"), "language", {"value": "chinese"})

# 任何会话都可以访问
def node(state, runtime: Runtime):
    pref = runtime.store.get(("user_123", "preferences"), "language")
    return {"response": f"语言偏好: {pref.value['value']}"}
```

### 3 ❌ 错误：用 Store 保存会话状态

```python
# 错误示例：用 Store 模拟会话记忆
store.put(("session-1", "messages"), "msg_1", {"content": "Hello"})
store.put(("session-1", "messages"), "msg_2", {"content": "World"})
# 问题：无法利用图的自动状态管理、时间旅行等功能
```

### 4 ✅ 正确：用 Checkpointer 保存会话状态

```python
# 正确示例
config = {"configurable": {"thread_id": "session-1"}}
graph.invoke({"messages": ["Hello"]}, config)
graph.invoke({"messages": ["World"]}, config)
# 自动管理状态，支持历史查询、时间旅行
```

---

## 总结

```
Checkpointer = 会话记忆 = "这次对话发生了什么"
Store = 长期记忆 = "这个用户是什么样的人"
```

| 问题 | 答案 |
|------|------|
| 需要记住当前对话？ | Checkpointer |
| 需要记住用户偏好？ | Store |
| 需要断点续传？ | Checkpointer |
| 需要跨会话共享？ | Store |
| 需要时间旅行？ | Checkpointer |
| 需要语义搜索？ | Store |
| 构建智能助手？ | **两者都要** |
