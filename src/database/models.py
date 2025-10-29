"""Database models for AstoriaBot"""
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text, Boolean, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime

Base = declarative_base()

class User(Base):
    """User model"""
    __tablename__ = 'users'

    id = Column(Integer, primary_key=True)
    telegram_id = Column(String(50), unique=True, nullable=False)
    username = Column(String(100))
    first_name = Column(String(100))
    last_name = Column(String(100))
    phone = Column(String(20))
    language = Column(String(2), default='ru')
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_active = Column(Boolean, default=True)
    is_admin = Column(Boolean, default=False)
    state = Column(String(50))
    state_data = Column(Text)

class Application(Base):
    """Application/Request model"""
    __tablename__ = 'applications'

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, nullable=False)
    telegram_id = Column(String(50), nullable=False)
    name = Column(String(200))
    phone = Column(String(20))
    apartment_type = Column(String(50))
    message = Column(Text)
    status = Column(String(20), default='new')  # new, processing, completed
    created_at = Column(DateTime, default=datetime.utcnow)
    processed_at = Column(DateTime)
    manager_notes = Column(Text)

class Apartment(Base):
    """Apartment model (cached from Google Sheets)"""
    __tablename__ = 'apartments'

    id = Column(Integer, primary_key=True)
    type = Column(String(50))  # 1-room, 2-room, 3-room, penthouse
    area = Column(Float)
    price_per_sqm = Column(Float)
    total_price = Column(Float)
    floor = Column(Integer)
    status = Column(String(20))  # available, reserved, sold
    building = Column(String(20))
    planning_image_url = Column(String(500))
    description = Column(Text)
    updated_at = Column(DateTime, default=datetime.utcnow)

class Broadcast(Base):
    """Broadcast history model"""
    __tablename__ = 'broadcasts'

    id = Column(Integer, primary_key=True)
    admin_id = Column(String(50))
    message = Column(Text)
    image_url = Column(String(500))
    total_users = Column(Integer)
    sent_count = Column(Integer)
    failed_count = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime)
    status = Column(String(20))  # pending, in_progress, completed, failed

class UserSession(Base):
    """User session for state management"""
    __tablename__ = 'user_sessions'

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, nullable=False)
    telegram_id = Column(String(50), nullable=False)
    state = Column(String(100))
    data = Column(Text)  # JSON data
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Analytics(Base):
    """Analytics and metrics"""
    __tablename__ = 'analytics'

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer)
    telegram_id = Column(String(50))
    action = Column(String(100))
    details = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

# Database initialization
def init_db(database_url):
    """Initialize database"""
    engine = create_engine(database_url)
    Base.metadata.create_all(engine)
    return engine

def get_session(engine):
    """Get database session"""
    Session = sessionmaker(bind=engine)
    return Session()