from fastapi import APIRouter
from fastapi.responses import StreamingResponse
import json
import asyncio
from models import ChatRequest
import ollama
from config import settings
from rag_pipeline import hybrid_retrieve

router = APIRouter(prefix="/chat", tags=["chat"])

def sse_event(event_type: str, data: dict = None) -> str:
    payload = {"type": event_type}
    if data:
        payload.update(data)
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"

@router.post("/stream")
async def chat_stream(request: ChatRequest):
    async def rag_stream():
        yield sse_event("retrieval_start")
        
        try:
            chunks = hybrid_retrieve(request.message, request.document_ids, top_k=request.options.top_k_retrieval)
        except Exception as e:
            print(f"Retrieval Error: {e}")
            chunks = []
            
        for i, chunk in enumerate(chunks):
            yield sse_event("chunk_retrieved", {
                "chunk_id": chunk['id'], 
                "doc_id": chunk['doc_id'],
                "score": 1.0, 
                "source": chunk['filename'], 
                "page": 1
            })
            
        yield sse_event("retrieval_done", {"chunks_used": len(chunks)})
        
        context_parts = []
        for i, chunk in enumerate(chunks, 1):
            context_parts.append(f"[{i}] ({chunk['filename']})\n{chunk['content']}")
            
        context_str = "\n\n".join(context_parts)
        
        prompt = f"""Kamu adalah asisten AI teknis. Jawab pertanyaan HANYA berdasarkan konteks dokumen yang diberikan.

Aturan Ketat:
1. JAWABAN LANGSUNG: Jangan gunakan pembukaan seperti "Berdasarkan dokumen...", "Analisis saya...", atau "Berikut adalah jawabannya".
2. TANPA SLOP: Jangan jelaskan proses berpikirmu di dalam teks jawaban. Jangan bertele-tele.
3. KONTEKS SAJA: Jika informasi tidak ada di dokumen, katakan: "Informasi tidak tersedia dalam dokumen."
4. CITASI: Sertakan [n] tepat setelah pernyataan yang merujuk pada sumber.

### Dokumen Referensi:
{context_str}

### Pertanyaan:
{request.message}"""
        
        yield sse_event("generation_start")
        
        async_client = ollama.AsyncClient(host=settings.ollama_host)
        is_thinking = False
        content_token_count = 0
        thought_token_count = 0
        
        try:
            async for response_chunk in await async_client.chat(
                model=settings.llm_model, 
                messages=[{"role": "user", "content": prompt}], 
                stream=True,
                options={
                    "temperature": request.options.temperature,
                    "num_predict": request.options.max_tokens
                }
            ):
                if response_chunk.get("done"):
                    print(f"DEBUG: Ollama finished. Reason: {response_chunk.get('done_reason')}")

                # Ensure we have a message object/dict
                msg = getattr(response_chunk, "message", None)
                if msg is None and isinstance(response_chunk, dict):
                    msg = response_chunk.get("message")
                
                if msg is None:
                    continue
                
                # Check fields in both object and dict format
                def get_field(obj, field):
                    if hasattr(obj, field):
                        return getattr(obj, field)
                    if isinstance(obj, dict):
                        return obj.get(field)
                    return None

                thought = (get_field(msg, "reasoning_content") or 
                           get_field(msg, "thought") or 
                           get_field(msg, "thinking") or "")
                
                content = get_field(msg, "content") or ""

                if thought:
                    if not is_thinking:
                        print("DEBUG: Generation started with THINKING mode")
                        yield sse_event("thinking_start")
                        is_thinking = True
                    yield sse_event("thinking_token", {"text": thought})
                    thought_token_count += 1
                    await asyncio.sleep(0)
                
                if content:
                    # If model uses <thought> tags inside content instead of separate field
                    if "<thought>" in content:
                        if not is_thinking:
                            yield sse_event("thinking_start")
                            is_thinking = True
                        content = content.replace("<thought>", "")
                    
                    if "</thought>" in content:
                        parts = content.split("</thought>", 1)
                        if parts[0]:
                            yield sse_event("thinking_token", {"text": parts[0]})
                            thought_token_count += 1
                        yield sse_event("thinking_done")
                        is_thinking = False
                        content = parts[1] if len(parts) > 1 else ""
                    
                    if content:
                        # If we were in thinking mode but now have content, 
                        # and no thought field is present in this chunk, close thinking.
                        if is_thinking and not thought and "<thought>" not in content:
                             yield sse_event("thinking_done")
                             is_thinking = False

                        if is_thinking:
                            yield sse_event("thinking_token", {"text": content})
                            thought_token_count += 1
                        else:
                            yield sse_event("token", {"text": content})
                            content_token_count += 1
                        await asyncio.sleep(0)
                    
        except Exception as e:
            print(f"Ollama Error: {e}")
            yield sse_event("error", {"message": str(e)})
            
        if is_thinking:
             yield sse_event("thinking_done")

        if content_token_count == 0:
            if thought_token_count > 0:
                print("Warning: Model generated thoughts but no explicit content.")
                yield sse_event("token", {"text": "\n\n*(Model selesai berpikir tetapi tidak memberikan jawaban eksplisit di area konten. Hal ini bisa terjadi jika instruksi 'Jawab HANYA berdasarkan dokumen' sangat ketat bagi model tersebut.)*"})
            else:
                yield sse_event("token", {"text": "Maaf, model tidak memberikan jawaban. Silakan coba pertanyaan lain atau periksa koneksi Ollama Anda."})

        yield sse_event("generation_done", {"total_tokens": content_token_count + thought_token_count, "latency_ms": 0})
        yield "data: [DONE]\n\n"

    return StreamingResponse(
        rag_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
    )