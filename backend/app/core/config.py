"""
UPST Intelligence Platform - Core Configuration
"""
from pydantic_settings import BaseSettings
from pydantic import Field
from typing import List, Optional
import os


class Settings(BaseSettings):
    # App
    APP_ENV: str = "development"
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000
    DEBUG: bool = True
    SECRET_KEY: str = "dev-secret-key"

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./upst_intelligence.db"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    CACHE_TTL_SECONDS: int = 60
    ENABLE_REDIS_CACHE: bool = False

    # API Keys
    FRED_API_KEY: Optional[str] = None
    ALPHA_VANTAGE_KEY: Optional[str] = None
    NEWS_API_KEY: Optional[str] = None
    OPENAI_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None

    # UPST Config
    TICKER: str = "UPST"
    EXCHANGE: str = "NASDAQ"
    PRIMARY_BENCHMARK: str = "SPY"
    SECONDARY_BENCHMARKS: str = "QQQ,AFRM,SOFI,HOOD,LC,ENOVA"

    # Update intervals (seconds)
    PRICE_UPDATE_INTERVAL: int = 30
    OPTIONS_UPDATE_INTERVAL: int = 120
    MACRO_UPDATE_INTERVAL: int = 3600
    NEWS_UPDATE_INTERVAL: int = 900
    SCORE_UPDATE_INTERVAL: int = 60

    # Feature flags
    ENABLE_WEBSOCKET: bool = True
    ENABLE_NLP_ANALYSIS: bool = False
    ENABLE_AI_RECOMMENDATIONS: bool = False

    # Risk parameters
    DEFAULT_STOP_LOSS_PCT: float = 0.08
    DEFAULT_TRIM_TARGET_PCT: float = 0.20
    DEFAULT_POSITION_RISK_PCT: float = 0.02

    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "logs/upst_intelligence.log"

    @property
    def peer_tickers(self) -> List[str]:
        return self.SECONDARY_BENCHMARKS.split(",")

    @property
    def all_tickers(self) -> List[str]:
        return [self.TICKER, self.PRIMARY_BENCHMARK] + self.peer_tickers

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
