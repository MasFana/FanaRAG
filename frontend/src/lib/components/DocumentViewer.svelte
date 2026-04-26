<script lang="ts">
    import { docState } from '$lib/state/documents.svelte';
    import { X } from 'lucide-svelte';
    
    let activeDoc = $derived(docState.documents.find(d => d.id === docState.activeDocumentId));
    let isPdf = $derived(activeDoc?.filename.toLowerCase().endsWith('.pdf'));
</script>

{#if activeDoc}
    <div class="flex flex-col h-full bg-white border-l border-gray-200">
        <div class="flex items-center justify-between p-2 border-b border-gray-200 bg-gray-50">
            <span class="text-sm font-medium truncate max-w-sm px-2">{activeDoc.filename}</span>
            <button class="p-1 hover:bg-gray-200 rounded text-gray-500" onclick={() => docState.activeDocumentId = null}>
                <X size={18} />
            </button>
        </div>
        
        <div class="flex-1 overflow-hidden bg-gray-100">
            {#if isPdf}
                <iframe 
                    src={activeDoc.preview_url} 
                    title={activeDoc.filename}
                    class="w-full h-full border-none"
                ></iframe>
            {:else}
                <iframe 
                    src="{activeDoc.preview_url}?format=html" 
                    title={activeDoc.filename}
                    class="w-full h-full border-none bg-white p-4"
                ></iframe>
            {/if}
        </div>
    </div>
{/if}