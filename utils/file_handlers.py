"""
File handlers module for managing JSON data storage.
Provides CRUD operations for chats, settings, and users.
"""

import json
import os
from datetime import datetime
from typing import Dict, List, Any, Optional
import uuid


class FileHandler:
    """Handler for JSON file operations."""
    
    def __init__(self, file_path: str):
        """
        Initialize file handler.
        
        Args:
            file_path: Path to the JSON file
        """
        self.file_path = file_path
        self._ensure_file_exists()
    
    def _ensure_file_exists(self) -> None:
        """Create the file with empty data structure if it doesn't exist."""
        directory = os.path.dirname(self.file_path)
        if directory and not os.path.exists(directory):
            os.makedirs(directory)
        
        if not os.path.exists(self.file_path):
            with open(self.file_path, 'w', encoding='utf-8') as f:
                json.dump([], f, indent=2, ensure_ascii=False)
    
    def read_all(self) -> List[Dict[str, Any]]:
        """
        Read all data from the JSON file.
        
        Returns:
            List of dictionaries containing the data
        """
        try:
            with open(self.file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            return []
    
    def write_all(self, data: List[Dict[str, Any]]) -> bool:
        """
        Write all data to the JSON file.
        
        Args:
            data: List of dictionaries to write
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            with open(self.file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            return True
        except Exception:
            return False
    
    def append(self, item: Dict[str, Any]) -> bool:
        """
        Append a new item to the JSON file.
        
        Args:
            item: Dictionary to append
            
        Returns:
            bool: True if successful, False otherwise
        """
        data = self.read_all()
        data.append(item)
        return self.write_all(data)
    
    def find_by_id(self, item_id: str) -> Optional[Dict[str, Any]]:
        """
        Find an item by its ID.
        
        Args:
            item_id: ID to search for
            
        Returns:
            Dictionary if found, None otherwise
        """
        data = self.read_all()
        for item in data:
            if item.get('id') == item_id:
                return item
        return None
    
    def update_by_id(self, item_id: str, updated_data: Dict[str, Any]) -> bool:
        """
        Update an item by its ID.
        
        Args:
            item_id: ID of the item to update
            updated_data: New data for the item
            
        Returns:
            bool: True if successful, False otherwise
        """
        data = self.read_all()
        for i, item in enumerate(data):
            if item.get('id') == item_id:
                data[i] = updated_data
                return self.write_all(data)
        return False
    
    def delete_by_id(self, item_id: str) -> bool:
        """
        Delete an item by its ID.
        
        Args:
            item_id: ID of the item to delete
            
        Returns:
            bool: True if successful, False otherwise
        """
        data = self.read_all()
        filtered_data = [item for item in data if item.get('id') != item_id]
        if len(filtered_data) != len(data):
            return self.write_all(filtered_data)
        return False
    
    def clear_all(self) -> bool:
        """
        Clear all data from the file.
        
        Returns:
            bool: True if successful, False otherwise
        """
        return self.write_all([])
    
    @staticmethod
    def generate_id() -> str:
        """
        Generate a unique ID.
        
        Returns:
            str: Unique ID
        """
        return str(uuid.uuid4())
    
    @staticmethod
    def get_timestamp() -> str:
        """
        Get current timestamp in ISO format.
        
        Returns:
            str: Current timestamp
        """
        return datetime.now().isoformat()