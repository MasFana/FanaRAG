from fastapi import APIRouter, UploadFile, File, BackgroundTasks
from fastapi.responses import StreamingResponse, FileResponse
import asyncio
import json
import os
from config import settings
from rag_pipeline import generate_doc_id, save_raw_file, ingest_pipeline, indexing_progress
from database import get_db_connection

router = APIRouter(prefix="/documents", tags=["documents"])

@router.post("/upload")
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...)
):
    doc_id = generate_doc_id()
    file_path = await save_raw_file(file, doc_id)
    background_tasks.add_task(ingest_pipeline, doc_id, file_path)
    return {"doc_id": doc_id, "status": "indexing"}

@router.get("/{doc_id}/status")
async def document_status(doc_id: str):
    async def event_generator():
        while True:
            progress = indexing_progress.get(doc_id, {"processed": 0, "total": 1, "status": "indexing"})
            yield f"data: {json.dumps(progress)}\n\n"
            if progress.get("status") in ("ready", "error"):
                break
            await asyncio.sleep(0.5)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
    )

@router.get("/{doc_id}/view")
async def document_view(doc_id: str, format: str = None):
    doc_dir = os.path.join(settings.upload_dir, doc_id)
    if os.path.exists(doc_dir):
        # Look for the actual file (usually original.*)
        files = [f for f in os.listdir(doc_dir) if f.startswith("original")]
        if files:
            file_path = os.path.join(doc_dir, files[0])
            
            # Determine content type
            import mimetypes
            content_type, _ = mimetypes.guess_type(file_path)
            
            headers = {
                "Content-Disposition": "inline",
                "X-Frame-Options": "ALLOWALL",
                "Content-Security-Policy": "frame-ancestors 'self' *"
            }
            
            return FileResponse(
                file_path, 
                media_type=content_type or "application/octet-stream",
                headers=headers
            )
    return {"error": "Not found"}

@router.delete("/{doc_id}")
async def delete_document(doc_id: str):
    try:
        # Delete from DB
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Get chunk IDs to delete from vector DB
        cursor.execute("SELECT id FROM chunks WHERE doc_id = ?", (doc_id,))
        chunk_ids = [row['id'] for row in cursor.fetchall()]
        
        cursor.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
        cursor.execute("DELETE FROM chunks WHERE doc_id = ?", (doc_id,))
        conn.commit()
        conn.close()
        
        # Delete from Vector DB
        if chunk_ids:
            vec_conn = get_vec_connection()
            vec_cursor = vec_conn.cursor()
            placeholders = ",".join(["?"] * len(chunk_ids))
            vec_cursor.execute(f"DELETE FROM vec_chunks WHERE chunk_id IN ({placeholders})", chunk_ids)
            vec_conn.commit()
            vec_conn.close()
        
        # Delete files
        doc_dir = os.path.join(settings.upload_dir, doc_id)
        if os.path.exists(doc_dir):
            import shutil
            shutil.rmtree(doc_dir)
            
        return {"status": "success", "message": f"Document {doc_id} deleted"}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@router.get("")
async def list_documents():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, filename, status, original_name FROM documents")
    docs = [dict(row) for row in cursor.fetchall()]
    # Add 'name' and 'preview_url' for frontend
    for d in docs:
        d['name'] = d['filename']
        d['preview_url'] = f"/documents/{d['id']}/view"
    conn.close()
    return docs