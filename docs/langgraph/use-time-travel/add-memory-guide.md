# LangGraph Add Memory 记忆教程

## 概述

LangGraph 中的 **Memory（记忆）** 让 Agent 能够"记住"之前的交互。LangGraph 将记忆分为两层：

| 记忆类型 | 作用域 | 实现方式 | 类比 |
|---------|--------|---------|------|
| **短期记忆** | 单次会话内（Thread 内） | 图 State + Checkpointer | 工作记忆 — "这次对话发生了什么" |
| **长期记忆** | 跨会话（跨 Thread） | Store | 长期记忆 — "这个用户是什么样的人" |

> **核心思想**：LangGraph 不使用独立的"Memory"组件，而是将记忆作为**图状态（State）的一部分**来管理。State 就是记忆。


## 四、工作记忆 vs 语义记忆 vs 情景记忆

LangGraph 的记忆模型可以类比人类记忆：

| 记忆类型 | 类比人类记忆 | 实现方式 | 生命周期 | 示例 |
|---------|------------|---------|---------|------|
| **工作记忆** | 当前在想什么 | State 中的非消息字段 | 单次执行 | 当前任务、中间结果 |
| **短期记忆** | 刚才说了什么 | Checkpointer + messages | 会话级别 | 对话历史 |
| **语义记忆** | 知道什么事实 | Store 中的事实记录 | 永久 | 用户偏好、知识 |
| **情景记忆** | 经历过什么事 | Store 中的事件记录 | 永久 | 之前的交互、重要事件 |

### 4.1 工作记忆示例

工作记忆是 State 中用于跟踪**当前任务进度**的字段：

```python
# 08_working_memory.py
from typing import TypedDict, Annotated
from operator import add
from langgraph.graph import StateGraph, START, END


class State(TypedDict):
    # 短期记忆（对话历史）
    messages: Annotated[list[str], add]
    # 工作记忆（当前任务状态）
    current_task: str
    task_progress: int
    tools_called: Annotated[list[str], add]


def planner(state: State) -> dict:
    user_input = state["messages"][-1]
    return {
        "current_task": f"处理: {user_input}",
        "task_progress": 0,
    }


def executor(state: State) -> dict:
    return {
        "task_progress": 50,
        "tools_called": ["search_tool"],
    }


def finalizer(state: State) -> dict:
    return {
        "task_progress": 100,
        "tools_called": ["report_tool"],
    }


graph = (
    StateGraph(State)
    .add_node("planner", planner)
    .add_node("executor", executor)
    .add_node("finalizer", finalizer)
    .add_edge(START, "planner")
    .add_edge("planner", "executor")
    .add_edge("executor", "finalizer")
    .add_edge("finalizer", END)
    .compile()
)

result = graph.invoke({
    "messages": ["查询北京天气并生成报告"],
    "current_task": "",
    "task_progress": 0,
    "tools_called": [],
})

print(f"当前任务: {result['current_task']}")
print(f"任务进度: {result['task_progress']}%")
print(f"调用的工具: {result['tools_called']}")
```

---

## 五、完整示例：带记忆的智能助手

