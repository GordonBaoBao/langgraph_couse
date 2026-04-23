# LangGraph Persistence 持久化教程

## 概述

LangGraph 内置持久化层，将图状态保存为检查点（Checkpoints）。启用持久化后，可以实现：

| 特性 | 说明 |
|------|------|
| **Human-in-the-loop** | 人工审查、中断、审批图执行步骤 |
| **Memory** | 会话记忆，保留对话上下文 |
| **Time Travel** | 时间旅行，重放/分支历史执行 |
| **Fault Tolerance** | 容错恢复，从失败点重启 |
| **Pending Writes** | 保留成功节点的写入，重启时跳过 |

---

## 一、核心概念

### 1.1 Thread（线程）

Thread 是检查点的唯一标识符，包含一个执行序列的累积状态。

```python
config = {"configurable": {"thread_id": "conversation-1"}}
```

**关键点**：
- 必须指定 `thread_id` 才能持久化状态
- 不同 thread 的状态相互隔离
- 同一 thread 可以跨多次调用保持记忆

### 1.2 Checkpoint（检查点）

Checkpoint 是某一时刻的状态快照，在每个 **super-step** 边界创建。

```
START → node_a → node_b → END

Super-steps:
  Step 0: 输入 → 检查点1
  Step 1: node_a执行 → 检查点2  
  Step 2: node_b执行 → 检查点3
```

### 1.3 StateSnapshot 结构

```python
StateSnapshot(
    values={'foo': 'b', 'bar': ['a', 'b']},  # 当前状态值
    next=(),                                  # 下一步要执行的节点
    config={'configurable': {...}},           # 配置信息
    metadata={'source': 'loop', 'step': 2},   # 元数据
    created_at='2024-08-29T19:19:38.821749',  # 创建时间
    parent_config={...},                      # 父检查点配置
    tasks=(),                                 # 待执行任务
)
```

---

## 二、Checkpointer 选择

| Checkpointer | 适用场景 | 生产就绪 |
|--------------|---------|---------|
| `InMemorySaver` | 测试、开发 | ❌ |
| `SqliteSaver` | 本地开发、实验 | ⚠️ |
| `PostgresSaver` | 生产环境 | ✅ |
| `CosmosDBSaver` | Azure 生产环境 | ✅ |

### 2.1 InMemorySaver（测试用）

```python
from langgraph.checkpoint.memory import InMemorySaver

checkpointer = InMemorySaver()
graph = builder.compile(checkpointer=checkpointer)
```

### 2.2 SqliteSaver（本地开发）

```python
import sqlite3
from langgraph.checkpoint.sqlite import SqliteSaver

conn = sqlite3.connect("checkpoints.db", check_same_thread=False)
checkpointer = SqliteSaver(conn)
graph = builder.compile(checkpointer=checkpointer)
```

### 2.3 PostgresSaver（生产环境）

```python
from langgraph.checkpoint.postgres import PostgresSaver

checkpointer = PostgresSaver.from_conn_string(
    "postgresql://user:pass@localhost:5432/langgraph"
)
checkpointer.setup()  # 首次使用创建表
graph = builder.compile(checkpointer=checkpointer)
```

---

## 三、基本操作

### 3.1 获取状态

```python
from typing import TypedDict, Annotated
from operator import add
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver

class State(TypedDict):
    foo: str
    bar: Annotated[list[str], add]

def node_a(state: State) -> dict:
    return {"foo": "a", "bar": ["a"]}

def node_b(state: State) -> dict:
    return {"foo": "b", "bar": ["b"]}

checkpointer = InMemorySaver()

graph = (
    StateGraph(State)
    .add_node("node_a", node_a)
    .add_node("node_b", node_b)
    .add_edge(START, "node_a")
    .add_edge("node_a", "node_b")
    .add_edge("node_b", END)
    .compile(checkpointer=checkpointer)
)

config = {"configurable": {"thread_id": "demo-1"}}

result = graph.invoke({"foo": "", "bar": []}, config)
print(result)  # {'foo': 'b', 'bar': ['a', 'b']}

snapshot = graph.get_state(config)
print(f"当前状态: {snapshot.values}")
print(f"下一步: {snapshot.next}")
print(f"元数据: {snapshot.metadata}")
```

### 3.2 获取历史状态

```python
history = list(graph.get_state_history(config))

for i, snapshot in enumerate(history):
    print(f"[{i}] step={snapshot.metadata['step']}, values={snapshot.values}, next={snapshot.next}")

# [0] step=2, values={'foo': 'b', 'bar': ['a', 'b']}, next=()
# [1] step=1, values={'foo': 'a', 'bar': ['a']}, next=('node_b',)
# [2] step=0, values={'foo': '', 'bar': []}, next=('node_a',)
# [3] step=-1, values={'bar': []}, next=('__start__',)
```

