# LangGraph Memory System - 概念总结

## 核心概念

### 记忆的分类（按作用域）

| 类型 | 作用域 | 实现方式 | 说明 |
|------|--------|---------|------|
| **短期记忆（Short-term）** | 线程级别（Thread-scoped） | `State` + `checkpointer` | 跟踪单次会话内的对话历史和状态数据（如上传文件） |
| **长期记忆（Long-term）** | 跨会话（Cross-session） | `Store` + 自定义 `namespace` | 存储用户或应用级数据，通过 namespace 隔离 |

### 记忆的分类（按人类认知模型映射）

| 记忆类型 | 存储内容 | 实现方式 | 说明 |
|---------|---------|---------|------|
| **语义记忆（Semantic Memory）** | 事实与概念 | Profile 或 Collection | 用户偏好、知识库等；Profile 适合单一持续更新的 JSON 文档，Collection 适合持续扩展的文档列表 |
| **情景记忆（Episodic Memory）** | 过去的事件或行为轨迹 | Few-shot example prompting | 之前的交互、重要事件，用于向模型展示正确的任务执行序列 |
| **程序记忆（Procedural Memory）** | 任务规则与指令 | System prompt + 动态重写 | 模型权重、代码与 system prompt 的组合，通过 Reflection 或 Meta-prompting 动态更新 |

## 记忆写入策略

### 1. 热路径写入（In the Hot Path）

- **优点**：实时可用、对用户透明
- **缺点**：增加延迟、增加逻辑复杂度
- **适用场景**：强实时性与透明度需求

### 2. 后台写入（In the Background）

- **优点**：避免阻塞主流程、逻辑解耦
- **缺点**：需合理设计触发机制（定时、cron 或事件驱动）
- **适用场景**：对延迟敏感或需复杂记忆加工的场景

## Memory Storage 机制

LangGraph 的 `Store` 是长期记忆的底层存储：

### 存储结构

- **格式**：JSON 文档
- **层级**：`namespace`（类似目录）+ `key`（类似文件名）
- **检索**：支持内容过滤 + 向量相似度搜索

### 环境配置

| 环境 | 存储类型 | 说明 |
|------|---------|------|
| **开发环境** | `InMemoryStore` | 内存存储，快速测试 |
| **生产环境** | DB-backed Store | 持久化数据库存储 |

## 最佳实践

### 短期记忆优化

- 定期修剪或遗忘过时/离题内容
- 控制 Token 成本，减少模型"分心"
- 针对 LLM context window 限制进行优化

### 语义记忆架构选型

| 类型 | 适用场景 | 注意事项 |
|------|---------|---------|
| **Profile** | 边界清晰、强结构化的数据 | 随体积增大会难以维护，建议拆分文档或采用严格解码保证 Schema 有效性 |
| **Collection** | 增量写入与高召回率 | 需处理去重/更新逻辑，推荐使用 `Trustcall` 包管理写入行为 |

### 情景记忆检索

- 优先基于用户输入筛选最相关的 few-shot 示例
- 若需更强工程控制，可使用 `LangSmith Dataset` 自定义检索管道

### 存储与检索

- 生产环境必须替换 `InMemoryStore` 为 DB-backed `Store`
- 利用 `namespace` 按 `user_id` 或业务场景分层
- 结合内容过滤与向量搜索提升检索准确率

## 与其他概念的关联

### 与 State & Context 的关联

- **短期记忆**直接构成 Agent 的 `State`，决定当前会话的 `Context` 完整性
- **长期记忆**通过 `Store` 跨会话注入上下文，弥补单次对话的信息断层

### 与人类认知模型的映射

- 借鉴心理学与 CoALA 论文
- 将人类记忆（事实/语义、经历/情景、技能/程序）直接映射至 AI Agent 架构
- 为记忆分类与设计提供理论基准

### 与 Agent 工作流的集成

- 记忆机制深度嵌入 Agent 的决策循环
- 短期记忆保障单轮连贯性
- 长期记忆支持个性化与动态 prompt rewriting
- 后台写入实现业务逻辑与记忆管理的解耦

### 与评估/调试生态

- 记忆的生成质量、检索相关性与更新准确性高度依赖 `LangSmith` 等评估工具进行闭环调优
- 确保 few-shot 选择与 profile/collection 管理策略符合预期

---
