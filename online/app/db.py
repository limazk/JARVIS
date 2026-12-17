import os
from datetime import datetime, timezone
from uuid import uuid4
from sqlalchemy import create_engine, String, Text, Integer, Float, ForeignKey, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, mapped_column, sessionmaker

def uid():
    return str(uuid4())

def now():
    return datetime.now(timezone.utc).timestamp()

class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = 'users'
    id = mapped_column(String(36), primary_key=True, default=uid)
    email = mapped_column(String(254), unique=True, nullable=False)
    password = mapped_column(Text, nullable=False)
    auto_memory = mapped_column(Integer, default=0, nullable=False)
    usage_day = mapped_column(String(10), default='', nullable=False)
    used_tokens = mapped_column(Integer, default=0, nullable=False)
    used_calls = mapped_column(Integer, default=0, nullable=False)

class Login(Base):
    __tablename__ = 'logins'
    id = mapped_column(String(64), primary_key=True)
    user_id = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    expires = mapped_column(Float, nullable=False)

class Owned:
    id = mapped_column(String(36), primary_key=True, default=uid)
    user_id = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    created = mapped_column(Float, default=now, nullable=False)

class Conversation(Owned, Base):
    __tablename__ = 'conversations'
    title = mapped_column(String(200), nullable=False)

class Message(Owned, Base):
    __tablename__ = 'messages'
    conversation_id = mapped_column(ForeignKey('conversations.id', ondelete='CASCADE'), index=True, nullable=False)
    role = mapped_column(String(12), nullable=False)
    content = mapped_column(Text, nullable=False)
    state = mapped_column(String(20), default='complete', nullable=False)

class Project(Owned, Base):
    __tablename__ = 'projects'
    name = mapped_column(String(200), nullable=False)

class Memory(Owned, Base):
    __tablename__ = 'memories'
    content = mapped_column(Text, nullable=False)
    project_id = mapped_column(ForeignKey('projects.id', ondelete='SET NULL'), nullable=True)
    digest = mapped_column(String(64), nullable=False)
    __table_args__ = (UniqueConstraint('user_id','digest'),)

class Task(Owned, Base):
    __tablename__ = 'tasks'
    role = mapped_column(String(30), nullable=False)
    prompt = mapped_column(Text, nullable=False)
    state = mapped_column(String(30), default='pending', nullable=False, index=True)
    dependency = mapped_column(ForeignKey('tasks.id'), nullable=True)
    result = mapped_column(Text, default='', nullable=False)
    lease = mapped_column(String(36), nullable=True)
    expires = mapped_column(Float, nullable=True)
    attempts = mapped_column(Integer, default=0, nullable=False)

class Device(Owned, Base):
    __tablename__ = 'devices'
    name = mapped_column(String(120), nullable=False)
    token_hash = mapped_column(String(64), unique=True, nullable=False)
    revoked = mapped_column(Integer, default=0, nullable=False)
    seen = mapped_column(Float, nullable=True)

class Audit(Owned, Base):
    __tablename__ = 'audit'
    action = mapped_column(String(100), nullable=False)

def make_engine(url=None):
    url = url or os.environ.get('DATABASE_URL', 'sqlite:///./jarvis-online.db')
    kw = {'connect_args': {'check_same_thread': False}} if url.startswith('sqlite') else {'pool_pre_ping': True}
    engine = create_engine(url, **kw)
    if url.startswith('sqlite'):
        from sqlalchemy import event
        @event.listens_for(engine, 'connect')
        def foreign_keys(conn, _):
            conn.execute('PRAGMA foreign_keys=ON')
    return engine

engine = make_engine()
Session = sessionmaker(engine, expire_on_commit=False)

class Slot(Base):
    __tablename__ = 'worker_slots'
    id = mapped_column(Integer, primary_key=True)
    lease = mapped_column(String(36), nullable=True)
    expires = mapped_column(Float, nullable=True)

class DeviceJob(Owned, Base):
    __tablename__ = 'device_jobs'
    device_id = mapped_column(ForeignKey('devices.id'), nullable=False, index=True)
    root = mapped_column(String(80), nullable=False)
    path = mapped_column(String(500), nullable=False)
    state = mapped_column(String(20), default='pending', nullable=False)
    result = mapped_column(Text, default='', nullable=False)

class Attachment(Owned, Base):
    __tablename__ = 'attachments'
    name = mapped_column(String(200), nullable=False)
    content = mapped_column(Text, nullable=False)

class Usage(Owned, Base):
    __tablename__ = 'usage_records'
    model = mapped_column(String(100), nullable=False)
    input_tokens = mapped_column(Integer, nullable=False)
    output_tokens = mapped_column(Integer, nullable=False)
    estimated_usd = mapped_column(Float, nullable=True)
