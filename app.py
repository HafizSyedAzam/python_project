"""
AI Chatbot Web Application - Main Flask Application
A modern AI chatbot with Ollama integration.
"""

import os
import logging
from flask import Flask, render_template, request, jsonify, session, Response
from flask_cors import CORS
from datetime import datetime
import json
import re

from config import Config
from utils.file_handlers import FileHandler
from utils.ollama_client import OllamaClient
from utils.validators import Validator

# Configure logging
logging.basicConfig(
    level=getattr(logging, Config.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)
app.secret_key = Config.SECRET_KEY
app.config['DEBUG'] = Config.DEBUG
app.config['PERMANENT_SESSION_LIFETIME'] = Config.SESSION_TIMEOUT

# Enable CORS for development
CORS(app)

# Initialize handlers
chat_handler = FileHandler(Config.CHATS_FILE)
settings_handler = FileHandler(Config.SETTINGS_FILE)
user_handler = FileHandler(Config.USERS_FILE)

# Initialize Ollama client
ollama_client = OllamaClient(Config.OLLAMA_HOST)

# Rate limiting (structure ready)
request_count = {}
MAX_REQUESTS = Config.MAX_REQUESTS_PER_MINUTE


def get_user_id():
    """Get or create user session ID."""
    if 'user_id' not in session:
        session['user_id'] = FileHandler.generate_id()
    return session['user_id']


@app.route('/')
def home():
    """Render the home page."""
    return render_template('index.html')


@app.route('/chat')
def chat_page():
    """Render the chat interface."""
    return render_template('chat.html')


@app.route('/about')
def about():
    """Render the about page."""
    return render_template('about.html')


@app.route('/contact')
def contact():
    """Render the contact page."""
    return render_template('contact.html')


@app.route('/settings')
def settings_page():
    """Render the settings page."""
    return render_template('settings.html')


@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    ollama_status = ollama_client.is_available()
    return jsonify({
        'status': 'healthy',
        'ollama': 'available' if ollama_status else 'unavailable',
        'timestamp': datetime.now().isoformat()
    }), 200


@app.route('/api/models', methods=['GET'])
def get_models():
    """Get available Ollama models."""
    try:
        models = ollama_client.get_models()
        if not models:
            models = Config.SUPPORTED_MODELS
        
        # Get current settings
        settings = settings_handler.read_all()
        current_settings = settings[0] if settings else {}
        default_model = current_settings.get('default_model', Config.DEFAULT_MODEL)
        
        return jsonify({
            'models': models,
            'default_model': default_model
        }), 200
    except Exception as e:
        logger.error(f"Error fetching models: {str(e)}")
        return jsonify({'error': 'Failed to fetch models'}), 500


@app.route('/api/chat', methods=['POST'])
def chat():
    """Handle chat messages."""
    try:
        data = request.get_json()
        
        # Validate input
        if not data:
            return jsonify({'error': 'Invalid request data'}), 400
        
        message = data.get('message', '').strip()
        model = data.get('model', Config.DEFAULT_MODEL)
        chat_id = data.get('chat_id')
        stream = data.get('stream', True)
        
        # Validate message
        if not Validator.validate_message(message):
            return jsonify({'error': 'Invalid message'}), 400
        
        # Get user settings
        settings = settings_handler.read_all()
        current_settings = settings[0] if settings else {}
        
        # Use provided model or default from settings
        model = model or current_settings.get('default_model', Config.DEFAULT_MODEL)
        temperature = current_settings.get('temperature', 0.7)
        max_tokens = current_settings.get('max_tokens', 2000)
        system_prompt = current_settings.get('system_prompt', '')
        
        # Get available models and validate
        available_models = ollama_client.get_models()
        if not available_models:
            available_models = Config.SUPPORTED_MODELS
        
        if model not in available_models:
            model = available_models[0] if available_models else Config.DEFAULT_MODEL
        
        # Generate chat ID if not provided
        if not chat_id:
            chat_id = FileHandler.generate_id()
        
        # Get chat history for context
        all_chats = chat_handler.read_all()
        chat_data = None
        messages = []
        
        if chat_id:
            for chat in all_chats:
                if chat.get('id') == chat_id:
                    chat_data = chat
                    # Get conversation history
                    if 'messages' in chat:
                        messages = chat['messages']
                    break
        
        # Add user message
        user_message = {
            'role': 'user',
            'content': message,
            'timestamp': datetime.now().isoformat()
        }
        messages.append(user_message)
        
        # Call Ollama
        try:
            # Prepare messages for Ollama
            ollama_messages = []
            if system_prompt:
                ollama_messages.append({
                    'role': 'system',
                    'content': system_prompt
                })
            ollama_messages.extend(messages)
            
            response = ollama_client.chat(
                model=model,
                messages=ollama_messages,
                stream=stream
            )
            
            if stream:
                def generate():
                    """Generate streaming response."""
                    full_response = ""
                    try:
                        for chunk in response:
                            if 'message' in chunk and 'content' in chunk['message']:
                                content = chunk['message']['content']
                                full_response += content
                                yield f"data: {json.dumps({'content': content, 'done': chunk.get('done', False)})}\n\n"
                            
                            if chunk.get('done', False):
                                # Save conversation
                                ai_message = {
                                    'role': 'assistant',
                                    'content': full_response,
                                    'timestamp': datetime.now().isoformat()
                                }
                                messages.append(ai_message)
                                
                                # Update or create chat
                                if chat_data:
                                    # Update existing chat
                                    chat_data['messages'] = messages
                                    chat_data['model'] = model
                                    chat_data['updated_at'] = datetime.now().isoformat()
                                    chat_handler.update_by_id(chat_id, chat_data)
                                else:
                                    # Create new chat
                                    new_chat = {
                                        'id': chat_id,
                                        'title': message[:50] + ('...' if len(message) > 50 else ''),
                                        'messages': messages,
                                        'model': model,
                                        'created_at': datetime.now().isoformat(),
                                        'updated_at': datetime.now().isoformat()
                                    }
                                    chat_handler.append(new_chat)
                                
                                yield f"data: {json.dumps({'done': True, 'chat_id': chat_id})}\n\n"
                                break
                    except Exception as e:
                        logger.error(f"Streaming error: {str(e)}")
                        yield f"data: {json.dumps({'error': str(e)})}\n\n"
                
                return Response(generate(), mimetype='text/event-stream')
            else:
                # Non-streaming response
                if 'message' in response and 'content' in response['message']:
                    ai_content = response['message']['content']
                else:
                    ai_content = response.get('response', '')
                
                ai_message = {
                    'role': 'assistant',
                    'content': ai_content,
                    'timestamp': datetime.now().isoformat()
                }
                messages.append(ai_message)
                
                # Save conversation
                if chat_data:
                    chat_data['messages'] = messages
                    chat_data['model'] = model
                    chat_data['updated_at'] = datetime.now().isoformat()
                    chat_handler.update_by_id(chat_id, chat_data)
                else:
                    new_chat = {
                        'id': chat_id,
                        'title': message[:50] + ('...' if len(message) > 50 else ''),
                        'messages': messages,
                        'model': model,
                        'created_at': datetime.now().isoformat(),
                        'updated_at': datetime.now().isoformat()
                    }
                    chat_handler.append(new_chat)
                
                return jsonify({
                    'response': ai_content,
                    'chat_id': chat_id,
                    'model': model
                }), 200
                
        except Exception as e:
            logger.error(f"Ollama error: {str(e)}")
            return jsonify({'error': f'Ollama error: {str(e)}'}), 500
            
    except Exception as e:
        logger.error(f"Chat error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500


@app.route('/api/history', methods=['GET'])
def get_chat_history():
    """Get all chat history for the current user."""
    try:
        all_chats = chat_handler.read_all()
        # Sort by updated_at descending
        all_chats.sort(key=lambda x: x.get('updated_at', ''), reverse=True)
        
        # Simplify response for history list
        history = []
        for chat in all_chats:
            history.append({
                'id': chat.get('id'),
                'title': chat.get('title', 'New Chat'),
                'model': chat.get('model', Config.DEFAULT_MODEL),
                'created_at': chat.get('created_at'),
                'updated_at': chat.get('updated_at'),
                'message_count': len(chat.get('messages', []))
            })
        
        return jsonify(history), 200
    except Exception as e:
        logger.error(f"Error fetching history: {str(e)}")
        return jsonify({'error': 'Failed to fetch history'}), 500


@app.route('/api/chat/<chat_id>', methods=['GET'])
def get_chat_by_id(chat_id):
    """Get a specific chat by ID."""
    try:
        if not Validator.validate_chat_id(chat_id):
            return jsonify({'error': 'Invalid chat ID'}), 400
        
        chat = chat_handler.find_by_id(chat_id)
        if not chat:
            return jsonify({'error': 'Chat not found'}), 404
        
        return jsonify(chat), 200
    except Exception as e:
        logger.error(f"Error fetching chat: {str(e)}")
        return jsonify({'error': 'Failed to fetch chat'}), 500


@app.route('/api/new-chat', methods=['POST'])
def new_chat():
    """Create a new chat conversation."""
    try:
        chat_id = FileHandler.generate_id()
        new_chat = {
            'id': chat_id,
            'title': 'New Chat',
            'messages': [],
            'model': Config.DEFAULT_MODEL,
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat()
        }
        
        if chat_handler.append(new_chat):
            return jsonify({
                'success': True,
                'chat_id': chat_id,
                'message': 'New chat created'
            }), 201
        else:
            return jsonify({'error': 'Failed to create new chat'}), 500
    except Exception as e:
        logger.error(f"Error creating new chat: {str(e)}")
        return jsonify({'error': 'Failed to create new chat'}), 500


@app.route('/api/clear-history', methods=['POST'])
def clear_history():
    """Clear all chat history."""
    try:
        if chat_handler.clear_all():
            return jsonify({
                'success': True,
                'message': 'History cleared successfully'
            }), 200
        else:
            return jsonify({'error': 'Failed to clear history'}), 500
    except Exception as e:
        logger.error(f"Error clearing history: {str(e)}")
        return jsonify({'error': 'Failed to clear history'}), 500


@app.route('/api/delete-chat', methods=['POST'])
def delete_chat():
    """Delete a specific chat."""
    try:
        data = request.get_json()
        if not data or 'chat_id' not in data:
            return jsonify({'error': 'Chat ID required'}), 400
        
        chat_id = data['chat_id']
        if not Validator.validate_chat_id(chat_id):
            return jsonify({'error': 'Invalid chat ID'}), 400
        
        if chat_handler.delete_by_id(chat_id):
            return jsonify({
                'success': True,
                'message': 'Chat deleted successfully'
            }), 200
        else:
            return jsonify({'error': 'Chat not found'}), 404
    except Exception as e:
        logger.error(f"Error deleting chat: {str(e)}")
        return jsonify({'error': 'Failed to delete chat'}), 500


@app.route('/api/settings', methods=['GET'])
def get_settings():
    """Get user settings."""
    try:
        settings = settings_handler.read_all()
        if not settings:
            # Return default settings
            default_settings = {
                'theme': 'dark',
                'default_model': Config.DEFAULT_MODEL,
                'temperature': 0.7,
                'max_tokens': 2000,
                'system_prompt': 'You are a helpful AI assistant.'
            }
            return jsonify(default_settings), 200
        
        return jsonify(settings[0]), 200
    except Exception as e:
        logger.error(f"Error fetching settings: {str(e)}")
        return jsonify({'error': 'Failed to fetch settings'}), 500


@app.route('/api/settings', methods=['POST'])
def update_settings():
    """Update user settings."""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'Invalid request data'}), 400
        
        # Validate settings
        validated_settings = Validator.validate_settings(data)
        
        # Get available models
        available_models = ollama_client.get_models()
        if not available_models:
            available_models = Config.SUPPORTED_MODELS
        
        # Validate model
        if 'default_model' in validated_settings:
            if validated_settings['default_model'] not in available_models:
                return jsonify({'error': 'Invalid model selected'}), 400
        
        # Save settings
        settings = settings_handler.read_all()
        if settings:
            # Update existing settings
            settings[0].update(validated_settings)
            if settings_handler.write_all(settings):
                return jsonify({
                    'success': True,
                    'settings': settings[0],
                    'message': 'Settings updated successfully'
                }), 200
        else:
            # Create new settings
            if settings_handler.append(validated_settings):
                return jsonify({
                    'success': True,
                    'settings': validated_settings,
                    'message': 'Settings created successfully'
                }), 201
        
        return jsonify({'error': 'Failed to save settings'}), 500
    except Exception as e:
        logger.error(f"Error updating settings: {str(e)}")
        return jsonify({'error': 'Failed to update settings'}), 500


@app.errorhandler(404)
def not_found(error):
    """404 error handler."""
    return render_template('404.html'), 404


@app.errorhandler(500)
def internal_error(error):
    """500 error handler."""
    logger.error(f"Internal server error: {str(error)}")
    return jsonify({'error': 'Internal server error'}), 500


if __name__ == '__main__':
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=Config.DEBUG
    )