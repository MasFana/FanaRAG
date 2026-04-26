<script lang="ts">
    import { Send } from 'lucide-svelte';
    import { chatState } from '$lib/state/chat.svelte';
    import { docState } from '$lib/state/documents.svelte';
    import MessageBubble from './MessageBubble.svelte';
    import { onMount } from 'svelte';

    let input = $state('');
    let chatContainer: HTMLElement;
    let autoScroll = true;

    function scrollToBottom(behavior: ScrollBehavior = 'smooth') {
        if (chatContainer && autoScroll) {
            chatContainer.scrollTo({
                top: chatContainer.scrollHeight,
                behavior
            });
        }
    }

    // Detect if user is scrolling up to disable auto-scroll
    function handleScroll() {
        if (!chatContainer) return;
        const { scrollTop, scrollHeight, clientHeight } = chatContainer;
        const isAtBottom = scrollHeight - scrollTop - clientHeight < 50;
        autoScroll = isAtBottom;
    }

    $effect(() => {
        // Trigger scroll whenever messages or their contents change
        const lastMessage = chatState.messages[chatState.messages.length - 1];
        if (lastMessage) {
            // Track dependencies explicitly for Svelte 5
            lastMessage.content;
            lastMessage.thinking;
            scrollToBottom(chatState.isStreaming ? 'auto' : 'smooth');
        }
    });

    async function sendMessage() {
        if (!input.trim() || chatState.isStreaming) return;
        
        const userMsg = input;
        input = '';
        
        chatState.addMessage({
            id: crypto.randomUUID(),
            role: 'user',
            content: userMsg
        });

        // Add empty assistant message to populate
        const assistantId = crypto.randomUUID();
        chatState.addMessage({
            id: assistantId,
            role: 'assistant',
            content: '',
            thinking: ''
        });

        chatState.isStreaming = true;

        try {
            const response = await fetch('/chat/stream', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    session_id: 'default-session',
                    message: userMsg,
                    document_ids: docState.selectedIds,
                    options: {
                        temperature: 0.3,
                        max_tokens: 32768,
                        top_k_retrieval: 5,
                        thinking_mode: true
                    }
                })
            });

            if (!response.ok) throw new Error('Network error');
            if (!response.body) throw new Error('No body');

            const reader = response.body.getReader();
            const decoder = new TextDecoder();
            let buffer = '';

            while (true) {
                const { value, done } = await reader.read();
                if (done) break;

                buffer += decoder.decode(value, { stream: true });
                const lines = buffer.split('\n');
                buffer = lines.pop() || '';

                for (const line of lines) {
                    if (!line.startsWith('data: ')) continue;
                    const data = line.slice(6).trim();
                    if (data === '[DONE]') {
                        chatState.isStreaming = false;
                        return;
                    }

                    try {
                        const event = JSON.parse(data);
                        if (event.type === 'token') {
                            chatState.updateLastMessageContent(event.text);
                        } else if (event.type === 'thinking_token') {
                            chatState.updateLastMessageThinking(event.text);
                        } else if (event.type === 'thinking_start') {
                            chatState.isThinking = true;
                        } else if (event.type === 'thinking_done') {
                            chatState.isThinking = false;
                        } else if (event.type === 'chunk_retrieved') {
                            chatState.addSourceToLastMessage({
                                id: event.doc_id, // Use doc_id instead of chunk_id for viewing
                                source: event.source
                            });
                        }
                    } catch (e) {
                        // ignore parse errors for partial chunks
                    }
                }
            }
        } catch (err) {
            console.error(err);
            chatState.updateLastMessageContent('\n\n**Error:** Gagal terhubung ke server.');
        } finally {
            chatState.isStreaming = false;
            chatState.isThinking = false;
        }
    }
</script>

<div class="flex flex-col h-full bg-white relative">
    <div class="p-4 border-b border-gray-200 shadow-sm flex justify-between items-center z-10 bg-white">
        <h2 class="text-lg font-semibold">Local RAG Chat</h2>
        <span class="text-xs px-2 py-1 bg-gray-100 rounded-full text-gray-600">
            {docState.selectedIds.length} Dokumen Dipilih
        </span>
    </div>

    <div 
        bind:this={chatContainer} 
        onscroll={handleScroll}
        class="flex-1 overflow-y-auto p-4 bg-gray-50 scroll-smooth"
    >
        {#each chatState.messages as msg, i}
            <MessageBubble 
                message={msg} 
                isStreaming={chatState.isStreaming && i === chatState.messages.length - 1} 
            />
        {/each}
        
        {#if chatState.messages.length === 0}
            <div class="h-full flex items-center justify-center text-gray-400 flex-col gap-4">
                <div class="text-4xl">🤖</div>
                <p>Pilih dokumen dari panel kiri dan mulai bertanya.</p>
            </div>
        {/if}
    </div>

    <div class="p-4 bg-white border-t border-gray-200">
        <form 
            class="flex gap-2 max-w-4xl mx-auto"
            onsubmit={(e) => { e.preventDefault(); sendMessage(); }}
        >
            <input 
                type="text" 
                bind:value={input}
                placeholder="Ketik pertanyaan Anda tentang dokumen..." 
                class="flex-1 px-4 py-3 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500 shadow-sm disabled:opacity-50"
                disabled={chatState.isStreaming || docState.selectedIds.length === 0}
            />
            <button 
                type="submit" 
                class="px-5 py-3 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition-colors shadow-sm disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
                disabled={!input.trim() || chatState.isStreaming || docState.selectedIds.length === 0}
            >
                <span class="hidden sm:inline">Kirim</span>
                <Send size={18} />
            </button>
        </form>
    </div>
</div>