export type Document = {
    id: string;
    filename: string;
    status: string;
    preview_url: string;
};

export function createDocumentState() {
    let documents = $state<Document[]>([]);
    let selectedIds = $state<string[]>([]);
    let activeDocumentId = $state<string | null>(null);
    let isSyncing = $state(false);

    return {
        get documents() { return documents; },
        set documents(val) { documents = val; },
        get selectedIds() { return selectedIds; },
        set selectedIds(val) { selectedIds = val; },
        get activeDocumentId() { return activeDocumentId; },
        set activeDocumentId(id) { activeDocumentId = id; },
        get isSyncing() { return isSyncing; },

        syncWithBackend: async () => {
            isSyncing = true;
            try {
                const res = await fetch('/documents');
                if (res.ok) {
                    const data = await res.json();
                    documents = data;
                    // Automatically select all documents
                    selectedIds = data.map((d: Document) => d.id);
                }
            } catch (err) {
                console.error("Sync failed:", err);
            } finally {
                isSyncing = false;
            }
        },

        toggleSelection: (id: string) => {
            if (selectedIds.includes(id)) {
                selectedIds = selectedIds.filter(sid => sid !== id);
            } else {
                selectedIds = [...selectedIds, id];
            }
        },
        addDocument: (doc: Document) => {
            documents = [...documents, doc];
            // Auto-select newly added document
            if (!selectedIds.includes(doc.id)) {
                selectedIds = [...selectedIds, doc.id];
            }
        },
        deleteDocument: async (id: string) => {
            try {
                const res = await fetch(`/documents/${id}`, { method: 'DELETE' });
                if (res.ok) {
                    documents = documents.filter(d => d.id !== id);
                    selectedIds = selectedIds.filter(sid => sid !== id);
                    if (activeDocumentId === id) activeDocumentId = null;
                }
            } catch (err) {
                console.error("Delete failed:", err);
            }
        }
    };
}

export const docState = createDocumentState();