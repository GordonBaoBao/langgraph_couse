"""
长期记忆：Store 基础用法
演示：跨会话保存和读取用户信息
"""
import uuid
from langgraph.store.memory import InMemoryStore


store = InMemoryStore()

# 保存用户信息（长期记忆）
store.put(("user_alice", "profile"), "basic", {
    "name": "Alice",
    "interests": ["Python", "机器学习"]
})

# 保存用户记忆
store.put(("user_alice", "memories"), str(uuid.uuid4()), {
    "content": "用户喜欢编程"
})

# 跨会话读取
profile = store.get(("user_alice", "profile"), "basic")
print(f"用户: {profile.value}")

memories = store.search(("user_alice", "memories"))
for m in memories:
    print(f"记忆: {m.value['content']}")
