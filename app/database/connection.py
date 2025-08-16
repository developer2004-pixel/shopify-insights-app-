from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import QueuePool
from contextlib import contextmanager
from typing import Generator
import logging

from app.config import settings
from app.models.database import Base

logger = logging.getLogger(__name__)


class DatabaseManager:
    def __init__(self):
        self.engine = None
        self.SessionLocal = None
        self._setup_database()
    
    def _setup_database(self):
        try:
            database_url = settings.database_url.replace(
                'mysql://', 'mysql+mysqlconnector://'
            )
            
            self.engine = create_engine(
                database_url,
                poolclass=QueuePool,
                pool_size=10,
                max_overflow=20,
                pool_pre_ping=True,
                pool_recycle=3600,
                echo=settings.debug
            )
            
            self.SessionLocal = sessionmaker(
                autocommit=False,
                autoflush=False,
                bind=self.engine
            )
            
            logger.info("Database connection established successfully")
            
        except Exception as e:
            logger.warning(f"Failed to setup database: {e}")
            logger.info("Application will run without database functionality")
            self.engine = None
            self.SessionLocal = None
    
    def create_tables(self):
        if not self.engine:
            logger.warning("Database not available, skipping table creation")
            return
            
        try:
            Base.metadata.create_all(bind=self.engine)
            logger.info("Database tables created successfully")
        except Exception as e:
            logger.error(f"Failed to create tables: {e}")
            raise
    
    def get_session(self) -> Session:
        if not self.SessionLocal:
            raise RuntimeError("Database not initialized")
        return self.SessionLocal()
    
    @contextmanager
    def get_db_session(self) -> Generator[Session, None, None]:
        if not self.SessionLocal:
            raise RuntimeError("Database not initialized")
            
        session = self.get_session()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()
    
    def test_connection(self) -> bool:
        if not self.engine:
            return False
            
        try:
            with self.engine.connect() as connection:
                connection.execute("SELECT 1")
            return True
        except Exception as e:
            logger.error(f"Database connection test failed: {e}")
            return False


db_manager = DatabaseManager()


def get_db() -> Session:
    if not db_manager.SessionLocal:
        raise RuntimeError("Database not available")
    return db_manager.get_session()


def init_database():
    db_manager.create_tables()


def test_database_connection() -> bool:
    return db_manager.test_connection()
