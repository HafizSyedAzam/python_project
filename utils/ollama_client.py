"""
Ollama client module for interacting with local LLM.
Handles chat completions, model listing, and streaming.
"""

import requests
import json
from typing import Dict, Any, Optional, Generator, List
import logging

logger = logging.getLogger(__name__)


class OllamaClient:
    """Client for Ollama API integration."""
    
    def __init__(self, base_url: str = "http://localhost:11434"):
        """
        Initialize the Ollama client.
        
        Args:
            base_url: Ollama server base URL
        """
        self.base_url = base_url.rstrip('/')
        self.session = requests.Session()
        self.session.headers.update({'Content-Type': 'application/json'})
    
    def get_models(self) -> List[str]:
        """
        Get list of available models from Ollama.
        
        Returns:
            List of model names
        """
        try:
            response = self.session.get(f"{self.base_url}/api/tags", timeout=5)
            if response.status_code == 200:
                data = response.json()
                return [model['name'] for model in data.get('models', [])]
        except Exception as e:
            logger.error(f"Error fetching models: {str(e)}")
        return []
    
    def generate(self, 
                 model: str, 
                 prompt: str, 
                 system_prompt: Optional[str] = None,
                 stream: bool = True,
                 temperature: float = 0.7,
                 max_tokens: int = 2000) -> Dict[str, Any] | Generator:
        """
        Generate a response from the model.
        
        Args:
            model: Model name
            prompt: User prompt
            system_prompt: Optional system prompt
            stream: Whether to stream the response
            temperature: Temperature for generation
            max_tokens: Maximum tokens to generate
            
        Returns:
            Response data or generator for streaming
        """
        payload = {
            "model": model,
            "prompt": prompt,
            "stream": stream,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens
            }
        }
        
        if system_prompt:
            payload["system"] = system_prompt
        
        try:
            if stream:
                return self._stream_generate(payload)
            else:
                return self._generate_single(payload)
        except Exception as e:
            logger.error(f"Error generating response: {str(e)}")
            raise
    
    def _generate_single(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate a single non-streaming response.
        
        Args:
            payload: Request payload
            
        Returns:
            Response data
        """
        response = self.session.post(
            f"{self.base_url}/api/generate",
            json=payload,
            timeout=30
        )
        response.raise_for_status()
        return response.json()
    
    def _stream_generate(self, payload: Dict[str, Any]) -> Generator:
        """
        Generate a streaming response.
        
        Args:
            payload: Request payload
            
        Yields:
            Chunks of the response
        """
        response = self.session.post(
            f"{self.base_url}/api/generate",
            json=payload,
            stream=True,
            timeout=30
        )
        response.raise_for_status()
        
        for line in response.iter_lines():
            if line:
                try:
                    chunk = json.loads(line.decode('utf-8'))
                    yield chunk
                except json.JSONDecodeError:
                    continue
                
                # Check if the generation is complete
                if chunk.get('done', False):
                    break
    
    def is_available(self) -> bool:
        """
        Check if Ollama server is available.
        
        Returns:
            bool: True if available, False otherwise
        """
        try:
            response = self.session.get(f"{self.base_url}/api/tags", timeout=2)
            return response.status_code == 200
        except Exception:
            return False
    
    def pull_model(self, model_name: str) -> Generator:
        """
        Pull a model from Ollama registry.
        
        Args:
            model_name: Name of the model to pull
            
        Yields:
            Progress updates
        """
        payload = {
            "name": model_name,
            "stream": True
        }
        
        response = self.session.post(
            f"{self.base_url}/api/pull",
            json=payload,
            stream=True,
            timeout=300
        )
        response.raise_for_status()
        
        for line in response.iter_lines():
            if line:
                try:
                    chunk = json.loads(line.decode('utf-8'))
                    yield chunk
                except json.JSONDecodeError:
                    continue
    
    def chat(self,
             model: str,
             messages: List[Dict[str, str]],
             stream: bool = True) -> Dict[str, Any] | Generator:
        """
        Chat completion endpoint.
        
        Args:
            model: Model name
            messages: List of message dictionaries with 'role' and 'content'
            stream: Whether to stream the response
            
        Returns:
            Response data or generator for streaming
        """
        payload = {
            "model": model,
            "messages": messages,
            "stream": stream
        }
        
        try:
            if stream:
                return self._stream_chat(payload)
            else:
                return self._chat_single(payload)
        except Exception as e:
            logger.error(f"Error in chat: {str(e)}")
            raise
    
    def _chat_single(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Single chat completion.
        
        Args:
            payload: Request payload
            
        Returns:
            Response data
        """
        response = self.session.post(
            f"{self.base_url}/api/chat",
            json=payload,
            timeout=30
        )
        response.raise_for_status()
        return response.json()
    
    def _stream_chat(self, payload: Dict[str, Any]) -> Generator:
        """
        Streaming chat completion.
        
        Args:
            payload: Request payload
            
        Yields:
            Chunks of the response
        """
        response = self.session.post(
            f"{self.base_url}/api/chat",
            json=payload,
            stream=True,
            timeout=30
        )
        response.raise_for_status()
        
        for line in response.iter_lines():
            if line:
                try:
                    chunk = json.loads(line.decode('utf-8'))
                    yield chunk
                except json.JSONDecodeError:
                    continue