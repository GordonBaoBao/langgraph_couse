"""
LangGraph 快照 (Checkpoint) 创建时机的源码证明

结论：快照在 4 个地方创建
"""

# ============================================================================
# 1. input 来源 - 第一次 invoke 时创建
# ============================================================================
# 位置：langgraph/pregel/main.py 第 1632 行
"""
if input_writes := deque(map_input(self.input_channels, values)):
    apply_writes(...)
    next_config = checkpointer.put(
        checkpoint_config,
        create_checkpoint(checkpoint, channels, next_step),
        {
            "source": "input",        # ← 标记为 input
            "step": next_step,
            "parents": saved.metadata.get("parents", {}) if saved else {},
        },
        ...
    )
"""

# ============================================================================
# 2. loop 来源 - 每次图执行循环后创建
# ============================================================================
# 位置：langgraph/pregel/_loop.py 第 565 行 (after_tick 方法)
"""
def after_tick(self) -> None:
    # ... 执行任务、应用写入 ...
    
    # save checkpoint
    self._put_checkpoint({"source": "loop"})  # ← 标记为 loop
"""

# _put_checkpoint 方法位置：langgraph/pregel/_loop.py 第 806 行
"""
def _put_checkpoint(self, metadata: dict) -> None:
    # ...
    self.checkpoint = create_checkpoint(
        self.checkpoint,
        self.channels if do_checkpoint else None,
        self.step,
        ...
    )
    
    if do_checkpoint and self._checkpointer_put_after_previous is not None:
        self._put_checkpoint_fut = self.submit(
            self._checkpointer_put_after_previous,
            ...,
            self.checkpoint_config,
            copy_checkpoint(self.checkpoint),
            self.checkpoint_metadata,  # ← 包含 source: loop
            new_versions,
        )
"""

# ============================================================================
# 3. update 来源 - 调用 update_state() 时创建
# ============================================================================
# 位置：langgraph/pregel/main.py 第 1593 行
"""
# save checkpoint
next_config = checkpointer.put(
    checkpoint_config,
    create_checkpoint(checkpoint, channels, step),
    {
        "source": "update",         # ← 标记为 update
        "step": step + 1,
        "parents": saved.metadata.get("parents", {}) if saved else {},
    },
    ...
)
"""

# ============================================================================
# 4. fork 来源 - 从历史 checkpoint 分支时创建
# ============================================================================
# 位置：langgraph/pregel/main.py 第 1676 行
"""
# copy checkpoint
if as_node == "__copy__":
    next_checkpoint = create_checkpoint(checkpoint, None, step)
    
    next_config = checkpointer.put(
        saved.parent_config or patch_configurable(...),
        next_checkpoint,
        {
            "source": "fork",       # ← 标记为 fork
            "step": step + 1,
            "parents": saved.metadata.get("parents", {}),
        },
        {},
    )
"""

# ============================================================================
# 核心函数：create_checkpoint
# ============================================================================
# 位置：langgraph/pregel/_checkpoint.py 第 27 行
# def create_checkpoint(checkpoint, channels, step, *, id=None, updated_channels=None):
#     """创建快照的核心函数"""
#     # 复制 checkpoint
#     # 从 channels 更新 channel_values
#     # 生成新的 checkpoint ID
#     # 返回完整的 checkpoint 数据结构

# ============================================================================
# 最终调用链
# ============================================================================
"""
invoke() / update_state()
    ↓
PregelLoop.tick()  # 执行一个 superstep
    ↓
after_tick()
    ↓
_put_checkpoint({"source": "loop"})  # 创建 loop checkpoint
    ↓
_checkpointer_put_after_previous()
    ↓
checkpointer.put()  # 实际保存到存储介质
"""
