<script lang="ts">
    import type { Message } from '$lib/state/chat.svelte';
    import ThinkingIndicator from './ThinkingIndicator.svelte';
    import { marked } from 'marked';
    import DOMPurify from 'dompurify';

    import { chatState } from '$lib/state/chat.svelte';
    import { docState } from '$lib/state/documents.svelte';
    import { FileText } from 'lucide-svelte';

    let { message, isStreaming } = $props<{ message: Message, isStreaming?: boolean }>();
    
    const isActuallyThinking = $derived(isStreaming && chatState.isThinking && message.role === 'assistant');
    
    function openDocument(index: number) {
        if (!message.sources) return;
        const source = message.sources[index];
        if (source) {
            docState.activeDocumentId = source.id;
        }
    }

    let htmlContent = $derived.by(() => {
        if (!message.content) return '';
        
        try {
            const raw = marked.parse(message.content) as string;
            const sanitized = DOMPurify.sanitize(raw);
            
            // Transform [n] into styled citations AFTER sanitization
            // We use a custom attribute data-ref to identify the citation index
            return sanitized.replace(/\[(\d+)\]/g, '<cite class="inline-flex items-center justify-center bg-primary-100 text-primary-700 font-bold px-1.5 py-0.5 mx-0.5 rounded text-[10px] cursor-pointer hover:bg-primary-200 transition-colors" data-ref="$1" title="Klik untuk lihat sumber">$1</cite>');
        } catch (e) {
            console.error("Markdown parse error:", e);
            return message.content;
        }
    });

    function handleContentClick(e: MouseEvent) {
        const target = e.target as HTMLElement;
        if (target.tagName === 'CITE' && target.dataset.ref) {
            const index = parseInt(target.dataset.ref) - 1;
            openDocument(index);
        }
    }
</script>

<div class="flex flex-col gap-1 {message.role === 'user' ? 'items-end' : 'items-start'} mb-6">
    <div class="text-xs font-semibold text-gray-500 px-1">
        {message.role === 'user' ? 'Anda' : 'Asisten AI'}
    </div>
    
    <div class="max-w-[85%] rounded-lg p-4 shadow-sm {message.role === 'user' ? 'bg-primary-600 text-white' : 'bg-white border border-gray-200'}">
        
        {#if message.role === 'assistant' && (message.thinking || isActuallyThinking)}
            <ThinkingIndicator 
                text={message.thinking || ''} 
                isThinking={isActuallyThinking} 
            />
        {/if}

        <!-- svelte-ignore a11y_click_events_have_key_events -->
        <!-- svelte-ignore a11y_no_static_element_interactions -->
        <div 
            class="prose prose-sm max-w-none {message.role === 'user' ? 'prose-invert' : ''}"
            onclick={handleContentClick}
        >
            {#if htmlContent}
                <!-- eslint-disable-next-line svelte/no-at-html-tags -->
                {@html htmlContent}
            {:else if message.content}
                <p>{message.content}</p>
            {/if}
            
            {#if isStreaming && message.role === 'assistant'}
                <span class="inline-block w-2 h-4 bg-gray-800 ml-1 animate-pulse align-middle"></span>
            {/if}
        </div>

        {#if message.role === 'assistant' && message.sources && message.sources.length > 0}
            <div class="mt-4 pt-3 border-t border-gray-100">
                <div class="text-[10px] font-bold text-gray-400 uppercase tracking-wider mb-2 flex items-center gap-1">
                    <FileText size={12} />
                    Referensi Dokumen
                </div>
                <div class="flex flex-wrap gap-2">
                    {#each message.sources as source, i}
                        <button 
                            class="flex items-center gap-1.5 px-2 py-1 bg-gray-50 border border-gray-200 rounded text-[11px] text-gray-600 max-w-[200px] hover:bg-gray-100 transition-colors"
                            onclick={() => openDocument(i)}
                        >
                            <span class="font-bold text-primary-600">[{i + 1}]</span>
                            <span class="truncate" title={source.source}>{source.source}</span>
                        </button>
                    {/each}
                </div>
            </div>
        {/if}
    </div>
</div>