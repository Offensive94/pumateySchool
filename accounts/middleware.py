from django.utils.deprecation import MiddlewareMixin
from django.core.cache import cache
from django.http import HttpResponseForbidden
from django.utils import timezone
from .models import AuditLog
import logging

logger = logging.getLogger('accounts')


class RateLimitMiddleware(MiddlewareMixin):
    """
    Middleware для ограничения частоты запросов (rate limiting)
    Защита от brute-force атак и DDoS
    """
    
    def process_request(self, request):
        if request.user.is_authenticated:
            # Для авторизованных пользователей - более мягкие ограничения
            return None
        
        # Получаем IP адрес
        ip = self.get_client_ip(request)
        
        # Ключ для кэша
        cache_key = f'rate_limit_{ip}'
        
        # Получаем количество запросов
        requests_count = cache.get(cache_key, 0)
        
        # Лимит: 100 запросов в минуту для неавторизованных
        if requests_count > 100:
            logger.warning(f'Rate limit exceeded for IP: {ip}')
            return HttpResponseForbidden('Слишком много запросов. Попробуйте позже.')
        
        # Увеличиваем счетчик
        cache.set(cache_key, requests_count + 1, 60)  # 60 секунд
        
        return None
    
    def get_client_ip(self, request):
        """Получает IP адрес клиента"""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip


class LoginAttemptMiddleware(MiddlewareMixin):
    """
    Middleware для отслеживания попыток входа
    Блокирует IP после нескольких неудачных попыток
    """
    
    def process_request(self, request):
        if request.path == '/accounts/login/' and request.method == 'POST':
            ip = self.get_client_ip(request)
            cache_key = f'login_attempts_{ip}'
            
            attempts = cache.get(cache_key, 0)
            
            # Блокируем после 5 неудачных попыток
            if attempts >= 5:
                logger.warning(f'Login blocked for IP: {ip} (too many attempts)')
                return HttpResponseForbidden('Слишком много попыток входа. Попробуйте через 15 минут.')
        
        return None
    
    def get_client_ip(self, request):
        """Получает IP адрес клиента"""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip


class AuditLogMiddleware(MiddlewareMixin):
    """
    Middleware для логирования действий пользователей
    """
    
    # Пути, которые нужно логировать
    LOGGED_PATHS = [
        '/admin/',
        '/accounts/',
        '/academic/',
        '/schedule/',
    ]
    
    # Методы, которые нужно логировать
    LOGGED_METHODS = ['POST', 'PUT', 'PATCH', 'DELETE']
    
    def process_response(self, request, response):
        # Логируем только для авторизованных пользователей
        if not request.user.is_authenticated:
            return response
        
        # Проверяем, нужно ли логировать этот запрос
        should_log = False
        for path in self.LOGGED_PATHS:
            if request.path.startswith(path):
                should_log = True
                break
        
        if not should_log:
            return response
        
        # Логируем только определенные методы
        if request.method not in self.LOGGED_METHODS:
            return response
        
        # Определяем тип действия
        action = self.get_action_type(request.method)
        
        # Получаем IP и User Agent
        ip = self.get_client_ip(request)
        user_agent = request.META.get('HTTP_USER_AGENT', '')
        
        # Создаем запись в логе
        try:
            AuditLog.objects.create(
                user=request.user,
                action=action,
                description=f'{request.method} {request.path}',
                ip_address=ip,
                user_agent=user_agent[:500],  # Ограничиваем длину
            )
        except Exception as e:
            logger.error(f'Error creating audit log: {e}')
        
        return response
    
    def get_action_type(self, method):
        """Определяет тип действия по HTTP методу"""
        mapping = {
            'POST': 'create',
            'PUT': 'update',
            'PATCH': 'update',
            'DELETE': 'delete',
        }
        return mapping.get(method, 'view')
    
    def get_client_ip(self, request):
        """Получает IP адрес клиента"""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip


class SecurityHeadersMiddleware(MiddlewareMixin):
    """
    Middleware для добавления заголовков безопасности
    """
    
    def process_response(self, request, response):
        # Защита от clickjacking
        response['X-Frame-Options'] = 'DENY'
        
        # Защита от MIME-sniffing
        response['X-Content-Type-Options'] = 'nosniff'
        
        # XSS Protection
        response['X-XSS-Protection'] = '1; mode=block'
        
        # Referrer Policy
        response['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        
        # Content Security Policy (базовая)
        response['Content-Security-Policy'] = "default-src 'self'; script-src 'self' 'unsafe-inline' https://unpkg.com; style-src 'self' 'unsafe-inline';"
        
        # Permissions Policy
        response['Permissions-Policy'] = 'geolocation=(), microphone=(), camera=()'
        
        return response


class ActiveUserMiddleware(MiddlewareMixin):
    """
    Middleware для проверки активности пользователя
    """
    
    def process_request(self, request):
        if request.user.is_authenticated:
            # Проверяем, активен ли пользователь
            if not request.user.is_active:
                from django.contrib.auth import logout
                logout(request)
                return HttpResponseForbidden('Ваш аккаунт деактивирован. Обратитесь к администратору.')
        
        return None
