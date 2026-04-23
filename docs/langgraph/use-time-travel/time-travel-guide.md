# LangGraph Time Travel 

## 概述

**Time Travel（时间旅行）** 是 LangGraph 最强大的特性之一。借助 Checkpointer 记录的状态快照，你可以：

| 操作 | 说明 | 类比 |
|------|------|------|
| **Rewind（回退）** | 回到过去的某个检查点 | Git checkout 到历史 commit |
| **Replay（重放）** | 从历史检查点重新执行 | 重播录像 |
| **Fork（分支）** | 从历史检查点修改状态后继续 | Git branch + 修改后 merge |

> **前提条件**：编译图时必须传入 `checkpointer`，且每次调用都要指定 `thread_id`。

---

## 核心概念

### 检查点链

每次图执行时，Checkpointer 会在每个 **super-step** 边界自动创建快照：

```
START (step=-1)
  ↓ checkpoint_1
node_a (step=0)
  ↓ checkpoint_2
node_b (step=1)
  ↓ checkpoint_3
node_c (step=2)
  ↓ checkpoint_4
END
```

每个检查点包含：
- `values`：当前状态快照
- `next`：下一步要执行的节点
- `metadata`：执行元数据（step、source 等）
- `config`：用于定位此检查点的配置（含 `checkpoint_id`）
- `parent_config`：指向父检查点的配置

### StateSnapshot 结构

```python
StateSnapshot(
    values={'count': 2, 'history': ['A', 'B']},   # 当前状态值
    next=('node_c',),                              # 下一步执行的节点
    config={'configurable': {                      # 用于回到此检查点
        'thread_id': 'my-thread',
        'checkpoint_ns': '',
        'checkpoint_id': '1efb2c3d...'
    }},
    metadata={'step': 2, 'source': 'loop'},        # 元数据
    created_at='2024-08-29T19:19:38.821749',       # 创建时间
    parent_config={...},                           # 父检查点配置
    tasks=(),                                      # 待执行的任务
)
```

### 三种时间旅行操作

```
原始执行:  A → B → C → D

Rewind:    回到 B 之前的检查点，查看当时的状态
           状态: A 已完成, B/C/D 未执行

Replay:    从 B 之前的检查点重新 invoke
           A → B → C → D  (B/C/D 重新执行)

Fork:      从 B 之前的检查点修改状态，创建新分支
           A → B' → C' → D'  (新线程，不影响原始)
```

---

## 总结

```
┌──────────────────────────────────────────────────────────────┐
│                    LangGraph 时间旅行速查                      │
├──────────────────┬───────────────────────────────────────────┤
│ 查看历史          │ graph.get_state_history(config)           │
│ 当前状态          │ graph.get_state(config)                   │
│ 回退到检查点      │ graph.get_state(snapshot.config)          │
│ 重放             │ graph.invoke(None, snapshot.config)        │
│ 分支（修改后继续） │ fork_config = graph.update_state(...)     │
│                  │ graph.invoke(None, fork_config)           │
│ 覆盖 reducer 字段 │ graph.update_state(config, {"f": Overwrite(v)}) │
│ 指定节点输出      │ graph.update_state(config, values, as_node="X") │
└──────────────────────────────────────────────────────────────┘

关键前提：
  1. 编译时传入 checkpointer
  2. 每次调用指定 thread_id
  3. 重放时 input 传 None
```
