/**
 * Chat module for AI Chatbot Application
 * Handles chat interface, messages, and interactions
 */

class ChatApp {
    constructor() {
        this.currentChatId = null;
        this.isLoading = false;
        this.isStreaming = false;
        this.eventSource = null;
        this.messages = [];
        this.models = [];
        this.currentModel = '';
        
        // DOM elements
        this.chatMessages = document.getElementById('chatMessages');
        this.chatInput = document.getElementById('chatInput');
        this.sendBtn = document.getElementById('sendBtn');
        this.modelSelector = document.getElementById('modelSelector');
        this.chatList = document.getElementById('chatList');
        this.chatSearch = document.getElementById('chatSearch');
        this.chatTitle = document.getElementById('chatTitle');
        this.emptyState = document.getElementById('emptyState');
        this.typingIndicator = document.getElementById('typingIndicator');
        this.newChatBtn = document.getElementById('newChatBtn');
        this.clearHistoryBtn = document.getElementById('clearHistoryBtn');
        this.exportChatBtn = document.getElementById('exportChatBtn');
        
        this.init();
    }
    
    async init() {
        await this.loadModels();
        await this.loadChatHistory();
        this.setupEventListeners();
        this.setupAutoResize();
        
        // If no chat is active, create a new one
        if (!this.currentChatId) {
            await this.createNewChat();
        }
    }
    
    async loadModels() {
        try {
            const data = await getJSON('/api/models');
            this.models = data.models || [];
            this.currentModel = data.default_model || this.models[0] || 'llama3.2';
            
            // Populate model selector
            this.modelSelector.innerHTML = '';
            this.models.forEach(model => {
                const option = document.createElement('option');
                option.value = model;
                option.textContent = model;
                if (model === this.currentModel) {
                    option.selected = true;
                }
                this.modelSelector.appendChild(option);
            });
        } catch (error) {
            console.error('Failed to load models:', error);
            showToast('Failed to load AI models', 'error');
        }
    }
    
    async loadChatHistory() {
        try {
            const history = await getJSON('/api/history');
            this.renderChatList(history);
        } catch (error) {
            console.error('Failed to load chat history:', error);
        }
    }
    
    renderChatList(history) {
        this.chatList.innerHTML = '';
        
        if (history.length === 0) {
            this.chatList.innerHTML = `
                <div style="text-align: center; color: var(--text-secondary); padding: 20px; font-size: 14px;">
                    No conversations yet. Start a new chat!
                </div>
            `;
            return;
        }
        
        history.forEach(chat => {
            const item = this.createChatItem(chat);
            this.chatList.appendChild(item);
        });
    }
    
    createChatItem(chat) {
        const div = document.createElement('div');
        div.className = `chat-item ${chat.id === this.currentChatId ? 'active' : ''}`;
        div.dataset.chatId = chat.id;
        
        div.innerHTML = `
            <div class="chat-item-title">${escapeHTML(chat.title || 'New Chat')}</div>
            <div class="chat-item-meta">
                <span>${chat.message_count || 0} messages</span>
                <span>${formatDate(chat.updated_at)}</span>
                <button class="chat-item-delete" data-id="${chat.id}" title="Delete chat">×</button>
            </div>
        `;
        
        // Click to load chat
        div.addEventListener('click', (e) => {
            if (e.target.closest('.chat-item-delete')) return;
            this.loadChat(chat.id);
        });
        
        // Delete button
        const deleteBtn = div.querySelector('.chat-item-delete');
        if (deleteBtn) {
            deleteBtn.addEventListener('click', (e) => {
                e.stopPropagation();
                this.deleteChat(chat.id);
            });
        }
        
        return div;
    }
    
    async loadChat(chatId) {
        try {
            const data = await getJSON(`/api/chat/${chatId}`);
            this.currentChatId = chatId;
            this.messages = data.messages || [];
            this.currentModel = data.model || this.currentModel;
            
            // Update model selector
            this.modelSelector.value = this.currentModel;
            
            // Update title
            this.chatTitle.textContent = data.title || 'Chat';
            
            // Render messages
            this.renderMessages();
            
            // Update active state in sidebar
            this.chatList.querySelectorAll('.chat-item').forEach(item => {
                item.classList.toggle('active', item.dataset.chatId === chatId);
            });
            
            // Scroll to bottom
            this.scrollToBottom();
        } catch (error) {
            console.error('Failed to load chat:', error);
            showToast('Failed to load chat', 'error');
        }
    }
    
