"""
Configuration module for the AI Chatbot Application.
Handles environment variables and application settings.
"""

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Config:
    """Base configuration class."""
    
    # Flask settings
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'
    
    # Ollama settings
    OLLAMA_HOST = os.getenv('OLLAMA_HOST', 'http://localhost:11434')
    DEFAULT_MODEL = os.getenv('DEFAULT_MODEL', 'llama3.2')
    
    # Application settings
    RATE_LIMIT_ENABLED = os.getenv('RATE_LIMIT_ENABLED', 'False').lower() == 'true'
    MAX_REQUESTS_PER_MINUTE = int(os.getenv('MAX_REQUESTS_PER_MINUTE', 60))
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    
    # File paths
    DATA_DIR = 'data'
    CHATS_FILE = os.path.join(DATA_DIR, 'chats.json')
    SETTINGS_FILE = os.path.join(DATA_DIR, 'settings.json')
    USERS_FILE = os.path.join(DATA_DIR, 'users.json')
    
    # Supported models (will be populated from Ollama)
    SUPPORTED_MODELS = [
        'llama3.2',
        'llama3.1',
        'llama3',
        'mistral',
        'gemma',
        'phi',
        'deepseek',
        'mixtral',
        'codellama'
    ]
    
    # Session settings
    SESSION_TIMEOUT = 3600  # 1 hour
    
    @classmethod
    def get_available_models(cls):
        """Get list of available models from Ollama."""
        try:
            import requests
            response = requests.get(f"{cls.OLLAMA_HOST}/api/tags", timeout=5)
            if response.status_code == 200:
                models = response.json().get('models', [])
                return [model['name'] for model in models]
        except Exception:
            pass
        return cls.SUPPORTED_MODELS