<script lang="ts">
    import { docState } from '$lib/state/documents.svelte';
    import { FileText, CheckCircle2, Trash2, Loader2 } from 'lucide-svelte';
    import UploadZone from './UploadZone.svelte';
</script>

<div class="flex flex-col h-full bg-gray-50 border-r border-gray-200">
    <div class="p-4 border-b border-gray-200 bg-white">
        <h2 class="text-lg font-semibold">Document Library</h2>
    </div>
    
    <div class="p-4 border-b border-gray-200">
        <UploadZone />
    </div>

    <div class="flex-1 overflow-y-auto p-4 space-y-2">
        {#each docState.documents as doc}
            <div class="flex items-center justify-between p-3 bg-white rounded shadow-sm border border-gray-200 hover:border-primary-300 transition-colors group">
                <div class="flex items-center gap-3 overflow-hidden">
                    <input 
                        type="checkbox" 
                        class="w-4 h-4 text-primary-600 rounded cursor-pointer"
                        checked={docState.selectedIds.includes(doc.id)}
                        onchange={() => docState.toggleSelection(doc.id)}
                    />
                    <div 
                        class="flex items-center gap-2 cursor-pointer hover:text-primary-600 overflow-hidden"
                        onclick={() => docState.activeDocumentId = doc.id}
                        onkeydown={(e) => e.key === 'Enter' && (docState.activeDocumentId = doc.id)}
                        role="button"
                        tabindex="0"
                    >
                        <FileText size={18} class="text-gray-400 flex-shrink-0" />
                        <span class="text-sm font-medium truncate" title={doc.filename}>{doc.filename}</span>
                    </div>
                </div>
                
                <div class="flex items-center gap-2 ml-2">
                    {#if doc.status === 'ready'}
                        <CheckCircle2 size={16} class="text-green-500 flex-shrink-0" />
                    {:else if doc.status === 'indexing'}
                        <Loader2 size={16} class="text-primary-500 animate-spin flex-shrink-0" />
                    {/if}
                    
                    <button 
                        class="p-1.5 text-gray-400 hover:text-red-500 hover:bg-red-50 rounded transition-colors opacity-0 group-hover:opacity-100"
                        onclick={(e) => { e.stopPropagation(); if(confirm('Hapus dokumen ini?')) docState.deleteDocument(doc.id); }}
                        title="Hapus Dokumen"
                    >
                        <Trash2 size={16} />
                    </button>
                </div>
            </div>
        {/each}
        
        {#if docState.documents.length === 0 && !docState.isSyncing}
            <p class="text-sm text-gray-500 text-center py-4">No documents uploaded yet.</p>
        {/if}
    </div>
</div>