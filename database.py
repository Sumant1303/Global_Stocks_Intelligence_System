from sqlalchemy import create_engine, Column, String, Float, DateTime, Boolean, Text, Integer
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
from config import Config
import json
import logging

logger = logging.getLogger(__name__)

Base = declarative_base()

# ── Models ──────────────────────────────────────────────

class Portfolio(Base):
    __tablename__ = "portfolio"
    id = Column(Integer, primary_key=True, autoincrement=True)
    symbol = Column(String(20), nullable=False)
    quantity = Column(Float, default=0)
    buy_price = Column(Float, nullable=False)
    current_price = Column(Float, default=0)
    invested_amount = Column(Float, nullable=False)
    market = Column(String(10), default="US")
    bought_at = Column(DateTime, default=datetime.utcnow)
    is_active = Column(Boolean, default=True)


class AIDecision(Base):
    __tablename__ = "ai_decisions"
    id = Column(Integer, primary_key=True, autoincrement=True)
    symbol = Column(String(20), nullable=False)
    action = Column(String(10), nullable=False)
    confidence = Column(Float, default=0)
    reason = Column(Text)
    price_at_decision = Column(Float, default=0)
    technical_score = Column(Float, default=0)
    sentiment_score = Column(Float, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)


class PriceHistory(Base):
    __tablename__ = "price_history"
    id = Column(Integer, primary_key=True, autoincrement=True)
    symbol = Column(String(20), nullable=False)
    price = Column(Float, nullable=False)
    volume = Column(Float, default=0)
    recorded_at = Column(DateTime, default=datetime.utcnow)


class Alert(Base):
    __tablename__ = "alerts"
    id = Column(Integer, primary_key=True, autoincrement=True)
    symbol = Column(String(20))
    message = Column(Text)
    alert_type = Column(String(20))
    sent_at = Column(DateTime, default=datetime.utcnow)


# ── DB Setup ─────────────────────────────────────────────

try:
    engine = create_engine(Config.DATABASE_URL, echo=False)
    SessionLocal = sessionmaker(bind=engine)
    logger.info("[DB] Database engine created")
except Exception as e:
    logger.error(f"[DB] Connection failed: {e}")
    engine = None
    SessionLocal = None


def init_db():
    if engine is None:
        print("[DB] ERROR: No database connection. Check DATABASE_URL in .env")
        return
    Base.metadata.create_all(engine)
    print("[DB] Tables created successfully")


def get_db():
    if SessionLocal is None:
        return None
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ── Redis Cache (lazy — won't crash if Redis not running) ──

_redis_client = None

def _get_redis():
    global _redis_client
    if _redis_client is not None:
        return _redis_client
    try:
        import redis
        _redis_client = redis.from_url(Config.REDIS_URL, decode_responses=True)
        _redis_client.ping()
        return _redis_client
    except Exception as e:
        logger.warning(f"[Redis] Not available: {e} — caching disabled")
        return None


def cache_set(key: str, data: dict, ttl: int = 300):
    r = _get_redis()
    if r:
        try:
            r.setex(key, ttl, json.dumps(data))
        except Exception:
            pass


def cache_get(key: str):
    r = _get_redis()
    if r:
        try:
            val = r.get(key)
            return json.loads(val) if val else None
        except Exception:
            pass
    return None


def cache_delete(key: str):
    r = _get_redis()
    if r:
        try:
            r.delete(key)
        except Exception:
            pass