### 3.3 查找特定检查点

```python
history = list(graph.get_state_history(config))

before_node_b = next(s for s in history if s.next == ("node_b",))
print(f"node_b 执行前: {before_node_b.values}")

step_1 = next(s for s in history if s.metadata["step"] == 1)
print(f"Step 1 状态: {step_1.values}")
```

### 3.4 更新状态

```python
from langgraph.types import Overwrite

snapshot = graph.get_state(config)
print(f"更新前: {snapshot.values}")

graph.update_state(config, {"foo": "updated"})

snapshot = graph.get_state(config)
print(f"更新后: {snapshot.values}")

graph.update_state(config, {"bar": Overwrite(["x", "y", "z"])})
snapshot = graph.get_state(config)
print(f"覆盖后: {snapshot.values}")
```

---

## 四、时间旅行

### 4.1 重放（Replay）

从历史检查点重新执行：

```python
from typing import TypedDict, Annotated
from operator import add
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver

class State(TypedDict):
    count: int
    history: Annotated[list[str], add]

def step_a(state: State) -> dict:
    print(f"执行 step_a, count={state['count']}")
    return {"count": state["count"] + 1, "history": ["A"]}

def step_b(state: State) -> dict:
    print(f"执行 step_b, count={state['count']}")
    return {"count": state["count"] + 1, "history": ["B"]}

def step_c(state: State) -> dict:
    print(f"执行 step_c, count={state['count']}")
    return {"count": state["count"] + 1, "history": ["C"]}

checkpointer = InMemorySaver()

graph = (
    StateGraph(State)
    .add_node("step_a", step_a)
    .add_node("step_b", step_b)
    .add_node("step_c", step_c)
    .add_edge(START, "step_a")
    .add_edge("step_a", "step_b")
    .add_edge("step_b", "step_c")
    .add_edge("step_c", END)
    .compile(checkpointer=checkpointer)
)

config = {"configurable": {"thread_id": "time-travel-demo"}}

print("=== 首次执行 ===")
result = graph.invoke({"count": 0, "history": []}, config)
print(f"结果: {result}\n")

history = list(graph.get_state_history(config))
checkpoint_before_c = next(s for s in history if s.next == ("step_c",))

print("=== 从 step_c 之前重放 ===")
print(f"检查点 ID: {checkpoint_before_c.config['configurable']['checkpoint_id']}")
replay_result = graph.invoke(None, checkpoint_before_c.config)
print(f"重放结果: {replay_result}")
```

### 4.2 分支（Fork）

从历史检查点创建分支，修改状态后继续执行：

```python
print("=== 从 step_b 之前分支 ===")
history = list(graph.get_state_history(config))
checkpoint_before_b = next(s for s in history if s.next == ("step_b",))

fork_config = graph.update_state(
    checkpoint_before_b.config,
    {"count": 100, "history": Overwrite(["FORKED"])}
)
print(f"分支后状态: count=100, history=['FORKED']")

fork_result = graph.invoke(None, fork_config)
print(f"分支执行结果: {fork_result}")
```

---

## 五、Memory Store（跨线程存储）

Checkpoint 按 thread 隔离，Store 实现跨 thread 数据共享。

### 5.1 基本用法

```python
from langgraph.store.memory import InMemoryStore
import uuid

store = InMemoryStore()

user_id = "user_123"
namespace = (user_id, "preferences")

memory_id = str(uuid.uuid4())
store.put(namespace, memory_id, {"language": "chinese", "theme": "dark"})

memories = store.search(namespace)
for m in memories:
    print(f"Key: {m.key}")
    print(f"Value: {m.value}")
    print(f"Created: {m.created_at}")
```

### 5.2 语义搜索

```python
from langchain.embeddings import init_embeddings

store = InMemoryStore(
    index={
        "embed": init_embeddings("openai:text-embedding-3-small"),
        "dims": 1536,
        "fields": ["$"]  # 嵌入所有字段
    }
)

store.put(("user_123", "memories"), str(uuid.uuid4()), {
    "content": "用户喜欢披萨和意大利菜"
})

store.put(("user_123", "memories"), str(uuid.uuid4()), {
    "content": "用户不喜欢辣的食物"
})

results = store.search(
    ("user_123", "memories"),
    query="用户对食物有什么偏好？",
    limit=3
)

for r in results:
    print(r.value)
```

### 5.3 在图中使用 Store