    renderMessages() {
        // Clear messages except empty state and typing indicator
        const children = this.chatMessages.children;
        for (let i = children.length - 1; i >= 0; i--) {
            const child = children[i];
            if (child.id !== 'emptyState' && child.id !== 'typingIndicator') {
                child.remove();
            }
        }
        
        if (this.messages.length === 0) {
            this.emptyState.style.display = 'flex';
            return;
        }
        
        this.emptyState.style.display = 'none';
        
        this.messages.forEach(msg => {
            this.appendMessage(msg, false);
        });
        
        this.scrollToBottom();
    }
    
    appendMessage(message, animate = true) {
        const div = document.createElement('div');
        div.className = `message message-${message.role}`;
        if (animate) {
            div.style.animation = 'messageAppear 0.3s ease';
        }
        
        const content = message.role === 'assistant' 
            ? this.renderMarkdown(message.content)
            : escapeHTML(message.content);
        
        div.innerHTML = `
            <div class="message-content">${content}</div>
            <div class="message-timestamp">${formatDate(message.timestamp)}</div>
            ${message.role === 'assistant' ? this.createMessageActions() : ''}
        `;
        
        // Insert before typing indicator or at the end
        const typingIndicator = document.getElementById('typingIndicator');
        if (typingIndicator && typingIndicator.parentElement) {
            this.chatMessages.insertBefore(div, typingIndicator);
        } else {
            this.chatMessages.appendChild(div);
        }
        
        // Syntax highlighting for code blocks
        if (message.role === 'assistant') {
            div.querySelectorAll('pre code').forEach(block => {
                if (window.Prism) {
                    Prism.highlightElement(block);
                }
            });
        }
        
        // Setup message actions
        const actions = div.querySelector('.message-actions');
        if (actions) {
            this.setupMessageActions(actions, message);
        }
        
        this.scrollToBottom();
    }
    
    renderMarkdown(text) {
        if (typeof marked === 'undefined') return escapeHTML(text);
        
        try {
            // Configure marked for code highlighting
            const renderer = new marked.Renderer();
            renderer.code = function(code, language) {
                const lang = language || 'plaintext';
                return `<pre><code class="language-${lang}">${escapeHTML(code)}</code></pre>`;
            };
            
            return marked.parse(text, { renderer });
        } catch (error) {
            console.error('Markdown rendering error:', error);
            return escapeHTML(text);
        }
    }
    
    createMessageActions() {
        return `
            <div class="message-actions">
                <button class="btn-message-action" data-action="copy" title="Copy">📋 Copy</button>
                <button class="btn-message-action" data-action="regenerate" title="Regenerate">🔄 Regenerate</button>
            </div>
        `;
    }
    
    setupMessageActions(container, message) {
        const copyBtn = container.querySelector('[data-action="copy"]');
        const regenerateBtn = container.querySelector('[data-action="regenerate"]');
        
        if (copyBtn) {
            copyBtn.addEventListener('click', () => {
                navigator.clipboard.writeText(message.content);
                showToast('Copied to clipboard', 'success');
            });
        }
        
        if (regenerateBtn) {
            regenerateBtn.addEventListener('click', () => {
                // Find the last user message and regenerate
                const userMessages = this.messages.filter(m => m.role === 'user');
                if (userMessages.length > 0) {
                    const lastUserMsg = userMessages[userMessages.length - 1];
                    this.sendMessage(lastUserMsg.content, true);
                }
            });
        }
    }
    
