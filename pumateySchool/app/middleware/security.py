from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
from typing import Callable
import time
from collections import defaultdict
import asyncio

from app.config import settings


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Middleware для добавления заголовков безопасности"""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response = await call_next(request)
        
        # Защита от XSS
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        
        # Content Security Policy
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' https://unpkg.com; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: https:; "
            "font-src 'self' data:; "
            "connect-src 'self';"
        )
        
        # HSTS (HTTP Strict Transport Security)
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        
        # Referrer Policy
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        
        # Permissions Policy
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        
        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Middleware для rate limiting и защиты от DDoS"""
    
    def __init__(self, app):
        super().__init__(app)
        self.request_counts = defaultdict(lambda: {"minute": [], "hour": []})
        self.blocked_ips = {}
        self.cleanup_task = None
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Получаем IP адрес клиента
        client_ip = request.client.host
        
        # Проверяем, не заблокирован ли IP
        if client_ip in self.blocked_ips:
            block_until = self.blocked_ips[client_ip]
            if time.time() < block_until:
                return JSONResponse(
                    status_code=429,
                    content={"detail": "Слишком много запросов. Попробуйте позже."}
                )
            else:
                del self.blocked_ips[client_ip]
        
        current_time = time.time()
        
        # Очищаем старые записи
        self.request_counts[client_ip]["minute"] = [
            t for t in self.request_counts[client_ip]["minute"]
            if current_time - t < 60
        ]
        self.request_counts[client_ip]["hour"] = [
            t for t in self.request_counts[client_ip]["hour"]
            if current_time - t < 3600
        ]
        
        # Проверяем лимиты
        minute_count = len(self.request_counts[client_ip]["minute"])
        hour_count = len(self.request_counts[client_ip]["hour"])
        
        if minute_count >= settings.RATE_LIMIT_PER_MINUTE:
            # Блокируем IP на 5 минут
            self.blocked_ips[client_ip] = current_time + 300
            return JSONResponse(
                status_code=429,
                content={"detail": "Превышен лимит запросов в минуту. IP заблокирован на 5 минут."}
            )
        
        if hour_count >= settings.RATE_LIMIT_PER_HOUR:
            # Блокируем IP на 1 час
            self.blocked_ips[client_ip] = current_time + 3600
            return JSONResponse(
                status_code=429,
                content={"detail": "Превышен лимит запросов в час. IP заблокирован на 1 час."}
            )
        
        # Добавляем текущий запрос
        self.request_counts[client_ip]["minute"].append(current_time)
        self.request_counts[client_ip]["hour"].append(current_time)
        
        response = await call_next(request)
        
        # Добавляем заголовки с информацией о лимитах
        response.headers["X-RateLimit-Limit-Minute"] = str(settings.RATE_LIMIT_PER_MINUTE)
        response.headers["X-RateLimit-Remaining-Minute"] = str(
            settings.RATE_LIMIT_PER_MINUTE - minute_count - 1
        )
        response.headers["X-RateLimit-Limit-Hour"] = str(settings.RATE_LIMIT_PER_HOUR)
        response.headers["X-RateLimit-Remaining-Hour"] = str(
            settings.RATE_LIMIT_PER_HOUR - hour_count - 1
        )
        
        return response


class AntiDDoSMiddleware(BaseHTTPMiddleware):
    """Middleware для базовой защиты от DDoS атак"""
    
    def __init__(self, app):
        super().__init__(app)
        self.suspicious_ips = defaultdict(int)
        self.request_patterns = defaultdict(list)
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        client_ip = request.client.host
        current_time = time.time()
        
        # Анализируем паттерны запросов
        self.request_patterns[client_ip].append({
            "time": current_time,
            "path": request.url.path,
            "method": request.method
        })
        
        # Очищаем старые записи (старше 10 секунд)
        self.request_patterns[client_ip] = [
            req for req in self.request_patterns[client_ip]
            if current_time - req["time"] < 10
        ]
        
        # Проверяем на подозрительную активность
        recent_requests = self.request_patterns[client_ip]
        
        # Если более 20 запросов за 10 секунд - подозрительно
        if len(recent_requests) > 20:
            self.suspicious_ips[client_ip] += 1
            
            # Если IP уже был замечен в подозрительной активности
            if self.suspicious_ips[client_ip] > 3:
                return JSONResponse(
                    status_code=403,
                    content={"detail": "Обнаружена подозрительная активность. Доступ временно ограничен."}
                )
        
        # Проверяем на одинаковые запросы (возможный флуд)
        if len(recent_requests) >= 5:
            paths = [req["path"] for req in recent_requests[-5:]]
            if len(set(paths)) == 1:  # Все 5 последних запросов к одному URL
                return JSONResponse(
                    status_code=429,
                    content={"detail": "Обнаружен флуд. Замедлите запросы."}
                )
        
        response = await call_next(request)
        return response
