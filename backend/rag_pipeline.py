import os
import uuid
import json
import asyncio
import struct
from datetime import datetime, timezone
from fastapi import UploadFile
import fitz  # PyMuPDF
import docx
import ollama
import numpy as np
from transformers import AutoTokenizer
import diskcache
import regex as re
import unicodedata
from config import settings
from database import get_db_connection, get_vec_connection

indexing_progress = {}
embed_cache = diskcache.Cache(settings.embed_cache_path)
# Fallback to a small default tokenizer to prevent massive downloads if Qwen3 is large, but PRD says Qwen3-4B
try:
    tokenizer = AutoTokenizer.from_pretrained(settings.tokenizer_name)
except Exception:
    tokenizer = AutoTokenizer.from_pretrained("bert-base-multilingual-cased")

def generate_doc_id() -> str:
    return str(uuid.uuid4())

async def save_raw_file(file: UploadFile, doc_id: str):
    doc_dir = os.path.join(settings.upload_dir, doc_id)
    os.makedirs(doc_dir, exist_ok=True)
    ext = os.path.splitext(file.filename)[1]
    file_path = os.path.join(doc_dir, f"original{ext}")
    content = await file.read()
    with open(file_path, "wb") as f:
        f.write(content)
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO documents (id, filename, original_name, mime_type, size_bytes, uploaded_at, status, checksum)
        VALUES (?, ?, ?, ?, ?, ?, 'indexing', ?)
    """, (doc_id, file.filename, file.filename, file.content_type or "application/octet-stream", len(content), datetime.now(timezone.utc).isoformat(), "no_checksum"))
    conn.commit()
    conn.close()
    
    return file_path

def extract_text(file_path: str) -> str:
    ext = os.path.splitext(file_path)[1].lower()
    text = ""
    if ext == ".pdf":
        doc = fitz.open(file_path)
        for page in doc:
            text += page.get_text() + "\n\n"
    elif ext == ".docx":
        doc = docx.Document(file_path)
        for para in doc.paragraphs:
            text += para.text + "\n\n"
    else:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            text = f.read()
    return text

def preprocess_indonesian(text: str) -> str:
    text = unicodedata.normalize('NFKC', text)
    text = re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', text)
    text = re.sub(r'\s+', ' ', text)
    text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', text)
    return text.strip()

def split_indonesian_sentences(text: str) -> list[str]:
    abbrev_pattern = r'(?<!\b(?:no|hal|hlm|dr|drs|prof|mr|mrs|ir|sh|se|st|mm|kh|ust|h)\b)'
    sentences = re.split(abbrev_pattern + r'\.\s+', text)
    return [s.strip() for s in sentences if s.strip()]

def chunk_indonesian(text: str, chunk_size: int = 512, chunk_overlap: int = 64):
    paragraphs = re.split(r'\n\s*\n', text)
    buffer = []
    buffer_tokens = 0
    chunk_index = 0
    
    for para in paragraphs:
        sentences = split_indonesian_sentences(para)
        for sentence in sentences:
            sent_tokens = len(tokenizer.encode(sentence, add_special_tokens=False))
            if sent_tokens > chunk_size:
                if buffer:
                    yield " ".join(buffer), buffer_tokens, chunk_index
                    chunk_index += 1
                    buffer = []
                    buffer_tokens = 0
                yield sentence[:chunk_size * 4], sent_tokens, chunk_index
                chunk_index += 1
                continue
                
            if buffer_tokens + sent_tokens > chunk_size:
                yield " ".join(buffer), buffer_tokens, chunk_index
                chunk_index += 1
                buffer = [sentence]
                buffer_tokens = sent_tokens
            else:
                buffer.append(sentence)
                buffer_tokens += sent_tokens
                
    if buffer:
        yield " ".join(buffer), buffer_tokens, chunk_index

def get_embedding(text: str, is_query: bool = False) -> list[float]:
    cache_key = f"{settings.embedding_model}:{'q' if is_query else 'p'}:{hash(text)}"
    if cache_key in embed_cache:
        return embed_cache[cache_key]
        
    input_text = f"Instruct: Given a question in Indonesian, retrieve relevant document passages that answer it\nQuery: {text}" if is_query else f"Instruct: Represent this Indonesian document passage for retrieval\nQuery: {text}"
    
    try:
        response = ollama.embed(model=settings.embedding_model, input=input_text)
        embedding = np.array(response["embeddings"][0], dtype=np.float32)
        embedding = embedding / np.linalg.norm(embedding)
        emb_list = embedding.tolist()
        embed_cache[cache_key] = emb_list
        return emb_list
    except Exception as e:
        print(f"Ollama Embed Error: {e}")
        raise e

async def ingest_pipeline(doc_id: str, file_path: str):
    try:
        indexing_progress[doc_id] = {"processed": 0, "total": 1, "status": "indexing"}
        
        text = extract_text(file_path)
        text = preprocess_indonesian(text)
        
        chunks = list(chunk_indonesian(text))
        total_chunks = len(chunks)
        if total_chunks == 0:
             total_chunks = 1
        indexing_progress[doc_id]["total"] = total_chunks
        
        conn = get_db_connection()
        cursor = conn.cursor()
        vec_conn = get_vec_connection()
        vec_cursor = vec_conn.cursor()
        
        for i, (chunk_text, token_count, chunk_idx) in enumerate(chunks):
            chunk_id = f"{doc_id}_{chunk_idx}"
            emb = get_embedding(chunk_text)
            
            cursor.execute("""
                INSERT INTO chunks (id, doc_id, content, chunk_index, token_count, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (chunk_id, doc_id, chunk_text, chunk_idx, token_count, datetime.now(timezone.utc).isoformat()))
            
            cursor.execute("""
                INSERT INTO chunks_fts (rowid, content) VALUES (?, ?)
            """, (cursor.lastrowid, chunk_text))
            
            # Serialize for sqlite-vec
            emb_bytes = struct.pack(f"{len(emb)}f", *emb)
            vec_cursor.execute("INSERT INTO vec_chunks (chunk_id, embedding) VALUES (?, ?)", (chunk_id, emb_bytes))
            
            indexing_progress[doc_id]["processed"] = i + 1
            await asyncio.sleep(0.01)
            
        cursor.execute("UPDATE documents SET status = 'ready', total_chunks = ? WHERE id = ?", (total_chunks, doc_id))
        conn.commit()
        vec_conn.commit()
        conn.close()
        vec_conn.close()
        
        indexing_progress[doc_id]["status"] = "ready"
    except Exception as e:
        print(f"Ingestion error: {e}")
        indexing_progress[doc_id]["status"] = "error"
        indexing_progress[doc_id]["message"] = str(e)
        conn = get_db_connection()
        conn.execute("UPDATE documents SET status = 'error' WHERE id = ?", (doc_id,))
        conn.commit()
        conn.close()

