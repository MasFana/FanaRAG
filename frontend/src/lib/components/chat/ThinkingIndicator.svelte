<script lang="ts">
    import { ChevronDown, ChevronRight, BrainCircuit } from 'lucide-svelte';
    
    let { text, isThinking } = $props<{ text: string, isThinking: boolean }>();
    let expanded = $state(false);

    $effect(() => {
        if (isThinking) {
            expanded = true;
        }
    });
</script>

<div class="mb-2 border border-gray-200 rounded bg-gray-50 text-sm overflow-hidden">
    <button 
        class="flex items-center gap-2 w-full p-2 text-gray-600 hover:bg-gray-100 transition-colors text-left"
        onclick={() => expanded = !expanded}
    >
        {#if expanded}
            <ChevronDown size={16} />
        {:else}
            <ChevronRight size={16} />
        {/if}
        <BrainCircuit size={16} class={isThinking ? 'animate-pulse text-primary-500' : 'text-gray-500'} />
        <span class="font-medium">{isThinking ? 'Sedang berpikir...' : 'Proses Berpikir Selesai'}</span>
    </button>
    
    {#if expanded && text}
        <div class="p-3 pt-0 text-gray-600 border-t border-gray-200 bg-white whitespace-pre-wrap font-mono text-xs">
            {text}
        </div>
    {/if}
</div>