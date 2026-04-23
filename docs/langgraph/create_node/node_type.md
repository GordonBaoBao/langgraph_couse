# LangGraph 节点定义方式

## 节点类型汇总

根据 `PastedStateNode` 类型定义：

```python
PastedStateNode: TypeAlias = (
    _Node[NodeInputT]
    | _NodeWithConfig[NodeInputT]
    | _NodeWithWriter[NodeInputT]
    | _NodeWithStore[NodeInputT]
    | _NodeWithWriterStore[NodeInputT]
    | _NodeWithConfigWriter[NodeInputT]
    | _NodeWithConfigStore[NodeInputT]
    | _NodeWithConfigWriterStore[NodeInputT]
    | _NodeWithRuntime[NodeInputT, ContextT]
    | Runnable[NodeInputT, Any]
)
```

## 类型对照表

| 类型 | 签名 | 说明 |
|------|------|------|
| `_Node` | `(state) -> dict` | 最基本形式，只接收 state |
| `_NodeWithConfig` | `(state, config) -> dict` | 可访问配置信息 |
| `_NodeWithWriter` | `(state, writer) -> dict` | 可写入流式输出 |
| `_NodeWithStore` | `(state, store) -> dict` | 可访问长期存储 |
| `_NodeWithWriterStore` | `(state, writer, store) -> dict` | Writer + Store |
| `_NodeWithConfigWriter` | `(state, config, writer) -> dict` | Config + Writer |
| `_NodeWithConfigStore` | `(state, config, store) -> dict` | Config + Store |
| `_NodeWithConfigWriterStore` | `(state, config, writer, store) -> dict` | 全部参数 |
| `_NodeWithRuntime` | `(state, runtime) -> dict` | 通过 Runtime 对象统一访问 |
| `Runnable` | LangChain Runnable | 任何 Runnable 对象 |



## 推荐

**推荐使用 `_NodeWithRuntime`**，通过 `runtime` 统一访问 `config`、`store`、`writer`。
