import ollama
client = ollama.Client(host="http://localhost:11434")
try:
    full_content = ""
    full_thought = ""
    for chunk in client.chat(
        model="tripolskypetr/qwen3.5-uncensored-aggressive:4b", 
        messages=[{"role": "user", "content": "Hello! Explain how RAG works in 2 sentences."}], 
        stream=True
    ):
        msg = chunk.get("message", {})
        thought = msg.get("thought", "") or getattr(msg, "thought", "")
        content = msg.get("content", "") or getattr(msg, "content", "")
        if thought: full_thought += thought
        if content: full_content += content
    print("FULL THOUGHT:", repr(full_thought))
    print("FULL CONTENT:", repr(full_content))
except Exception as e:
    print(f"Error: {e}")
