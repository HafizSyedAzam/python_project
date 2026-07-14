"""
Validators module for input validation and sanitization.
"""

import re
from typing import Any, Dict, List, Optional


class Validator:
    """Input validation and sanitization utilities."""
    
    @staticmethod
    def validate_chat_id(chat_id: str) -> bool:
        """
        Validate chat ID format.
        
        Args:
            chat_id: Chat ID to validate
            
        Returns:
            bool: True if valid, False otherwise
        """
        # UUID format validation
        pattern = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
        return bool(re.match(pattern, chat_id, re.IGNORECASE))
    
    @staticmethod
    def validate_message(message: str, max_length: int = 4000) -> bool:
        """
        Validate user message.
        
        Args:
            message: Message to validate
            max_length: Maximum allowed length
            
        Returns:
            bool: True if valid, False otherwise
        """
        if not message or not isinstance(message, str):
            return False
        if len(message.strip()) == 0:
            return False
        if len(message) > max_length:
            return False
        return True
    
    @staticmethod
    def validate_model_name(model: str, available_models: List[str]) -> bool:
        """
        Validate model name.
        
        Args:
            model: Model name to validate
            available_models: List of available models
            
        Returns:
            bool: True if valid, False otherwise
        """
        if not model or not isinstance(model, str):
            return False
        return model in available_models
    
    @staticmethod
    def sanitize_input(text: str) -> str:
        """
        Sanitize user input to prevent XSS.
        
        Args:
            text: Text to sanitize
            
        Returns:
            Sanitized text
        """
        if not text:
            return ""
        
        # Remove HTML tags
        text = re.sub(r'<[^>]*>', '', text)
        
        # Escape special characters
        text = text.replace('&', '&amp;')
        text = text.replace('<', '&lt;')
        text = text.replace('>', '&gt;')
        text = text.replace('"', '&quot;')
        text = text.replace("'", '&#x27;')
        text = text.replace('/', '&#x2F;')
        
        return text
    
    @staticmethod
    def validate_email(email: str) -> bool:
        """
        Validate email address format.
        
        Args:
            email: Email to validate
            
        Returns:
            bool: True if valid, False otherwise
        """
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return bool(re.match(pattern, email))
    
    @staticmethod
    def validate_settings(settings: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate and sanitize settings.
        
        Args:
            settings: Settings dictionary
            
        Returns:
            Validated settings dictionary
        """
        validated = {}
        
        # Model selection
        if 'default_model' in settings:
            validated['default_model'] = Validator.sanitize_input(
                settings['default_model']
            )
        
        # Temperature
        if 'temperature' in settings:
            try:
                temp = float(settings['temperature'])
                validated['temperature'] = max(0.0, min(1.0, temp))
            except (ValueError, TypeError):
                validated['temperature'] = 0.7
        
        # Max tokens
        if 'max_tokens' in settings:
            try:
                tokens = int(settings['max_tokens'])
                validated['max_tokens'] = max(50, min(4000, tokens))
            except (ValueError, TypeError):
                validated['max_tokens'] = 2000
        
        # Theme
        if 'theme' in settings:
            theme = settings['theme'].lower()
            validated['theme'] = theme if theme in ['light', 'dark'] else 'dark'
        
        # System prompt
        if 'system_prompt' in settings:
            validated['system_prompt'] = Validator.sanitize_input(
                settings['system_prompt']
            )[:2000]  # Limit system prompt length
        
        return validated