    async sendMessage(message, regenerate = false) {
        if (this.isLoading || !message.trim()) return;
        
        this.isLoading = true;
        this.sendBtn.disabled = true;
        this.sendBtn.innerHTML = '<span>⏳</span><span>Sending...</span>';
        
        // Hide empty state
        this.emptyState.style.display = 'none';
        
        // Add user message to UI
        const userMsg = {
            role: 'user',
            content: message.trim(),
            timestamp: new Date().toISOString()
        };
        
        if (!regenerate) {
            this.messages.push(userMsg);
            this.appendMessage(userMsg);
        }
        
        // Show typing indicator
        this.showTypingIndicator();
        
        // Prepare the request
        const model = this.modelSelector.value || this.currentModel;
        const payload = {
            message: message.trim(),
            model: model,
            chat_id: this.currentChatId,
            stream: true
        };
        
        try {
            // Use EventSource for streaming
            const response = await fetch('/api/chat', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(payload)
            });
            
            if (!response.ok) {
                throw new Error(`HTTP error ${response.status}`);
            }
            
            // Process streaming response
            const reader = response.body.getReader();
            const decoder = new TextDecoder();
            let assistantMessage = '';
            let assistantMsgElement = null;
            
            while (true) {
                const { value, done } = await reader.read();
                if (done) break;
                
                const chunk = decoder.decode(value);
                const lines = chunk.split('\n');
                
                for (const line of lines) {
                    if (line.startsWith('data: ')) {
                        try {
                            const data = JSON.parse(line.slice(6));
                            
                            if (data.error) {
                                throw new Error(data.error);
                            }
                            
                            if (data.content) {
                                assistantMessage += data.content;
                                
                                // Update or create assistant message
                                if (!assistantMsgElement) {
                                    this.hideTypingIndicator();
                                    assistantMsgElement = this.createAssistantMessageElement();
                                }
                                
                                // Update content
                                const contentEl = assistantMsgElement.querySelector('.message-content');
                                if (contentEl) {
                                    contentEl.innerHTML = this.renderMarkdown(assistantMessage);
                                    // Update timestamp
                                    const timestampEl = assistantMsgElement.querySelector('.message-timestamp');
                                    if (timestampEl) {
                                        timestampEl.textContent = 'Generating...';
                                    }
                                }
                                
                                this.scrollToBottom();
                            }
                            
                            if (data.done) {
                                // Save chat ID if new
                                if (data.chat_id && data.chat_id !== this.currentChatId) {
                                    this.currentChatId = data.chat_id;
                                    this.chatTitle.textContent = 'New Chat';
                                    await this.loadChatHistory();
                                }
                                
                                // Finalize assistant message
                                if (assistantMsgElement) {
                                    const timestampEl = assistantMsgElement.querySelector('.message-timestamp');
                                    if (timestampEl) {
                                        timestampEl.textContent = formatDate(new Date().toISOString());
                                    }
                                }
                                
                                // Save message to history
                                const finalMsg = {
                                    role: 'assistant',
                                    content: assistantMessage,
                                    timestamp: new Date().toISOString()
                                };
                                this.messages.push(finalMsg);
                                
                                break;
                            }
                        } catch (e) {
                            console.warn('Parse error:', e);
                        }
                    }
                }
            }
            
            // Update chat list
            await this.loadChatHistory();
            
        } catch (error) {
            console.error('Send message error:', error);
            showToast(`Error: ${error.message}`, 'error');
            this.hideTypingIndicator();
            
            // Remove the last user message if it was a new message
            if (!regenerate) {
                this.messages.pop();
            }
        }
        
