"""
Сервисный слой для работы с базой данных PostgreSQL
"""
from datetime import datetime
from typing import Optional, Dict, Any, List
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from database import get_session
from models import User, UserMemory, Interaction, ProductLog
from services.logger import logger


async def get_or_create_user(tg_user) -> Optional[User]:
    """
    Получить или создать пользователя по Telegram user объекту
    
    Args:
        tg_user: Объект пользователя из aiogram (message.from_user)
    
    Returns:
        User: Объект пользователя из БД или None при ошибке
    """
    try:
        async with get_session() as session:
            # Пытаемся найти существующего пользователя
            result = await session.execute(
                select(User).where(User.id == tg_user.id)
            )
            user = result.scalar_one_or_none()
            
            if user:
                # Обновляем информацию о пользователе
                user.first_name = tg_user.first_name
                user.username = tg_user.username
                user.language_code = tg_user.language_code
                user.last_seen_at = datetime.utcnow()
                user.updated_at = datetime.utcnow()
            else:
                # Создаем нового пользователя
                user = User(
                    id=tg_user.id,
                    first_name=tg_user.first_name,
                    username=tg_user.username,
                    language_code=tg_user.language_code,
                    last_seen_at=datetime.utcnow(),
                    created_at=datetime.utcnow(),
                    updated_at=datetime.utcnow(),
                )
                session.add(user)
                logger.info(f"Создан новый пользователь: {user.id} ({user.first_name})")
            
            await session.commit()
            await session.refresh(user)
            return user
            
    except Exception as e:
        logger.error(f"Ошибка при получении/создании пользователя {tg_user.id}: {e}", exc_info=True)
        return None


async def get_conversation_history(
    user_id: int,
    limit: int = 10
) -> List[Dict[str, str]]:
    """
    Получить историю диалога пользователя (последние N сообщений)
    
    Args:
        user_id: ID пользователя
        limit: Количество последних взаимодействий (по умолчанию 10)
    
    Returns:
        List[Dict]: Список сообщений в формате [{"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}]
    """
    try:
        async with get_session() as session:
            result = await session.execute(
                select(Interaction)
                .where(Interaction.user_id == user_id)
                .order_by(Interaction.created_at.desc())
                .limit(limit)
            )
            interactions = result.scalars().all()
            
            # Преобразуем в формат для LLM (от старых к новым)
            history = []
            for interaction in reversed(interactions):
                # Добавляем сообщение пользователя
                history.append({
                    "role": "user",
                    "content": interaction.user_message
                })
                # Добавляем ответ бота
                history.append({
                    "role": "assistant",
                    "content": interaction.bot_response
                })
            
            logger.debug(f"Получена история диалога для пользователя {user_id}: {len(history)} сообщений")
            return history
            
    except Exception as e:
        logger.error(f"Ошибка при получении истории диалога для пользователя {user_id}: {e}", exc_info=True)
        return []


async def log_interaction(
    user_id: Optional[int],
    user_message: str,
    bot_response: str,
    extra_context: Optional[Dict[str, Any]] = None
) -> bool:
    """
    Записать взаимодействие в таблицу interactions
    
    Args:
        user_id: ID пользователя (может быть None)
        user_message: Сообщение пользователя
        bot_response: Ответ бота
        extra_context: Дополнительный контекст (найденные товары и т.д.)
    
    Returns:
        bool: True если запись успешна, False при ошибке
    """
    try:
        async with get_session() as session:
            interaction = Interaction(
                user_id=user_id,
                user_message=user_message,
                bot_response=bot_response,
                extra_context=extra_context,
                created_at=datetime.utcnow(),
            )
            session.add(interaction)
            await session.commit()
            return True
            
    except Exception as e:
        logger.error(f"Ошибка при записи взаимодействия: {e}", exc_info=True)
        return False


