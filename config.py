"""FixFlow application configuration."""
import os

basedir = os.path.abspath(os.path.dirname(__file__))


class Config:
    """Base configuration."""
    SECRET_KEY = os.environ.get('SECRET_KEY', 'fixflow-dev-secret-key-change-in-production')
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        'DATABASE_URL',
        f'sqlite:///{os.path.join(basedir, "instance", "fixflow.db")}'
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Firebase Web SDK configurations
    FIREBASE_API_KEY = os.environ.get('FIREBASE_API_KEY', 'MOCK_API_KEY')
    FIREBASE_AUTH_DOMAIN = os.environ.get('FIREBASE_AUTH_DOMAIN', 'mock-project.firebaseapp.com')
    FIREBASE_PROJECT_ID = os.environ.get('FIREBASE_PROJECT_ID', 'mock-project-id')
    FIREBASE_STORAGE_BUCKET = os.environ.get('FIREBASE_STORAGE_BUCKET', 'mock-project.appspot.com')
    FIREBASE_MESSAGING_SENDER_ID = os.environ.get('FIREBASE_MESSAGING_SENDER_ID', '1234567890')
    FIREBASE_APP_ID = os.environ.get('FIREBASE_APP_ID', '1:1234567890:web:1234567890abcdef')
    
    # API Verification Token for n8n Webhook
    FIXFLOW_API_TOKEN = os.environ.get('FIXFLOW_API_TOKEN', 'mock-import-token-12345')



class DevelopmentConfig(Config):
    """Development configuration."""
    DEBUG = True


class ProductionConfig(Config):
    """Production configuration — swap to PostgreSQL here."""
    DEBUG = False
    # Example: DATABASE_URL=postgresql://user:pass@host:5432/fixflow


config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig,
}