        this.isLoading = false;
        this.sendBtn.disabled = false;
        this.sendBtn.innerHTML = '<span>Send</span><span>➤</span>';
        this.chatInput.value = '';
        this.chatInput.style.height = 'auto';
        this.chatInput.focus();
    }
    
    createAssistantMessageElement() {
        const div = document.createElement('div');
        div.className = 'message message-assistant';
        
        div.innerHTML = `
            <div class="message-content"></div>
            <div class="message-timestamp">Generating...</div>
            ${this.createMessageActions()}
        `;
        
        this.chatMessages.appendChild(div);
        this.scrollToBottom();
        
        // Setup message actions
        const actions = div.querySelector('.message-actions');
        if (actions) {
            this.setupMessageActions(actions, { content: '' });
        }
        
        return div;
    }
    
    showTypingIndicator() {
        this.typingIndicator.classList.add('show');
        this.scrollToBottom();
    }
    
    hideTypingIndicator() {
        this.typingIndicator.classList.remove('show');
    }
    
    async createNewChat() {
        try {
            const data = await postJSON('/api/new-chat', {});
            if (data.success && data.chat_id) {
                this.currentChatId = data.chat_id;
                this.messages = [];
                this.chatTitle.textContent = 'New Chat';
                this.renderMessages();
                await this.loadChatHistory();
                this.chatInput.focus();
                showToast('New chat created', 'success');
            }
        } catch (error) {
            console.error('Failed to create new chat:', error);
            showToast('Failed to create new chat', 'error');
        }
    }
    
    async deleteChat(chatId) {
        if (!confirm('Delete this conversation?')) return;
        
        try {
            await postJSON('/api/delete-chat', { chat_id: chatId });
            await this.loadChatHistory();
            
            if (chatId === this.currentChatId) {
                this.currentChatId = null;
                this.messages = [];
                this.chatTitle.textContent = 'New Chat';
                this.renderMessages();
                await this.createNewChat();
            }
            
            showToast('Chat deleted', 'success');
        } catch (error) {
            console.error('Failed to delete chat:', error);
            showToast('Failed to delete chat', 'error');
        }
    }
    
    async clearHistory() {
        if (!confirm('Delete all conversations?')) return;
        
        try {
            await postJSON('/api/clear-history', {});
            await this.loadChatHistory();
            this.currentChatId = null;
            this.messages = [];
            this.chatTitle.textContent = 'New Chat';
            this.renderMessages();
            await this.createNewChat();
            showToast('History cleared', 'success');
        } catch (error) {
            console.error('Failed to clear history:', error);
            showToast('Failed to clear history', 'error');
        }
    }
    
    exportChat() {
        if (this.messages.length === 0) {
            showToast('No messages to export', 'warning');
            return;
        }
        
        // Format conversation for export
        let content = `AI Chatbot Conversation\n`;
        content += `${'='.repeat(50)}\n\n`;
        content += `Exported: ${new Date().toLocaleString()}\n`;
        content += `Model: ${this.currentModel}\n\n`;
        content += `${'='.repeat(50)}\n\n`;
        
        this.messages.forEach(msg => {
            const role = msg.role === 'user' ? '👤 User' : '🤖 Assistant';
            content += `[${role}] ${formatDate(msg.timestamp)}\n`;
            content += `${msg.content}\n`;
            content += `${'-'.repeat(30)}\n\n`;
        });
        
        downloadTXT(content, `chat-export-${Date.now()}.txt`);
        showToast('Chat exported successfully', 'success');
    }
    
    setupEventListeners() {
        // Send message on button click
        this.sendBtn.addEventListener('click', () => {
            const message = this.chatInput.value.trim();
            if (message) {
                this.sendMessage(message);
            }
        });
        
        // Send message on Enter (Shift+Enter for new line)
        this.chatInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                const message = this.chatInput.value.trim();
                if (message) {
                    this.sendMessage(message);
                }
            }
        });
        
        // Model change
        this.modelSelector.addEventListener('change', () => {
            this.currentModel = this.modelSelector.value;
        });
        
        // New chat
        this.newChatBtn.addEventListener('click', () => {
            this.createNewChat();
        });
        
        // Clear history
        this.clearHistoryBtn.addEventListener('click', () => {
            this.clearHistory();
        });
        
        // Export chat
        this.exportChatBtn.addEventListener('click', () => {
            this.exportChat();
        });
        
        // Search
        this.chatSearch.addEventListener('input', debounce((e) => {
            const query = e.target.value.toLowerCase().trim();
            const items = this.chatList.querySelectorAll('.chat-item');
            
            items.forEach(item => {
                const title = item.querySelector('.chat-item-title')?.textContent?.toLowerCase() || '';
                item.style.display = !query || title.includes(query) ? '' : 'none';
            });
        }, 300));
        
        // Suggestion chips
        this.chatMessages.querySelectorAll('.suggestion-chip').forEach(chip => {
            chip.addEventListener('click', () => {
                const prompt = chip.dataset.prompt;
                if (prompt) {
                    this.chatInput.value = prompt;
                    this.sendMessage(prompt);
                }
            });
        });
    }
    
    setupAutoResize() {
        this.chatInput.addEventListener('input', () => {
            this.chatInput.style.height = 'auto';
            this.chatInput.style.height = Math.min(this.chatInput.scrollHeight, 200) + 'px';
        });
    }
    
    scrollToBottom() {
        setTimeout(() => {
            this.chatMessages.scrollTop = this.chatMessages.scrollHeight;
        }, 100);
    }
}

// Initialize chat when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    const chatApp = new ChatApp();
    window.chatApp = chatApp;
});