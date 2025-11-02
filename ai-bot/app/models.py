from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Text
from sqlalchemy.orm import relationship, declarative_base
from datetime import datetime

Base = declarative_base()

class User(Base):
    __tablename__ = 'users'
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    files = relationship('FileRecord', back_populates='owner')

class FileRecord(Base):
    __tablename__ = 'file_records'
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id'))
    original_filename = Column(String)
    cleaned_filename = Column(String)
    cleaning_steps = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    owner = relationship('User', back_populates='files')
