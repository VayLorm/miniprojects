import os
import secrets

class Config:
    """Базовая конфигурация"""
    SECRET_KEY = os.environ.get('SECRET_KEY') or secrets.token_hex(32)
    PERMANENT_SESSION_LIFETIME = 86400  # 24 часа в секундах
    
    # Настройки безопасности
    MAX_MESSAGE_LENGTH = 1000
    MAX_USERNAME_LENGTH = 30
    MAX_MESSAGES_PER_MINUTE = 10
    MAX_USERS = 100
    
    # Rate limiting
    RATELIMIT_DEFAULT = "200 per day"
    RATELIMIT_STORAGE_URL = "memory://"
    
    # CORS
    CORS_ORIGINS = ["http://localhost:5000", "http://127.0.0.1:5000"]

class DevelopmentConfig(Config):
    """Конфигурация для разработки"""
    DEBUG = True
    TESTING = False

class ProductionConfig(Config):
    """Конфигурация для продакшена"""
    DEBUG = False
    TESTING = False
    
    # Более строгие лимиты для продакшена
    MAX_MESSAGES_PER_MINUTE = 5
    MAX_USERS = 50
    
    # HTTPS только
    CORS_ORIGINS = ["https://yourdomain.com"]

class TestingConfig(Config):
    """Конфигурация для тестирования"""
    TESTING = True
    DEBUG = True
    WTF_CSRF_ENABLED = False

config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
} 