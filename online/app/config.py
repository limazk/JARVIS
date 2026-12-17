import os
def secure():
    return os.getenv('ENVIRONMENT', 'development') == 'production'
def models():
    return [s.strip() for s in os.getenv('OPENAI_MODELS', 'gpt-4.1-mini').split(',') if s.strip()]
ROLES = ('planning','programming','research','analysis','review','supervised')
