"""
Сервис для работы с LLM (OpenAI)
"""
import json
from pathlib import Path
from typing import List, Dict, Optional
from openai import OpenAI
from dotenv import load_dotenv
import os

load_dotenv()

try:
    from services.logger import logger
except ImportError:
    import logging
    logger = logging.getLogger(__name__)


class LLMClient:
    """Класс для работы с OpenAI API"""
    
    def __init__(self):
        """Инициализация клиента OpenAI"""
        from config import Config
        
        self.config = Config
        
        api_key = Config.OPENAI_API_KEY
        if not api_key:
            raise ValueError("OPENAI_API_KEY не найден в переменных окружения")
        
        base_url = Config.OPENAI_BASE_URL
        if not base_url:
            base_url = "https://openai.api.proxyapi.ru/v1"
            logger.warning("OPENAI_BASE_URL не установлен, используется прокси по умолчанию")
        
        # Убеждаемся, что URL заканчивается на /v1
        if not base_url.endswith('/v1'):
            if base_url.endswith('/'):
                base_url = base_url + 'v1'
            else:
                base_url = base_url + '/v1'
        
        logger.info(f"Подключение к OpenAI через: {base_url}")
        logger.info(f"Используемая модель: {Config.OPENAI_MODEL}")
        
        self.client = OpenAI(
            api_key=api_key,
            base_url=base_url
        )
        self.model = Config.OPENAI_MODEL
        self.base_url = base_url
        self.instructions_path = Path(Config.INSTRUCTIONS_PATH)
        self.system_prompt = self._load_system_prompt()
        
        if not self.system_prompt:
            logger.warning("Системная инструкция не загружена. Бот будет работать без инструкций.")
            print("⚠️  Системная инструкция не загружена. Бот будет работать без инструкций.")
    
    def _load_system_prompt(self) -> str:
        """
        Загружает системный промпт из JSON файла
        
        Поддерживает различные форматы JSON:
        - {"role": "system", "content": "..."}
        - {"content": "..."}
        - [{"role": "system", "content": "..."}]
        - Просто строка в поле "content"
        
        Returns:
            str: Содержимое системного промпта или пустая строка при ошибке
        """
        try:
            if not self.instructions_path.exists():
                print(f"⚠️  Файл инструкций не найден: {self.instructions_path}")
                return ""
            
            with open(self.instructions_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Обработка различных форматов JSON
            content = None
            
            # Формат 1: {"role": "system", "content": "..."}
            if isinstance(data, dict):
                if 'content' in data:
                    content = data['content']
                elif 'text' in data:
                    content = data['text']
                elif 'prompt' in data:
                    content = data['prompt']
                elif 'instruction' in data:
                    content = data['instruction']
            
            # Формат 2: [{"role": "system", "content": "..."}]
            elif isinstance(data, list) and len(data) > 0:
                first_item = data[0]
                if isinstance(first_item, dict):
                    content = first_item.get('content', '')
            
            # Формат 3: Просто строка
            elif isinstance(data, str):
                content = data
            
            if content:
                # Убеждаемся, что это строка
                content = str(content).strip()
                if content:
                    logger.info(f"Системная инструкция загружена ({len(content)} символов)")
                    print(f"✅ Системная инструкция загружена ({len(content)} символов)")
                    return content
                else:
                    logger.warning("Системная инструкция пуста")
                    print("⚠️  Системная инструкция пуста")
                    return ""
            else:
                logger.warning("Не удалось найти поле 'content' в JSON файле")
                print("⚠️  Не удалось найти поле 'content' в JSON файле")
                return ""
                
        except json.JSONDecodeError as e:
            logger.error(f"Ошибка парсинга JSON файла инструкций: {e}", exc_info=True)
            print(f"❌ Ошибка парсинга JSON файла инструкций: {e}")
            return ""
        except Exception as e:
            logger.error(f"Ошибка загрузки системного промпта: {e}", exc_info=True)
            print(f"❌ Ошибка загрузки системного промпта: {e}")
            if self.config.DEBUG_MODE:
                import traceback
                traceback.print_exc()
            return ""
    
    def reload_instructions(self) -> bool:
        """
        Перезагружает системную инструкцию из файла
        
        Returns:
            bool: True если инструкция успешно перезагружена
        """
        old_prompt = self.system_prompt
        self.system_prompt = self._load_system_prompt()
        
        if self.system_prompt:
            logger.info("Системная инструкция перезагружена")
            print("✅ Системная инструкция перезагружена")
            return True
        else:
            # Восстанавливаем старую инструкцию при ошибке
            self.system_prompt = old_prompt
            logger.error("Не удалось перезагрузить инструкцию")
            print("❌ Не удалось перезагрузить инструкцию")
            return False
    
    def get_instructions_info(self) -> Dict:
        """
        Возвращает информацию о загруженной инструкции
        
        Returns:
            dict: Информация об инструкции
        """
        return {
            "loaded": bool(self.system_prompt),
            "path": str(self.instructions_path),
            "exists": self.instructions_path.exists(),
            "length": len(self.system_prompt) if self.system_prompt else 0,
            "preview": self.system_prompt[:100] + "..." if self.system_prompt and len(self.system_prompt) > 100 else self.system_prompt
        }
    
    def generate_response(
        self,
        user_message: str,
        context: Optional[Dict] = None,
        catalog_info: Optional[List[Dict]] = None,
        user_memory: Optional[Dict] = None,
        faq_info: Optional[List[Dict]] = None,
        conversation_history: Optional[List[Dict[str, str]]] = None
    ) -> str:
        """
        Генерирует ответ на сообщение пользователя
        
        Args:
            user_message: Сообщение пользователя
            context: Контекст разговора
            catalog_info: Информация о товарах из каталога
            user_memory: Память пользователя
            faq_info: Информация из FAQ
            conversation_history: История диалога в формате [{"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}]
        
        Returns:
            Ответ от LLM
        """
        messages = []
        
        # Системный промпт
        if self.system_prompt:
            messages.append({
                "role": "system",
                "content": self.system_prompt
            })
        
        # Добавляем контекст пользователя
        if user_memory:
            memory_text = self._format_user_memory(user_memory)
            if memory_text:
                messages.append({
                    "role": "system",
                    "content": f"Информация о пользователе:\n{memory_text}"
                })
        
        # Добавляем информацию о товарах
        if catalog_info:
            catalog_text = self._format_catalog_info(catalog_info)
            if catalog_text:
                messages.append({
                    "role": "system",
                    "content": f"Доступные товары:\n{catalog_text}"
                })
        
        # Добавляем информацию из FAQ
        if faq_info:
            faq_text = self._format_faq_info(faq_info)
            if faq_text:
                messages.append({
                    "role": "system",
                    "content": f"Полезная информация из FAQ:\n{faq_text}"
                })
        
        # Добавляем историю диалога (короткая память)
        if conversation_history:
            # Добавляем историю перед текущим сообщением
            messages.extend(conversation_history)
            logger.debug(f"Добавлена история диалога: {len(conversation_history)} сообщений")
        
        # Сообщение пользователя
        messages.append({
            "role": "user",
            "content": user_message
        })
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=self.config.LLM_TEMPERATURE,
                max_tokens=self.config.LLM_MAX_TOKENS,
                top_p=self.config.LLM_TOP_P
            )
            return response.choices[0].message.content
        except Exception as e:
            error_msg = f"Ошибка генерации ответа: {e}"
            logger.error(error_msg, exc_info=True)
            print(error_msg)
            if self.config.DEBUG_MODE:
                import traceback
                traceback.print_exc()
            return "Извините, произошла ошибка при обработке запроса."
    
    def _format_user_memory(self, memory: Dict) -> str:
        """Форматирует память пользователя для промпта"""
        parts = []
        if 'preferences' in memory:
            prefs = memory['preferences']
            if prefs:
                parts.append(f"Предпочтения: {json.dumps(prefs, ensure_ascii=False)}")
        if 'viewed_products' in memory:
            viewed = memory.get('viewed_products', [])
            if viewed:
                parts.append(f"Просмотренные товары: {', '.join(viewed)}")
        return "\n".join(parts)
    
    def _format_catalog_info(self, products: List[Dict]) -> str:
        """Форматирует информацию о товарах для промпта"""
        if not products:
            return ""
        
        formatted = []
        for product in products[:10]:  # Ограничиваем до 10 товаров
            info = f"- {product.get('name', 'N/A')} | Цена: {product.get('price_rub', 0)} ₽"
            if 'description' in product:
                info += f" | {product['description']}"
            formatted.append(info)
        
        return "\n".join(formatted)
    
    def _format_faq_info(self, faq_items: List[Dict]) -> str:
        """Форматирует информацию из FAQ для промпта"""
        if not faq_items:
            return ""
        
        formatted = []
        for item in faq_items[:5]:  # Ограничиваем до 5 FAQ записей
            # Определяем колонки вопроса и ответа
            question = None
            answer = None
            
            # Ищем колонки с типичными названиями
            for key, value in item.items():
                key_lower = str(key).lower()
                if 'question' in key_lower or 'вопрос' in key_lower:
                    question = str(value) if value else None
                elif 'answer' in key_lower or 'ответ' in key_lower:
                    answer = str(value) if value else None
            
            # Если не нашли по названиям, берем первую и последнюю колонки
            if not question or not answer:
                keys = list(item.keys())
                if len(keys) >= 2:
                    question = str(item[keys[0]]) if keys[0] in item else None
                    answer = str(item[keys[-1]]) if keys[-1] in item else None
                elif len(keys) == 1:
                    question = str(item[keys[0]]) if keys[0] in item else None
                    answer = question
            
            if question and answer:
                formatted.append(f"Q: {question}\nA: {answer}\n")
        
        return "\n".join(formatted)

