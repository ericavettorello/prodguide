"""
Сервис для работы с памятью пользователя
"""
from typing import Dict, Optional, List
import json
from pathlib import Path


class UserMemory:
    """Класс для хранения и управления памятью пользователя"""
    
    def __init__(self, storage_path: str = "data/user_memory.json"):
        """
        Инициализация хранилища памяти пользователя
        
        Args:
            storage_path: Путь к файлу хранения памяти
        """
        self.storage_path = Path(storage_path)
        self.memory: Dict[int, Dict] = {}
        self.load_memory()
    
    def load_memory(self) -> None:
        """Загружает память пользователей из файла"""
        try:
            if self.storage_path.exists():
                with open(self.storage_path, 'r', encoding='utf-8') as f:
                    self.memory = json.load(f)
                # Преобразуем ключи обратно в int
                self.memory = {int(k): v for k, v in self.memory.items()}
            else:
                self.memory = {}
        except Exception as e:
            print(f"Ошибка загрузки памяти: {e}")
            self.memory = {}
    
    def save_memory(self) -> None:
        """Сохраняет память пользователей в файл"""
        try:
            self.storage_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.storage_path, 'w', encoding='utf-8') as f:
                json.dump(self.memory, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"Ошибка сохранения памяти: {e}")
    
    def get_user_memory(self, user_id: int) -> Dict:
        """Получить память пользователя"""
        return self.memory.get(user_id, {})
    
    def update_user_memory(self, user_id: int, **kwargs) -> None:
        """Обновить память пользователя"""
        if user_id not in self.memory:
            self.memory[user_id] = {}
        
        self.memory[user_id].update(kwargs)
        self.save_memory()
    
    def set_preferences(self, user_id: int, preferences: Dict) -> None:
        """Установить предпочтения пользователя"""
        self.update_user_memory(user_id, preferences=preferences)
    
    def get_preferences(self, user_id: int) -> Dict:
        """Получить предпочтения пользователя"""
        user_mem = self.get_user_memory(user_id)
        return user_mem.get('preferences', {})
    
    def add_viewed_product(self, user_id: int, product_sku: str) -> None:
        """Добавить просмотренный товар"""
        user_mem = self.get_user_memory(user_id)
        viewed = user_mem.get('viewed_products', [])
        if product_sku not in viewed:
            viewed.append(product_sku)
        self.update_user_memory(user_id, viewed_products=viewed)
    
    def get_viewed_products(self, user_id: int) -> List[str]:
        """Получить список просмотренных товаров"""
        user_mem = self.get_user_memory(user_id)
        return user_mem.get('viewed_products', [])