```python
# 09_full_memory_assistant.py
"""
完整示例：结合短期记忆、长期记忆、工作记忆的智能助手
"""
import uuid
from typing import TypedDict, Annotated, Literal
from dataclasses import dataclass
from operator import add
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.store.memory import InMemoryStore
from langgraph.runtime import Runtime
from langchain_core.messages import HumanMessage, AIMessage, BaseMessage


# ============ 上下文 ============
@dataclass
class Context:
    user_id: str


# ============ 状态 ============
class State(TypedDict):
    # 短期记忆
    messages: Annotated[list[BaseMessage], add]
    # 工作记忆
    intent: str
    response: str


# ============ 存储 ============
store = InMemoryStore()
checkpointer = InMemorySaver()


# ============ 记忆提取 ============
def extract_memory(text: str) -> str | None:
    """简单记忆提取规则"""
    triggers = ["记住", "我喜欢", "我是", "我住", "我的"]
    for trigger in triggers:
        if trigger in text:
            return text.replace(trigger, "").strip()
    return None


# ============ 节点：意图识别 ============
def recognize_intent(state: State, runtime: Runtime[Context]) -> dict:
    user_input = state["messages"][-1].content

    if user_input.startswith("记住") or any(t in user_input for t in ["我喜欢", "我是", "我住", "我的"]):
        return {"intent": "memory"}
    elif "关于我" in user_input or "你知道" in user_input:
        return {"intent": "recall"}
    else:
        return {"intent": "chat"}


# ============ 节点：处理记忆 ============
def handle_memory(state: State, runtime: Runtime[Context]) -> dict:
    user_id = runtime.context.user_id
    user_input = state["messages"][-1].content

    content = extract_memory(user_input)
    if content:
        runtime.store.put(
            (user_id, "memories"),
            str(uuid.uuid4()),
            {"content": content, "source": "user_input"}
        )
        reply = f"好的，我记住了: {content}"
    else:
        reply = "我不太确定要记住什么"

    return {"messages": [AIMessage(content=reply)], "response": reply}


# ============ 节点：回忆 ============
def handle_recall(state: State, runtime: Runtime[Context]) -> dict:
    user_id = runtime.context.user_id

    profile = runtime.store.get((user_id, "profile"), "basic")
    memories = runtime.store.search((user_id, "memories"))

    parts = []
    if profile:
        parts.append(f"基本信息: {profile.value}")
    if memories:
        parts.append("我的记忆:")
        for m in memories:
            parts.append(f"  - {m.value['content']}")

    reply = "\n".join(parts) if parts else "我还没有关于你的记忆"

    return {"messages": [AIMessage(content=reply)], "response": reply}


# ============ 节点：一般对话 ============
def handle_chat(state: State, runtime: Runtime[Context]) -> dict:
    user_id = runtime.context.user_id
    user_input = state["messages"][-1].content

    # 读取长期记忆作为上下文
    memories = runtime.store.search((user_id, "memories"))
    context = ""
    if memories:
        context = "已知: " + ", ".join(m.value["content"] for m in memories[-3:])

    # 模拟 LLM 回复
    reply = f"[{context}] 收到: {user_input}" if context else f"收到: {user_input}"

    return {"messages": [AIMessage(content=reply)], "response": reply}


# ============ 路由 ============
def route(state: State) -> Literal["handle_memory", "handle_recall", "handle_chat"]:
    intent = state.get("intent", "chat")
    if intent == "memory":
        return "handle_memory"
    elif intent == "recall":
        return "handle_recall"
    else:
        return "handle_chat"


# ============ 构建图 ============
graph = (
    StateGraph(State, context_schema=Context)
    .add_node("recognize", recognize_intent)
    .add_node("handle_memory", handle_memory)
    .add_node("handle_recall", handle_recall)
    .add_node("handle_chat", handle_chat)
    .add_edge(START, "recognize")
    .add_conditional_edges("recognize", route)
    .add_edge("handle_memory", END)
    .add_edge("handle_recall", END)
    .add_edge("handle_chat", END)
    .compile(checkpointer=checkpointer, store=store)
)


# ============ 对话函数 ============
def chat(thread_id: str, user_id: str, message: str) -> str:
    config = {"configurable": {"thread_id": thread_id}}
    result = graph.invoke(
        {"messages": [HumanMessage(content=message)], "intent": "", "response": ""},
        config,
        context=Context(user_id=user_id)
    )
    return result["response"]


# ============ 演示 ============
user_id = "demo_user"

# 初始化画像
store.put((user_id, "profile"), "basic", {"name": "小王", "city": "北京"})

print("=" * 60)
print("智能助手演示：短期记忆 + 长期记忆 + 工作记忆")
print("=" * 60)

# --- 会话 1 ---
print("\n【会话 1】建立记忆")
print("-" * 40)

print("用户: 你好")
print(f"助手: {chat('thread-1', user_id, '你好')}")

print("\n用户: 记住 我喜欢Python编程")
print(f"助手: {chat('thread-1', user_id, '记住 我喜欢Python编程')}")

print("\n用户: 我喜欢吃火锅")
print(f"助手: {chat('thread-1', user_id, '我喜欢吃火锅')}")

# --- 会话 2（新会话，测试长期记忆）---
print("\n【会话 2】新会话，测试长期记忆")
print("-" * 40)

print("用户: 你知道关于我的什么？")
print(f"助手: {chat('thread-2', user_id, '你知道关于我的什么？')}")

# --- 会话 3 ---
print("\n【会话 3】添加更多记忆")
print("-" * 40)

print("用户: 我是住在北京的")
print(f"助手: {chat('thread-3', user_id, '我是住在北京的')}")

print("\n用户: 你知道关于我的什么？")
print(f"助手: {chat('thread-3', user_id, '你知道关于我的什么？')}")

# --- 查看 Store 中的数据 ---
print("\n" + "=" * 60)
print("Store 中长期记忆数据:")
print("=" * 60)
profile = store.get((user_id, "profile"), "basic")
print(f"\n画像: {profile.value if profile else '无'}")

memories = store.search((user_id, "memories"))
print(f"\n记忆 ({len(memories)} 条):")
for m in memories:
    print(f"  - {m.value['content']}")
```