```python
from dataclasses import dataclass
from typing import TypedDict, Annotated
from operator import add
from langgraph.graph import StateGraph, START, END
from langgraph.store.memory import InMemoryStore
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.runtime import Runtime
import uuid

@dataclass
class Context:
    user_id: str

class State(TypedDict):
    messages: Annotated[list[str], add]
    response: str

store = InMemoryStore()
checkpointer = InMemorySaver()

def chat_node(state: State, runtime: Runtime[Context]) -> dict:
    user_id = runtime.context.user_id
    namespace = (user_id, "memories")
    
    memories = runtime.store.search(namespace)
    memory_context = "\n".join([m.value.get("content", "") for m in memories])
    
    last_message = state["messages"][-1] if state["messages"] else ""
    
    if "记住" in last_message:
        memory_content = last_message.replace("记住 ", "")
        runtime.store.put(namespace, str(uuid.uuid4()), {"content": memory_content})
        return {"response": f"已记住: {memory_content}"}
    
    if memory_context:
        return {"response": f"根据你的记忆({memory_context}), 回复: {last_message}"}
    return {"response": f"收到: {last_message}"}

graph = (
    StateGraph(State, context_schema=Context)
    .add_node("chat", chat_node)
    .add_edge(START, "chat")
    .add_edge("chat", END)
    .compile(checkpointer=checkpointer, store=store)
)

def run_conversation(thread_id: str, user_id: str, message: str):
    config = {"configurable": {"thread_id": thread_id}}
    result = graph.invoke(
        {"messages": [message], "response": ""},
        config,
        context=Context(user_id=user_id)
    )
    return result["response"]

print(run_conversation("thread-1", "alice", "你好"))
print(run_conversation("thread-1", "alice", "记住 我喜欢编程"))
print(run_conversation("thread-1", "alice", "记住 我住在北京"))

print(run_conversation("thread-2", "alice", "你知道什么关于我的？"))
```

---

## 六、容错与恢复

### 6.1 错误恢复

```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver

class State(TypedDict):
    step: int
    status: str

def step_1(state: State) -> dict:
    print("执行 Step 1")
    return {"step": 1, "status": "step_1 完成"}

def step_2(state: State) -> dict:
    print("执行 Step 2")
    if state["step"] == 1:
        raise ValueError("模拟错误!")
    return {"step": 2, "status": "step_2 完成"}

def step_3(state: State) -> dict:
    print("执行 Step 3")
    return {"step": 3, "status": "step_3 完成"}

checkpointer = InMemorySaver()

graph = (
    StateGraph(State)
    .add_node("step_1", step_1)
    .add_node("step_2", step_2)
    .add_node("step_3", step_3)
    .add_edge(START, "step_1")
    .add_edge("step_1", "step_2")
    .add_edge("step_2", "step_3")
    .add_edge("step_3", END)
    .compile(checkpointer=checkpointer)
)

config = {"configurable": {"thread_id": "error-recovery"}}

print("=== 首次执行（会在 step_2 失败）===")
try:
    graph.invoke({"step": 0, "status": ""}, config)
except ValueError as e:
    print(f"错误: {e}")

snapshot = graph.get_state(config)
print(f"失败时状态: {snapshot.values}")
print(f"待执行任务: {snapshot.tasks}")

print("\n=== 查看待执行的写入（pending writes）===")
for task in snapshot.tasks:
    if task.error:
        print(f"失败任务: {task.name}, 错误: {task.error}")

print("\n=== 修复后重新执行 ===")
graph.update_state(config, {"step": 99})
result = graph.invoke(None, config)
print(f"恢复后结果: {result}")
```

---

## 七、加密持久化

### 7.1 使用 AES 加密

```python
import sqlite3
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.checkpoint.serde.encrypted import EncryptedSerializer
import os

os.environ["LANGGRAPH_AES_KEY"] = "your-32-byte-base64-encoded-key"

serde = EncryptedSerializer.from_pycryptodome_aes()
checkpointer = SqliteSaver(sqlite3.connect("encrypted.db"), serde=serde)

graph = builder.compile(checkpointer=checkpointer)
```

### 7.2 使用 Pickle 回退

```python
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer

checkpointer = InMemorySaver(
    serde=JsonPlusSerializer(pickle_fallback=True)
)
```

---

## 八、完整示例：对话机器人

