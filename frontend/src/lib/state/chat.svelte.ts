export type Message = {
    id: string;
    role: 'user' | 'assistant';
    content: string;
    thinking?: string;
    sources?: { id: string; source: string; content?: string }[];
};

export function createChatState() {
    let messages = $state<Message[]>([]);
    let isStreaming = $state(false);
    let isThinking = $state(false);

    return {
        get messages() { return messages; },
        set messages(val) { messages = val; },
        get isStreaming() { return isStreaming; },
        set isStreaming(val) { isStreaming = val; },
        get isThinking() { return isThinking; },
        set isThinking(val) { isThinking = val; },
        addMessage: (msg: Message) => {
            messages = [...messages, msg];
        },
        addSourceToLastMessage: (source: { id: string; source: string }) => {
            if (messages.length === 0) return;
            const index = messages.length - 1;
            const last = messages[index];
            const sources = last.sources ? [...last.sources] : [];
            
            if (!sources.find(s => s.id === source.id)) {
                sources.push(source);
                messages[index] = {
                    ...last,
                    sources: sources
                };
            }
        },
        updateLastMessageContent: (text: string) => {
            if (messages.length === 0) return;
            const index = messages.length - 1;
            messages[index] = {
                ...messages[index],
                content: messages[index].content + text
            };
        },
        updateLastMessageThinking: (text: string) => {
            if (messages.length === 0) return;
            const index = messages.length - 1;
            const last = messages[index];
            messages[index] = {
                ...last,
                thinking: (last.thinking || '') + text
            };
        }
    };
}

export const chatState = createChatState();