/**
 * Settings module for AI Chatbot Application
 * Handles settings management and UI
 */

class SettingsManager {
    constructor() {
        this.temperatureSlider = document.getElementById('settingsTemperature');
        this.temperatureValue = document.getElementById('temperatureValue');
        this.maxTokens = document.getElementById('settingsMaxTokens');
        this.systemPrompt = document.getElementById('settingsSystemPrompt');
        this.modelSelector = document.getElementById('settingsModel');
        this.saveBtn = document.getElementById('saveSettingsBtn');
        
        this.init();
    }
    
    async init() {
        await this.loadSettings();
        await this.loadModels();
        this.setupEventListeners();
    }
    
    async loadSettings() {
        try {
            const settings = await getJSON('/api/settings');
            
            // Set values
            if (this.temperatureSlider) {
                this.temperatureSlider.value = settings.temperature || 0.7;
                this.temperatureValue.textContent = settings.temperature || 0.7;
            }
            
            if (this.maxTokens) {
                this.maxTokens.value = settings.max_tokens || 2000;
            }
            
            if (this.systemPrompt) {
                this.systemPrompt.value = settings.system_prompt || 'You are a helpful AI assistant.';
            }
        } catch (error) {
            console.error('Failed to load settings:', error);
            showToast('Failed to load settings', 'error');
        }
    }
    
    async loadModels() {
        try {
            const data = await getJSON('/api/models');
            const models = data.models || [];
            const defaultModel = data.default_model || models[0] || 'llama3.2';
            
            this.modelSelector.innerHTML = '';
            models.forEach(model => {
                const option = document.createElement('option');
                option.value = model;
                option.textContent = model;
                if (model === defaultModel) {
                    option.selected = true;
                }
                this.modelSelector.appendChild(option);
            });
        } catch (error) {
            console.error('Failed to load models:', error);
            showToast('Failed to load models', 'error');
        }
    }
    
    async saveSettings() {
        const settings = {
            default_model: this.modelSelector.value,
            temperature: parseFloat(this.temperatureSlider.value),
            max_tokens: parseInt(this.maxTokens.value),
            system_prompt: this.systemPrompt.value.trim()
        };
        
        try {
            const result = await postJSON('/api/settings', settings);
            if (result.success) {
                showToast('Settings saved successfully', 'success');
            } else {
                showToast('Failed to save settings', 'error');
            }
        } catch (error) {
            console.error('Failed to save settings:', error);
            showToast('Failed to save settings', 'error');
        }
    }
    
    setupEventListeners() {
        // Temperature slider
        if (this.temperatureSlider && this.temperatureValue) {
            this.temperatureSlider.addEventListener('input', () => {
                this.temperatureValue.textContent = this.temperatureSlider.value;
            });
        }
        
        // Save button
        if (this.saveBtn) {
            this.saveBtn.addEventListener('click', () => {
                this.saveSettings();
            });
        }
        
        // Keyboard shortcut: Ctrl+S to save
        document.addEventListener('keydown', (e) => {
            if ((e.ctrlKey || e.metaKey) && e.key === 's') {
                e.preventDefault();
                this.saveSettings();
            }
        });
    }
}

// Initialize settings when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    const settingsManager = new SettingsManager();
    window.settingsManager = settingsManager;
});