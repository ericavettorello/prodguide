"""
Сервис для загрузки и работы с FAQ
"""
import pandas as pd
from pathlib import Path
from typing import List, Dict, Optional
import re

try:
    from services.logger import logger
except ImportError:
    import logging
    logger = logging.getLogger(__name__)


class FAQLoader:
    """Класс для загрузки и работы с FAQ"""
    
    def __init__(self, faq_path: str = "data/faq_20.xlsx"):
        """
        Инициализация загрузчика FAQ
        
        Args:
            faq_path: Путь к файлу FAQ
        """
        self.faq_path = Path(faq_path)
        self.faq_df: Optional[pd.DataFrame] = None
        self.question_col = None
        self.answer_col = None
        self.load_faq()
    
    def load_faq(self) -> None:
        """Загружает FAQ из Excel файла"""
        try:
            if not self.faq_path.exists():
                raise FileNotFoundError(f"FAQ файл не найден: {self.faq_path}")
            
            self.faq_df = pd.read_excel(self.faq_path)
            
            # Определяем колонки для вопроса и ответа
            self._detect_columns()
            
            # Нормализуем данные: заполняем пустые значения
            if self.question_col:
                self.faq_df[self.question_col] = self.faq_df[self.question_col].fillna('')
            if self.answer_col:
                self.faq_df[self.answer_col] = self.faq_df[self.answer_col].fillna('')
            
            logger.info(f"FAQ загружен: {len(self.faq_df)} записей")
            print(f"FAQ загружен: {len(self.faq_df)} записей")
        except Exception as e:
            logger.error(f"Ошибка загрузки FAQ: {e}", exc_info=True)
            print(f"Ошибка загрузки FAQ: {e}")
            self.faq_df = pd.DataFrame()
    
    def _detect_columns(self) -> None:
        """Автоматически определяет колонки для вопроса и ответа"""
        if self.faq_df is None or self.faq_df.empty:
            return
        
        # Ищем колонки с типичными названиями
        possible_question_names = ['question', 'вопрос', 'q', 'вопросы']
        possible_answer_names = ['answer', 'ответ', 'a', 'ответы', 'ответ_ru']
        
        # Определяем колонку вопроса
        for col in self.faq_df.columns:
            col_lower = str(col).lower()
            if any(name in col_lower for name in possible_question_names):
                self.question_col = col
                break
        
        # Если не нашли, берем первую колонку
        if not self.question_col and len(self.faq_df.columns) > 0:
            self.question_col = self.faq_df.columns[0]
        
        # Определяем колонку ответа
        for col in self.faq_df.columns:
            col_lower = str(col).lower()
            if any(name in col_lower for name in possible_answer_names):
                self.answer_col = col
                break
        
        # Если не нашли, берем последнюю колонку или вторую
        if not self.answer_col:
            if len(self.faq_df.columns) > 1:
                self.answer_col = self.faq_df.columns[-1]
            elif len(self.faq_df.columns) == 1:
                self.answer_col = self.faq_df.columns[0]
    
    def get_all_faq(self) -> List[Dict]:
        """Возвращает все записи FAQ"""
        if self.faq_df is None or self.faq_df.empty:
            return []
        return self.faq_df.to_dict('records')
    
    def search_by_question(self, query: str) -> List[Dict]:
        """Поиск FAQ по вопросу"""
        if self.faq_df is None or self.faq_df.empty or not self.question_col:
            return []
        
        query_lower = query.lower()
        mask = self.faq_df[self.question_col].astype(str).str.lower().str.contains(query_lower, na=False)
        return self.faq_df[mask].to_dict('records')
    
    def search_by_answer(self, query: str) -> List[Dict]:
        """Поиск FAQ по ответу"""
        if self.faq_df is None or self.faq_df.empty or not self.answer_col:
            return []
        
        query_lower = query.lower()
        mask = self.faq_df[self.answer_col].astype(str).str.lower().str.contains(query_lower, na=False)
        return self.faq_df[mask].to_dict('records')
    
    def search(self, query: str, max_results: Optional[int] = None) -> List[Dict]:
        """
        Комплексный поиск FAQ по ключевым словам в вопросах и ответах
        
        Args:
            query: Поисковый запрос (может содержать несколько ключевых слов)
            max_results: Максимальное количество результатов (None = без ограничений)
        
        Returns:
            Список FAQ записей, отсортированный по релевантности
        """
        if self.faq_df is None or self.faq_df.empty or not query:
            return []
        
        query_lower = query.lower().strip()
        query_words = [word.strip() for word in query_lower.split() if word.strip()]
        
        if not query_words:
            return []
        
        # Создаем копию DataFrame для работы
        df = self.faq_df.copy()
        
        # Вычисляем релевантность для каждой записи FAQ
        def calculate_relevance(row):
            score = 0
            
            # Поиск по вопросу (высший приоритет)
            if self.question_col and pd.notna(row.get(self.question_col)):
                question_text = str(row[self.question_col]).lower()
                
                # Точное совпадение всего запроса
                if query_lower in question_text:
                    score += 100
                
                # Совпадение отдельных слов
                for word in query_words:
                    if word in question_text:
                        score += 30
                        # Бонус за начало слова (более точное совпадение)
                        if question_text.startswith(word):
                            score += 10
            
            # Поиск по ответу
            if self.answer_col and pd.notna(row.get(self.answer_col)):
                answer_text = str(row[self.answer_col]).lower()
                
                # Точное совпадение всего запроса
                if query_lower in answer_text:
                    score += 50
                
                # Совпадение отдельных слов
                for word in query_words:
                    if word in answer_text:
                        score += 15
                        # Бонус за начало слова
                        if answer_text.startswith(word):
                            score += 5
            
            return score
        
        # Добавляем колонку с релевантностью
        df['_relevance'] = df.apply(calculate_relevance, axis=1)
        
        # Фильтруем записи с релевантностью > 0 и сортируем
        results_df = df[df['_relevance'] > 0].sort_values('_relevance', ascending=False)
        
        # Удаляем служебную колонку
        results_df = results_df.drop(columns=['_relevance'])
        
        # Ограничиваем количество результатов
        if max_results:
            results_df = results_df.head(max_results)
        
        return results_df.to_dict('records')
    
    def search_by_keywords(self, keywords: List[str], max_results: Optional[int] = None) -> List[Dict]:
        """
        Поиск FAQ по списку ключевых слов
        
        Args:
            keywords: Список ключевых слов для поиска
            max_results: Максимальное количество результатов
        
        Returns:
            Список FAQ записей, отсортированный по релевантности
        """
        if not keywords:
            return []
        
        query = ' '.join(keywords)
        return self.search(query, max_results)
    
    def get_random_faq(self, count: int = 1) -> List[Dict]:
        """
        Возвращает случайные записи FAQ
        
        Args:
            count: Количество записей
        
        Returns:
            Список случайных FAQ записей
        """
        if self.faq_df is None or self.faq_df.empty:
            return []
        
        if count >= len(self.faq_df):
            return self.faq_df.to_dict('records')
        
        return self.faq_df.sample(n=count).to_dict('records')

