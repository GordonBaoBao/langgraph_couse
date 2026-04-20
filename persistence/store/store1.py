from langgraph.store.memory import InMemoryStore

store = InMemoryStore()

store.put(("user_001","preferences"),"language",{"language":"中文回复","type":"简洁"})
store.put(("user_001","facts"),"address",{"city":"北京","type":"海定"})


print(store.get(("user_001","preferences"),"language"))
print(store.get(("user_001","facts"),"address"))

print("*"*50)
print(store.search(("user_001",)))

print("*"*50)
store.delete(("user_001","preferences"),"language")
print(store.search(("user_001",)))