```python
from typing import TypedDict, Annotated
from operator import add
from dataclasses import dataclass
import uuid
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.store.memory import InMemoryStore
from langgraph.runtime import Runtime

@dataclass
class Context:
    user_id: str
    user_name: str

class State(TypedDict):
    messages: Annotated[list[dict], add]
    response: str

store = InMemoryStore()
checkpointer = InMemorySaver()

def analyze_message(state: State, runtime: Runtime[Context]) -> dict:
    user_id = runtime.context.user_id
    last_msg = state["messages"][-1] if state["messages"] else {}
    content = last_msg.get("content", "")
    
    if "我叫" in content:
        name = content.replace("我叫", "").strip()
        runtime.store.put(
            (user_id, "profile"),
            "name",
            {"value": name}
        )
        return {"response": f"你好 {name}! 我会记住你的名字。"}
    
    if "我叫什么" in content or "我的名字" in content:
        name_record = runtime.store.get((user_id, "profile"), "name")
        if name_record:
            return {"response": f"你叫 {name_record.value['value']}"}
        return {"response": "我还不知道你的名字，告诉我吧！"}
    
    if "记住" in content:
        memory = content.replace("记住", "").strip()
        runtime.store.put(
            (user_id, "memories"),
            str(uuid.uuid4()),
            {"content": memory, "timestamp": str(uuid.uuid1())}
        )
        return {"response": f"好的，我记住了: {memory}"}
    
    if "回忆" in content or "记得什么" in content:
        memories = runtime.store.search((user_id, "memories"))
        if memories:
            memory_list = [m.value["content"] for m in memories]
            return {"response": f"我记得这些:\n" + "\n".join(f"- {m}" for m in memory_list)}
        return {"response": "我还没有记住什么特别的事情。"}
    
    return {"response": f"收到你的消息: {content}"}

graph = (
    StateGraph(State, context_schema=Context)
    .add_node("chat", analyze_message)
    .add_edge(START, "chat")
    .add_edge("chat", END)
    .compile(checkpointer=checkpointer, store=store)
)

def chat(thread_id: str, user_id: str, user_name: str, message: str):
    config = {"configurable": {"thread_id": thread_id}}
    result = graph.invoke(
        {"messages": [{"role": "user", "content": message}], "response": ""},
        config,
        context=Context(user_id=user_id, user_name=user_name)
    )
    return result["response"]

print("=== 会话 1 ===")
print(chat("conv-1", "alice", "Alice", "你好"))
print(chat("conv-1", "alice", "Alice", "我叫张三"))
print(chat("conv-1", "alice", "Alice", "记住 我喜欢Python"))

print("\n=== 会话 2（新会话，同一用户）===")
print(chat("conv-2", "alice", "Alice", "我叫什么？"))
print(chat("conv-2", "alice", "Alice", "记得什么？"))

print("\n=== 会话 3（不同用户）===")
print(chat("conv-3", "bob", "Bob", "我叫什么？"))

print("\n=== 查看历史 ===")
history = list(graph.get_state_history({"configurable": {"thread_id": "conv-1"}}))
print(f"会话 1 共有 {len(history)} 个检查点")
```

---

## 九、Checkpoint 与 Store 对比

| 特性 | Checkpointer | Store |
|------|-------------|-------|
| 作用域 | Thread 内 | 跨 Thread |
| 数据类型 | 图状态快照 | 任意键值对 |
| 查询方式 | 时间序列、checkpoint_id | 命名空间、语义搜索 |
| 适用场景 | 会话记忆、时间旅行 | 用户画像、长期记忆 |
| 持久化 | 必须 | 可选 |

---

## 十、最佳实践

### 10.1 开发环境

```python
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.store.memory import InMemoryStore

checkpointer = InMemorySaver()
store = InMemoryStore()
graph = builder.compile(checkpointer=checkpointer, store=store)
```

### 10.2 生产环境

```python
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.store.memory import InMemoryStore

checkpointer = PostgresSaver.from_conn_string(
    "postgresql://user:pass@host:5432/langgraph"
)
checkpointer.setup()

store = InMemoryStore()  # 或使用持久化 Store

graph = builder.compile(checkpointer=checkpointer, store=store)
```

### 10.3 必须指定 thread_id

```python
config = {"configurable": {"thread_id": "unique-thread-id"}}
graph.invoke(input_state, config)
```

### 10.4 使用 Overwrite 覆盖 reducer 字段

```python
from langgraph.types import Overwrite

graph.update_state(config, {"items": Overwrite(["new_item"])})
```

### 10.5 定期清理历史

```python
from datetime import datetime, timedelta

history = list(graph.get_state_history(config))
cutoff = datetime.now() - timedelta(days=7)

for snapshot in history:
    if datetime.fromisoformat(snapshot.created_at) < cutoff:
        pass  # 实现清理逻辑
```

---

## 总结

| 功能 | 方法 | 说明 |
|------|------|------|
| 获取当前状态 | `graph.get_state(config)` | 返回 StateSnapshot |
| 获取历史 | `graph.get_state_history(config)` | 返回检查点列表 |
| 更新状态 | `graph.update_state(config, values)` | 创建新检查点 |
| 重放 | `graph.invoke(None, past_config)` | 从历史继续执行 |
| 分支 | `graph.update_state()` + `invoke()` | 修改历史后继续 |
| 跨线程存储 | `store.put/search/get` | 用户画像、长期记忆 |


docker run -d --name postgres -p 5432:5432 -e POSTGRES_PASSWORD=123456 -e POSTGRES_USER=postgres -e POSTGRES_DB=langgraph -v pg_data:/var/lib/postgresql/data --restart=always postgres:16