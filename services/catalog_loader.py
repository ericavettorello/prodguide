"""
Сервис для загрузки и работы с каталогом товаров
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


class CatalogLoader:
    """Класс для загрузки и работы с каталогом товаров"""
    
    def __init__(self, catalog_path: str = "data/catalog_fermer_50.xlsx"):
        """
        Инициализация загрузчика каталога
        
        Args:
            catalog_path: Путь к файлу каталога
        """
        self.catalog_path = Path(catalog_path)
        self.catalog_df: Optional[pd.DataFrame] = None
        self.load_catalog()
    
    def load_catalog(self) -> None:
        """Загружает каталог из Excel файла"""
        try:
            if not self.catalog_path.exists():
                raise FileNotFoundError(f"Каталог не найден: {self.catalog_path}")
            
            self.catalog_df = pd.read_excel(self.catalog_path)
            # Нормализуем данные: заполняем пустые значения
            self.catalog_df = self.catalog_df.fillna({
                'tags': '',
                'description': '',
                'category': '',
                'name': ''
            })
            logger.info(f"Каталог загружен: {len(self.catalog_df)} товаров")
            print(f"Каталог загружен: {len(self.catalog_df)} товаров")
        except Exception as e:
            logger.error(f"Ошибка загрузки каталога: {e}", exc_info=True)
            print(f"Ошибка загрузки каталога: {e}")
            self.catalog_df = pd.DataFrame()
    
    def get_all_products(self) -> List[Dict]:
        """Возвращает все товары из каталога"""
        if self.catalog_df is None or self.catalog_df.empty:
            return []
        return self.catalog_df.to_dict('records')
    
    def get_available_products(self) -> List[Dict]:
        """Возвращает только товары в наличии"""
        if self.catalog_df is None or self.catalog_df.empty:
            return []
        
        available = self.catalog_df[self.catalog_df['in_stock_qty'] > 0]
        return available.to_dict('records')
    
    def search_by_name(self, query: str) -> List[Dict]:
        """Поиск товаров по названию"""
        if self.catalog_df is None or self.catalog_df.empty:
            return []
        
        query_lower = query.lower()
        if 'name' not in self.catalog_df.columns:
            return []
        
        mask = self.catalog_df['name'].astype(str).str.lower().str.contains(query_lower, na=False)
        return self.catalog_df[mask].to_dict('records')
    
    def search_by_category(self, category: str) -> List[Dict]:
        """Поиск товаров по категории"""
        if self.catalog_df is None or self.catalog_df.empty:
            return []
        
        category_lower = category.lower()
        if 'category' not in self.catalog_df.columns:
            return []
        
        mask = self.catalog_df['category'].astype(str).str.lower().str.contains(category_lower, na=False)
        return self.catalog_df[mask].to_dict('records')
    
    def search_by_tags(self, query: str) -> List[Dict]:
        """Поиск товаров по тегам"""
        if self.catalog_df is None or self.catalog_df.empty:
            return []
        
        if 'tags' not in self.catalog_df.columns:
            return []
        
        query_lower = query.lower()
        # Теги могут быть строкой или списком, обрабатываем оба случая
        def check_tags(tags_value):
            if pd.isna(tags_value) or tags_value == '':
                return False
            tags_str = str(tags_value).lower()
            return query_lower in tags_str
        
        mask = self.catalog_df['tags'].apply(check_tags)
        return self.catalog_df[mask].to_dict('records')
    
    def search_by_description(self, query: str) -> List[Dict]:
        """Поиск товаров по описанию"""
        if self.catalog_df is None or self.catalog_df.empty:
            return []
        
        if 'description' not in self.catalog_df.columns:
            return []
        
        query_lower = query.lower()
        mask = self.catalog_df['description'].astype(str).str.lower().str.contains(query_lower, na=False)
        return self.catalog_df[mask].to_dict('records')
    
    def search(self, query: str, max_results: Optional[int] = None, only_available: bool = True) -> List[Dict]:
        """
        Комплексный поиск по всем полям каталога (название, категория, теги, описание)
        
        Args:
            query: Поисковый запрос
            max_results: Максимальное количество результатов (None = без ограничений)
            only_available: Показывать только товары в наличии
        
        Returns:
            Список товаров, отсортированный по релевантности
        """
        if self.catalog_df is None or self.catalog_df.empty or not query:
            return []
        
        query_lower = query.lower().strip()
        query_words = query_lower.split()
        
        # Создаем копию DataFrame для работы
        df = self.catalog_df.copy()
        
        # Фильтруем только доступные товары, если нужно
        if only_available and 'in_stock_qty' in df.columns:
            df = df[df['in_stock_qty'] > 0]
        
        if df.empty:
            return []
        
        # Вычисляем релевантность для каждого товара
        def calculate_relevance(row):
            score = 0
            
            # Поиск по названию (высший приоритет)
            if 'name' in row and pd.notna(row['name']):
                name_lower = str(row['name']).lower()
                if query_lower in name_lower:
                    score += 100
                for word in query_words:
                    if word in name_lower:
                        score += 20
            
            # Поиск по категории
            if 'category' in row and pd.notna(row['category']):
                category_lower = str(row['category']).lower()
                if query_lower in category_lower:
                    score += 50
                for word in query_words:
                    if word in category_lower:
                        score += 10
            
            # Поиск по тегам
            if 'tags' in row and pd.notna(row['tags']) and row['tags'] != '':
                tags_str = str(row['tags']).lower()
                if query_lower in tags_str:
                    score += 40
                for word in query_words:
                    if word in tags_str:
                        score += 8
            
            # Поиск по описанию
            if 'description' in row and pd.notna(row['description']):
                desc_lower = str(row['description']).lower()
                if query_lower in desc_lower:
                    score += 30
                for word in query_words:
                    if word in desc_lower:
                        score += 5
            
            return score
        
        # Добавляем колонку с релевантностью
        df['_relevance'] = df.apply(calculate_relevance, axis=1)
        
        # Фильтруем товары с релевантностью > 0 и сортируем
        results_df = df[df['_relevance'] > 0].sort_values('_relevance', ascending=False)
        
        # Удаляем служебную колонку
        results_df = results_df.drop(columns=['_relevance'])
        
        # Ограничиваем количество результатов
        if max_results:
            results_df = results_df.head(max_results)
        
        return results_df.to_dict('records')
    
    def filter_by_price_range(self, min_price: float = 0, max_price: float = float('inf')) -> List[Dict]:
        """Фильтрация товаров по диапазону цен"""
        if self.catalog_df is None or self.catalog_df.empty:
            return []
        
        if 'price_rub' not in self.catalog_df.columns:
            return []
        
        mask = (self.catalog_df['price_rub'] >= min_price) & (self.catalog_df['price_rub'] <= max_price)
        return self.catalog_df[mask].to_dict('records')
    
    def get_product_by_sku(self, sku: str) -> Optional[Dict]:
        """Получить товар по SKU"""
        if self.catalog_df is None or self.catalog_df.empty:
            return None
        
        if 'sku' not in self.catalog_df.columns:
            return None
        
        product = self.catalog_df[self.catalog_df['sku'] == sku]
        if product.empty:
            return None
        return product.iloc[0].to_dict()
    
    def get_categories(self) -> List[str]:
        """Возвращает список всех категорий"""
        if self.catalog_df is None or self.catalog_df.empty:
            return []
        
        if 'category' not in self.catalog_df.columns:
            return []
        
        categories = self.catalog_df['category'].dropna().unique().tolist()
        return [str(cat) for cat in categories if str(cat).strip()]

