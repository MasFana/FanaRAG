<script lang="ts">
    import DocumentPanel from '$lib/components/DocumentPanel.svelte';
    import ChatWindow from '$lib/components/chat/ChatWindow.svelte';
    import DocumentViewer from '$lib/components/DocumentViewer.svelte';
    import { docState } from '$lib/state/documents.svelte';
</script>

<svelte:head>
    <title>FanaRAG - Local Document AI</title>
</svelte:head>

<main class="h-full flex overflow-hidden">
    <!-- Left Sidebar: Document Management -->
    <section class="w-80 flex-shrink-0 transition-all duration-300">
        <DocumentPanel />
    </section>

    <!-- Center/Right: Chat Area -->
    <section class="flex-1 min-w-[400px] shadow-2xl z-10 relative border-x border-gray-200">
        <ChatWindow />
    </section>

    <!-- Right Sidebar (Conditional): Document Viewer -->
    {#if docState.activeDocumentId}
        <section class="w-[40%] min-w-[300px] flex-shrink-0 border-l border-gray-200">
            <DocumentViewer />
        </section>
    {/if}
</main>