---

## 六、记忆架构图

```
┌─────────────────────────────────────────────────────────────┐
│                     LangGraph 记忆架构                        │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌───────────────────┐       ┌───────────────────────┐     │
│  │   短期记忆         │       │     长期记忆            │     │
│  │   (会话级别)       │       │     (用户级别)          │     │
│  │                   │       │                        │     │
│  │  State.messages   │       │   Store                │     │
│  │  Annotated[list,  │       │   ┌──────────────┐    │     │
│  │  operator.add]    │       │   │ 用户画像      │    │     │
│  │                   │       │   │ 用户偏好      │    │     │
│  │  作用域: Thread   │       │   │ 用户记忆      │    │     │
│  │  实现: Checkpoint │       │   │ 知识库        │    │     │
│  │                   │       │   └──────────────┘    │     │
│  │  "这次对话        │       │   作用域: 跨 Thread    │     │
│  │   发生了什么"     │       │   实现: put/search     │     │
│  └───────────────────┘       │                        │     │
│            │                 │   可选: 语义搜索        │     │
│            │                 └───────────────────────┘     │
│            ▼                                               │
│  ┌───────────────────┐                                    │
│  │   工作记忆         │                                    │
│  │   (执行级别)       │                                    │
│  │                   │                                    │
│  │  State 中的       │                                    │
│  │  任务状态字段      │                                    │
│  │  current_task,    │                                    │
│  │  task_progress    │                                    │
│  │                   │                                    │
│  │  "当前在想什么"    │                                    │
│  └───────────────────┘                                    │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## 七、API 速查

### 7.1 短期记忆（State）

```python
# 定义带记忆的状态
from typing import TypedDict, Annotated
from operator import add

class State(TypedDict):
    messages: Annotated[list[str], add]     # 追加式记忆
    items: Annotated[list, add]              # 任意列表追加
```

### 7.2 长期记忆（Store）

```python
from langgraph.store.memory import InMemoryStore

store = InMemoryStore()

# 保存
store.put(("user_id", "memories"), "key", {"content": "..."})

# 获取
item = store.get(("user_id", "memories"), "key")

# 搜索
results = store.search(("user_id", "memories"))

# 语义搜索（需配置 embedding）
results = store.search(("user_id", "memories"), query="...", limit=5)

# 删除
store.delete(("user_id", "memories"), "key")
```

### 7.3 在图中访问 Store

```python
def node(state: State, runtime: Runtime[Context]) -> dict:
    user_id = runtime.context.user_id

    # 读取
    item = runtime.store.get((user_id, "memories"), "key")

    # 写入
    runtime.store.put((user_id, "memories"), "key", {"content": "..."})

    # 搜索
    results = runtime.store.search((user_id, "memories"))

    return {"response": "done"}
```

### 7.4 编译时注入

```python
graph = builder.compile(
    checkpointer=InMemorySaver(),  # 短期记忆
    store=InMemoryStore(),          # 长期记忆
)
```

---

## 八、最佳实践

### 8.1 什么时候用什么记忆

| 问题 | 方案 |
|------|------|
| 记住当前对话内容？ | State.messages + Checkpointer |
| 记住用户名字/偏好？ | Store（长期记忆） |
| 记住之前的交互模式？ | Store + 语义搜索 |
| 跟踪任务进度？ | State 工作记忆字段 |
| 跨会话保持上下文？ | Store |

### 8.2 记忆命名空间设计

```python
# 推荐结构
("user_{user_id}", "profile")      # 用户画像
("user_{user_id}", "preferences")  # 偏好设置
("user_{user_id}", "memories")     # 用户记忆
("global", "knowledge")            # 全局知识库
```

### 8.3 记忆量控制

```python
# 只取最近 N 条记忆
memories = runtime.store.search((user_id, "memories"))
recent = memories[-10:]  # 最近 10 条

# 定期清理旧数据
# 根据业务需求实现 TTL 逻辑
```

### 8.4 生产环境

```python
# 短期记忆：使用持久化 Checkpointer
from langgraph.checkpoint.postgres import PostgresSaver
checkpointer = PostgresSaver.from_conn_string("...")

# 长期记忆：使用持久化 Store
# 根据需求选择存储后端
```

---

## 总结

```
记忆层级速查：

工作记忆 → State 字段       → "当前在想什么"     → 单次执行
短期记忆 → Checkpointer     → "这次对话发生了什么" → 会话级别
长期记忆 → Store            → "这个用户是什么样的人" → 永久
语义记忆 → Store + Embedding → "相关记忆是什么"     → 永久，可检索
```
