<script>
    import '../app.css';
    import { docState } from '$lib/state/documents.svelte';
    import { onMount } from 'svelte';
    
    let { children } = $props();

    onMount(() => {
        docState.syncWithBackend();
    });
</script>

<div class="h-screen w-screen overflow-hidden text-gray-800 antialiased selection:bg-primary-200">
    {@render children()}
</div>