async def log_product_action(
    user_id: Optional[int],
    product_sku: str,
    action: str,
    meta: Optional[Dict[str, Any]] = None
) -> bool:
    """
    Записать действие с товаром в таблицу product_logs
    
    Args:
        user_id: ID пользователя (может быть None)
        product_sku: SKU товара
        action: Тип действия (view, recommend, click и т.д.)
        meta: Дополнительная информация
    
    Returns:
        bool: True если запись успешна, False при ошибке
    """
    try:
        async with get_session() as session:
            product_log = ProductLog(
                user_id=user_id,
                product_sku=product_sku,
                action=action,
                meta=meta,
                created_at=datetime.utcnow(),
            )
            session.add(product_log)
            await session.commit()
            return True
            
    except Exception as e:
        logger.error(f"Ошибка при записи действия с товаром: {e}", exc_info=True)
        return False


async def update_user_preferences(user_id: int, **kwargs) -> bool:
    """
    Обновить предпочтения пользователя и last_seen_at
    
    Args:
        user_id: ID пользователя
        **kwargs: Поля для обновления (preferences, last_seen_at и т.д.)
    
    Returns:
        bool: True если обновление успешно, False при ошибке
    """
    try:
        async with get_session() as session:
            # Обновляем last_seen_at автоматически
            update_data = {
                **kwargs,
                "last_seen_at": datetime.utcnow(),
                "updated_at": datetime.utcnow(),
            }
            
            await session.execute(
                update(User)
                .where(User.id == user_id)
                .values(**update_data)
            )
            await session.commit()
            return True
            
    except Exception as e:
        logger.error(f"Ошибка при обновлении предпочтений пользователя {user_id}: {e}", exc_info=True)
        return False


async def get_user_memory(user_id: int, key: Optional[str] = None) -> Optional[Any]:
    """
    Получить запись памяти пользователя
    
    Args:
        user_id: ID пользователя
        key: Ключ записи (если None, возвращает все записи)
    
    Returns:
        Значение записи или список всех записей
    """
    try:
        async with get_session() as session:
            if key:
                result = await session.execute(
                    select(UserMemory)
                    .where(UserMemory.user_id == user_id, UserMemory.key == key)
                )
                memory = result.scalar_one_or_none()
                return memory.value if memory else None
            else:
                result = await session.execute(
                    select(UserMemory).where(UserMemory.user_id == user_id)
                )
                memories = result.scalars().all()
                return {m.key: m.value for m in memories}
                
    except Exception as e:
        logger.error(f"Ошибка при получении памяти пользователя {user_id}: {e}", exc_info=True)
        return None


async def set_user_memory(user_id: int, key: str, value: str) -> bool:
    """
    Установить запись памяти пользователя
    
    Args:
        user_id: ID пользователя
        key: Ключ записи
        value: Значение записи
    
    Returns:
        bool: True если запись успешна
    """
    try:
        async with get_session() as session:
            # ВАЖНО: Проверяем, что пользователь существует в таблице users
            user_result = await session.execute(
                select(User).where(User.id == user_id)
            )
            user = user_result.scalar_one_or_none()
            
            if not user:
                logger.error(
                    f"Пользователь {user_id} не найден в таблице users. "
                    "Сначала создайте пользователя через get_or_create_user()"
                )
                return False
            
            # Проверяем существование записи памяти
            result = await session.execute(
                select(UserMemory)
                .where(UserMemory.user_id == user_id, UserMemory.key == key)
            )
            memory = result.scalar_one_or_none()
            
            if memory:
                # Обновляем существующую запись
                memory.value = value
                memory.updated_at = datetime.utcnow()
            else:
                # Создаем новую запись
                memory = UserMemory(
                    user_id=user_id,
                    key=key,
                    value=value,
                    created_at=datetime.utcnow(),
                    updated_at=datetime.utcnow(),
                )
                session.add(memory)
            
            await session.commit()
            logger.debug(f"Память пользователя {user_id} сохранена: {key} = {value[:50]}...")
            return True
            
    except Exception as e:
        logger.error(f"Ошибка при установке памяти пользователя {user_id}: {e}", exc_info=True)
        return False

