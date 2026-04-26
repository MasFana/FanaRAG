<script lang="ts">
    import { Upload } from 'lucide-svelte';
    import { docState } from '$lib/state/documents.svelte';

    let isDragging = $state(false);
    let isUploading = $state(false);
    let progressText = $state('');

    async function handleFile(file: File) {
        isUploading = true;
        progressText = 'Uploading...';
        
        try {
            const formData = new FormData();
            formData.append('file', file);
            
            const res = await fetch('/documents/upload', { method: 'POST', body: formData });
            if (!res.ok) throw new Error('Upload failed');
            
            const { doc_id } = await res.json();
            
            progressText = 'Indexing...';
            
            await new Promise<void>((resolve, reject) => {
                const eventSource = new EventSource(`/documents/${doc_id}/status`);
                
                eventSource.onmessage = (e) => {
                    const data = JSON.parse(e.data);
                    if (data.processed && data.total) {
                        progressText = `Indexing: ${data.processed}/${data.total}`;
                    }
                    if (data.status === 'ready') {
                        eventSource.close();
                        docState.addDocument({
                            id: doc_id,
                            filename: file.name,
                            status: 'ready',
                            preview_url: `/documents/${doc_id}/view`
                        });
                        resolve();
                    } else if (data.status === 'error') {
                        eventSource.close();
                        reject(new Error(data.message));
                    }
                };
                
                eventSource.onerror = () => {
                    eventSource.close();
                    reject(new Error('SSE connection lost'));
                };
            });
        } catch (err) {
            console.error(err);
            alert('Upload failed');
        } finally {
            isUploading = false;
            progressText = '';
        }
    }

    function onDrop(e: DragEvent) {
        e.preventDefault();
        isDragging = false;
        if (e.dataTransfer?.files.length) {
            handleFile(e.dataTransfer.files[0]);
        }
    }
</script>

<!-- svelte-ignore a11y_no_static_element_interactions -->
<div 
    class="border-2 border-dashed rounded-lg p-6 text-center transition-colors {isDragging ? 'border-primary-500 bg-blue-50' : 'border-gray-300'}"
    ondragover={(e) => { e.preventDefault(); isDragging = true; }}
    ondragleave={() => isDragging = false}
    ondrop={onDrop}
>
    {#if isUploading}
        <div class="flex flex-col items-center gap-2 text-gray-600">
            <span class="animate-spin text-2xl">⏳</span>
            <p>{progressText}</p>
        </div>
    {:else}
        <div class="flex flex-col items-center gap-2 text-gray-500">
            <Upload size={32} />
            <p>Drag and drop a PDF, DOCX, or MD file here</p>
            <p class="text-sm">or click to select</p>
            <input 
                type="file" 
                class="hidden" 
                accept=".pdf,.docx,.md,.txt" 
                onchange={(e) => e.currentTarget.files && handleFile(e.currentTarget.files[0])}
            />
            <button class="mt-2 px-4 py-2 bg-primary-600 text-white rounded shadow-sm hover:bg-primary-500" onclick={(e) => e.currentTarget.previousElementSibling?.dispatchEvent(new MouseEvent('click'))}>
                Browse Files
            </button>
        </div>
    {/if}
</div>