def hybrid_retrieve(query: str, doc_ids: list[str], top_k: int = 5, alpha: float = 0.6):
    if not doc_ids:
        return []
    
    query_embedding = get_embedding(query, is_query=True)
    
    # Vector Search
    vec_conn = get_vec_connection()
    vec_cursor = vec_conn.cursor()
    emb_bytes = struct.pack(f"{len(query_embedding)}f", *query_embedding)
    
    # Only search chunks belonging to selected doc_ids
    # We first get all matching chunk_ids from main db
    conn = get_db_connection()
    cursor = conn.cursor()
    
    placeholders = ",".join(["?"] * len(doc_ids))
    cursor.execute(f"SELECT id FROM chunks WHERE doc_id IN ({placeholders})", doc_ids)
    valid_chunk_ids = {row['id'] for row in cursor.fetchall()}
    
    vec_cursor.execute("""
        SELECT chunk_id, distance
        FROM vec_chunks
        WHERE embedding MATCH ?
        AND k = ?
    """, (emb_bytes, top_k * 5))
    
    vector_results = []
    for row in vec_cursor.fetchall():
        if row['chunk_id'] in valid_chunk_ids:
            vector_results.append((row['chunk_id'], 1.0 / (1.0 + row['distance']))) # invert distance for score
    
    vec_conn.close()
    
    # BM25 Search
    cursor.execute(f"""
        SELECT chunks.id, chunks_fts.rank as score
        FROM chunks_fts 
        JOIN chunks ON chunks.rowid = chunks_fts.rowid
        WHERE chunks_fts.content MATCH ? 
        AND chunks.doc_id IN ({placeholders})
        ORDER BY score
        LIMIT ?
    """, (query, *doc_ids, top_k * 5))
    
    bm25_results = []
    # sqlite fts5 rank is negative (more negative is better)
    for row in cursor.fetchall():
        bm25_results.append((row['id'], -row['score']))
    
    # Reciprocal Rank Fusion
    scores = {}
    
    for rank, (cid, _) in enumerate(sorted(vector_results, key=lambda x: x[1], reverse=True)):
        scores[cid] = scores.get(cid, 0) + alpha * (1 / (60 + rank + 1))
        
    for rank, (cid, _) in enumerate(sorted(bm25_results, key=lambda x: x[1], reverse=True)):
        scores[cid] = scores.get(cid, 0) + (1 - alpha) * (1 / (60 + rank + 1))
        
    top_chunks_ids = sorted(scores.keys(), key=lambda cid: scores[cid], reverse=True)[:top_k]
    
    if not top_chunks_ids:
        conn.close()
        return []
        
    placeholders = ",".join(["?"] * len(top_chunks_ids))
    # Fetch content for top chunks
    cursor.execute(f"""
        SELECT chunks.id, chunks.doc_id, chunks.content, documents.filename 
        FROM chunks 
        JOIN documents ON chunks.doc_id = documents.id 
        WHERE chunks.id IN ({placeholders})
    """, top_chunks_ids)
    
    results = [dict(row) for row in cursor.fetchall()]
    conn.close()
    
    # Sort results to match top_chunks_ids order
    result_dict = {r['id']: r for r in results}
    ordered_results = [result_dict[cid] for cid in top_chunks_ids if cid in result_dict]
    
    return ordered_results