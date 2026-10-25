from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from typing import Callable
import json
import logging
from datetime import datetime

from app.database import AsyncSessionLocal
from app.models import AuditLog

logger = logging.getLogger(__name__)


class AuditMiddleware(BaseHTTPMiddleware):
    """Middleware для логирования всех действий пользователей"""
    
    # Методы, которые нужно логировать
    METHODS_TO_LOG = ["POST", "PUT", "PATCH", "DELETE"]
    
    # Пути, которые не нужно логировать
    EXCLUDED_PATHS = ["/static", "/api/docs", "/api/redoc", "/openapi.json"]
    
    async def dispatch(self, request: Request, call_next: Callable):
        # Проверяем, нужно ли логировать этот запрос
        should_log = (
            request.method in self.METHODS_TO_LOG and
            not any(request.url.path.startswith(path) for path in self.EXCLUDED_PATHS)
        )
        
        # Получаем информацию о запросе
        client_ip = request.client.host
        user_agent = request.headers.get("user-agent", "")
        path = request.url.path
        method = request.method
        
        # Выполняем запрос
        response = await call_next(request)
        
        # Логируем только успешные операции изменения данных
        if should_log and 200 <= response.status_code < 300:
            try:
                # Пытаемся получить текущего пользователя из состояния запроса
                user_id = getattr(request.state, "user_id", None)
                
                # Определяем тип действия и сущности из пути
                action, entity_type = self._parse_action_from_path(path, method)
                
                # Создаем запись в аудит логе
                async with AsyncSessionLocal() as db:
                    audit_log = AuditLog(
                        user_id=user_id,
                        action=action,
                        entity_type=entity_type,
                        details=json.dumps({
                            "path": path,
                            "method": method,
                            "status_code": response.status_code
                        }),
                        ip_address=client_ip,
                        user_agent=user_agent
                    )
                    db.add(audit_log)
                    await db.commit()
                    
                logger.info(
                    f"Audit: user_id={user_id}, action={action}, "
                    f"entity={entity_type}, ip={client_ip}"
                )
            except Exception as e:
                logger.error(f"Failed to create audit log: {e}")
        
        return response
    
    def _parse_action_from_path(self, path: str, method: str) -> tuple[str, str]:
        """Определяет действие и тип сущности из пути и метода"""
        parts = path.strip("/").split("/")
        
        # Определяем тип сущности
        entity_type = "unknown"
        if len(parts) > 0:
            entity_type = parts[0]
        
        # Определяем действие
        action_map = {
            "POST": "create",
            "PUT": "update",
            "PATCH": "update",
            "DELETE": "delete"
        }
        
        action = action_map.get(method, "unknown")
        
        # Уточняем действие на основе пути
        if "login" in path:
            action = "login"
        elif "logout" in path:
            action = "logout"
        elif "grade" in path:
            entity_type = "grade"
        elif "user" in path:
            entity_type = "user"
        elif "subject" in path:
            entity_type = "subject"
        elif "homework" in path:
            entity_type = "homework"
        elif "schedule" in path:
            entity_type = "schedule"
        elif "sanction" in path:
            entity_type = "sanction"
        
        return f"{action}_{entity_type}", entity_type
