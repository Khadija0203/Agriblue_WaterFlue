"""
Utilitaires de logging pour le Data Collector
"""

from loguru import logger
from functools import wraps
from typing import Callable, Any
import time


def log_execution_time(func: Callable) -> Callable:
    """Décorateur pour logger le temps d'exécution d'une fonction"""
    @wraps(func)
    async def async_wrapper(*args, **kwargs) -> Any:
        start_time = time.time()
        logger.info(f"⏱️ Début exécution: {func.__name__}")
        
        try:
            result = await func(*args, **kwargs)
            execution_time = time.time() - start_time
            logger.info(f"✅ {func.__name__} terminé en {execution_time:.2f}s")
            return result
        except Exception as e:
            execution_time = time.time() - start_time
            logger.error(f"❌ {func.__name__} échoué après {execution_time:.2f}s: {str(e)}")
            raise
    
    @wraps(func)
    def sync_wrapper(*args, **kwargs) -> Any:
        start_time = time.time()
        logger.info(f"⏱️ Début exécution: {func.__name__}")
        
        try:
            result = func(*args, **kwargs)
            execution_time = time.time() - start_time
            logger.info(f"✅ {func.__name__} terminé en {execution_time:.2f}s")
            return result
        except Exception as e:
            execution_time = time.time() - start_time
            logger.error(f"❌ {func.__name__} échoué après {execution_time:.2f}s: {str(e)}")
            raise
    
    # Retourne le wrapper approprié selon si la fonction est async ou non
    if hasattr(func, '__code__') and func.__code__.co_flags & 0x80:
        return async_wrapper
    return sync_wrapper


def log_api_call(source: str, endpoint: str):
    """Décorateur pour logger les appels API externes"""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs) -> Any:
            logger.info(f"🌐 Appel API {source} - {endpoint}")
            try:
                result = await func(*args, **kwargs)
                logger.success(f"✅ API {source} - Réponse reçue")
                return result
            except Exception as e:
                logger.error(f"❌ API {source} - Erreur: {str(e)}")
                raise
        return wrapper
    return decorator
