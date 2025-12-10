"""
SQLAlchemy модели для базы данных PostgreSQL
"""
from datetime import datetime
from sqlalchemy import (
    BigInteger,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from database import Base


class User(Base):
    """Модель пользователя Telegram"""
    __tablename__ = "users"
    
    id = Column(BigInteger, primary_key=True, comment="Telegram user ID")
    created_at = Column(DateTime, default=func.now(), nullable=False, comment="Дата создания")
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=True, comment="Дата обновления")
    first_name = Column(String(255), nullable=True, comment="Имя пользователя")
    username = Column(String(255), nullable=True, comment="Username в Telegram")
    language_code = Column(String(10), nullable=True, comment="Код языка")
    preferences = Column(JSONB, nullable=True, comment="Предпочтения пользователя (JSON)")
    last_seen_at = Column(DateTime, nullable=True, comment="Последнее посещение")
    
    # Связи с другими таблицами
    memories = relationship("UserMemory", back_populates="user", cascade="all, delete-orphan")
    interactions = relationship("Interaction", back_populates="user", cascade="all, delete-orphan")
    product_logs = relationship("ProductLog", back_populates="user", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<User(id={self.id}, username={self.username})>"


class UserMemory(Base):
    """Модель памяти пользователя - ключевые записи"""
    __tablename__ = "user_memory"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(
        BigInteger,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="ID пользователя"
    )
    key = Column(String(100), nullable=False, index=True, comment="Ключ записи")
    value = Column(Text, nullable=True, comment="Значение записи (может быть JSON)")
    created_at = Column(DateTime, default=func.now(), nullable=False, comment="Дата создания")
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=True, comment="Дата обновления")
    
    # Связь с пользователем
    user = relationship("User", back_populates="memories")
    
    def __repr__(self):
        return f"<UserMemory(user_id={self.user_id}, key={self.key})>"


class Interaction(Base):
    """Модель взаимодействия - лог всех диалогов"""
    __tablename__ = "interactions"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(
        BigInteger,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="ID пользователя (может быть NULL для анонимных)"
    )
    user_message = Column(Text, nullable=False, comment="Сообщение пользователя")
    bot_response = Column(Text, nullable=False, comment="Ответ бота")
    extra_context = Column(JSONB, nullable=True, comment="Дополнительный контекст (найденные товары и т.д.)")
    created_at = Column(DateTime, default=func.now(), nullable=False, index=True, comment="Дата создания")
    
    # Связь с пользователем
    user = relationship("User", back_populates="interactions")
    
    def __repr__(self):
        return f"<Interaction(id={self.id}, user_id={self.user_id})>"


class ProductLog(Base):
    """Модель логов действий с товарами"""
    __tablename__ = "product_logs"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(
        BigInteger,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="ID пользователя"
    )
    product_sku = Column(String(50), nullable=False, index=True, comment="SKU товара")
    action = Column(String(50), nullable=False, index=True, comment="Тип действия: view, recommend, click и т.д.")
    meta = Column(JSONB, nullable=True, comment="Дополнительная информация (JSON)")
    created_at = Column(DateTime, default=func.now(), nullable=False, index=True, comment="Дата создания")
    
    # Связь с пользователем
    user = relationship("User", back_populates="product_logs")
    
    def __repr__(self):
        return f"<ProductLog(id={self.id}, user_id={self.user_id}, action={self.action})>"

