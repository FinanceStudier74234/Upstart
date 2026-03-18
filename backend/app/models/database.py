"""
UPST Intelligence Platform - Database Models & Setup
"""
from sqlalchemy import (
    Column, Integer, Float, String, Boolean, DateTime, Text, JSON,
    ForeignKey, Index, UniqueConstraint
)
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
from app.core.config import settings

Base = declarative_base()

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    connect_args={"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {}
)

AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


# ─── Price Data ───────────────────────────────────────────────────────────────

class PriceBar(Base):
    __tablename__ = "price_bars"
    id = Column(Integer, primary_key=True)
    ticker = Column(String(10), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    timeframe = Column(String(10), nullable=False)  # 1m, 5m, 15m, 1h, 1d, 1w, 1mo
    open = Column(Float)
    high = Column(Float)
    low = Column(Float)
    close = Column(Float)
    volume = Column(Float)
    vwap = Column(Float)
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        UniqueConstraint("ticker", "timestamp", "timeframe", name="uq_price_bar"),
        Index("ix_price_ticker_ts", "ticker", "timestamp"),
    )


class LiveQuote(Base):
    __tablename__ = "live_quotes"
    id = Column(Integer, primary_key=True)
    ticker = Column(String(10), nullable=False)
    price = Column(Float)
    bid = Column(Float)
    ask = Column(Float)
    volume = Column(Float)
    avg_volume = Column(Float)
    market_cap = Column(Float)
    pe_ratio = Column(Float)
    day_high = Column(Float)
    day_low = Column(Float)
    week_52_high = Column(Float)
    week_52_low = Column(Float)
    pre_market_price = Column(Float)
    after_market_price = Column(Float)
    short_float = Column(Float)
    short_ratio = Column(Float)
    timestamp = Column(DateTime, default=datetime.utcnow)


# ─── Technical Indicators ────────────────────────────────────────────────────

class TechnicalSnapshot(Base):
    __tablename__ = "technical_snapshots"
    id = Column(Integer, primary_key=True)
    ticker = Column(String(10), nullable=False)
    timeframe = Column(String(10), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    sma_20 = Column(Float)
    sma_50 = Column(Float)
    sma_100 = Column(Float)
    sma_200 = Column(Float)
    ema_9 = Column(Float)
    ema_21 = Column(Float)
    vwap = Column(Float)
    rsi_14 = Column(Float)
    macd = Column(Float)
    macd_signal = Column(Float)
    macd_hist = Column(Float)
    atr_14 = Column(Float)
    bb_upper = Column(Float)
    bb_middle = Column(Float)
    bb_lower = Column(Float)
    bb_pct = Column(Float)
    volume_ratio = Column(Float)  # current vs avg
    trend_regime = Column(String(20))  # bullish, bearish, sideways
    momentum_regime = Column(String(20))  # accelerating, decelerating, flat
    support_levels = Column(JSON)  # list of price levels
    resistance_levels = Column(JSON)
    buy_zones = Column(JSON)
    trim_zones = Column(JSON)
    stop_level = Column(Float)
    technical_score = Column(Float)
    created_at = Column(DateTime, default=datetime.utcnow)


# ─── Options Data ────────────────────────────────────────────────────────────

class OptionsContract(Base):
    __tablename__ = "options_contracts"
    id = Column(Integer, primary_key=True)
    ticker = Column(String(10), nullable=False)
    expiration = Column(String(20), nullable=False)
    strike = Column(Float, nullable=False)
    option_type = Column(String(4), nullable=False)  # call / put
    bid = Column(Float)
    ask = Column(Float)
    mark = Column(Float)
    last = Column(Float)
    volume = Column(Integer)
    open_interest = Column(Integer)
    implied_volatility = Column(Float)
    delta = Column(Float)
    gamma = Column(Float)
    theta = Column(Float)
    vega = Column(Float)
    in_the_money = Column(Boolean)
    contract_symbol = Column(String(50))
    timestamp = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index("ix_options_ticker_exp", "ticker", "expiration", "strike", "option_type"),
    )


class OptionsSnapshot(Base):
    __tablename__ = "options_snapshots"
    id = Column(Integer, primary_key=True)
    ticker = Column(String(10), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    put_call_ratio_volume = Column(Float)
    put_call_ratio_oi = Column(Float)
    total_call_volume = Column(Integer)
    total_put_volume = Column(Integer)
    total_call_oi = Column(Integer)
    total_put_oi = Column(Integer)
    max_pain = Column(Float)
    largest_call_oi_strike = Column(Float)
    largest_put_oi_strike = Column(Float)
    iv_rank = Column(Float)
    iv_percentile = Column(Float)
    avg_iv_calls = Column(Float)
    avg_iv_puts = Column(Float)
    options_sentiment = Column(String(20))  # bullish, bearish, neutral, mixed
    unusual_activity = Column(JSON)
    expected_move_1w = Column(Float)
    expected_move_1m = Column(Float)
    gamma_exposure = Column(Float)
    options_score = Column(Float)


# ─── Funding Data ────────────────────────────────────────────────────────────

class FundingAgreement(Base):
    __tablename__ = "funding_agreements"
    id = Column(Integer, primary_key=True)
    partner_name = Column(String(100), nullable=False)
    agreement_type = Column(String(50))  # forward_flow, warehouse, ABS, securitization
    status = Column(String(20))  # active, expired, expiring_soon, announced
    committed_amount = Column(Float)  # in millions
    available_amount = Column(Float)
    utilized_amount = Column(Float)
    interest_rate = Column(Float)
    start_date = Column(DateTime)
    expiration_date = Column(DateTime)
    revolving_period_end = Column(DateTime)
    is_committed = Column(Boolean, default=True)
    notes = Column(Text)
    source = Column(String(200))
    announced_date = Column(DateTime)
    last_updated = Column(DateTime, default=datetime.utcnow)


class FundingSnapshot(Base):
    __tablename__ = "funding_snapshots"
    id = Column(Integer, primary_key=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    total_committed_funding = Column(Float)
    total_available_funding = Column(Float)
    active_agreements_count = Column(Integer)
    expiring_90d_amount = Column(Float)
    forward_flow_coverage = Column(Float)
    warehouse_capacity = Column(Float)
    abs_outstanding = Column(Float)
    funding_diversification_score = Column(Float)
    funding_strength_score = Column(Float)
    months_of_coverage = Column(Float)
    concentration_risk = Column(Float)


# ─── Origination Data ────────────────────────────────────────────────────────

class OriginationData(Base):
    __tablename__ = "origination_data"
    id = Column(Integer, primary_key=True)
    period = Column(String(20), nullable=False)  # 2024-Q1, 2024-01, etc.
    period_type = Column(String(10))  # monthly, quarterly, annual
    total_originations = Column(Float)  # in millions
    loan_count = Column(Integer)
    avg_loan_size = Column(Float)
    personal_loans = Column(Float)
    auto_loans = Column(Float)
    heloc = Column(Float)
    conversion_rate = Column(Float)
    yoy_growth = Column(Float)
    qoq_growth = Column(Float)
    source = Column(String(200))
    reported_date = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)


# ─── Fundamentals ────────────────────────────────────────────────────────────

class Fundamentals(Base):
    __tablename__ = "fundamentals"
    id = Column(Integer, primary_key=True)
    period = Column(String(20), nullable=False)
    period_type = Column(String(10))  # quarterly, annual
    revenue = Column(Float)  # millions
    fee_revenue = Column(Float)
    gross_profit = Column(Float)
    ebitda = Column(Float)
    adj_ebitda = Column(Float)
    net_income = Column(Float)
    eps = Column(Float)
    adj_eps = Column(Float)
    gross_margin = Column(Float)
    ebitda_margin = Column(Float)
    net_margin = Column(Float)
    cash = Column(Float)
    total_debt = Column(Float)
    net_debt = Column(Float)
    shares_outstanding = Column(Float)
    revenue_guidance_low = Column(Float)
    revenue_guidance_high = Column(Float)
    ebitda_guidance_low = Column(Float)
    ebitda_guidance_high = Column(Float)
    reported_date = Column(DateTime)
    source = Column(String(200))
    created_at = Column(DateTime, default=datetime.utcnow)


# ─── Macro Data ──────────────────────────────────────────────────────────────

class MacroDataPoint(Base):
    __tablename__ = "macro_data"
    id = Column(Integer, primary_key=True)
    series_id = Column(String(50), nullable=False)  # FEDFUNDS, DGS10, UNRATE, etc.
    series_name = Column(String(100))
    value = Column(Float)
    date = Column(DateTime, nullable=False)
    source = Column(String(50))  # FRED, manual
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        UniqueConstraint("series_id", "date", name="uq_macro_series_date"),
        Index("ix_macro_series_date", "series_id", "date"),
    )


# ─── Scores ──────────────────────────────────────────────────────────────────

class IntelligenceScore(Base):
    __tablename__ = "intelligence_scores"
    id = Column(Integer, primary_key=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    funding_strength = Column(Float)
    origination_momentum = Column(Float)
    macro_pressure = Column(Float)
    credit_stress = Column(Float)
    valuation_attractiveness = Column(Float)
    options_sentiment = Column(Float)
    technical_strength = Column(Float)
    composite_opportunity = Column(Float)
    recommendation = Column(String(30))  # strong_buy, buy, hold, trim, sell, etc.
    confidence = Column(Float)
    recommendation_reasons = Column(JSON)
    score_breakdown = Column(JSON)


# ─── News / Events ───────────────────────────────────────────────────────────

class NewsEvent(Base):
    __tablename__ = "news_events"
    id = Column(Integer, primary_key=True)
    title = Column(String(500))
    content = Column(Text)
    source = Column(String(100))
    url = Column(String(500))
    published_at = Column(DateTime)
    sentiment_class = Column(String(30))  # bullish_funding, bearish_funding, etc.
    sentiment_score = Column(Float)  # -1 to 1
    relevance_score = Column(Float)  # 0 to 1
    ticker_mentions = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)


# ─── Trade Recommendations ────────────────────────────────────────────────────

class TradeRecommendation(Base):
    __tablename__ = "trade_recommendations"
    id = Column(Integer, primary_key=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    action = Column(String(30))  # buy, sell, hold, buy_calls, buy_puts, etc.
    conviction = Column(String(20))  # high, medium, low
    asset_type = Column(String(20))  # common, call, put, spread
    entry_price = Column(Float)
    target_price = Column(Float)
    stop_price = Column(Float)
    risk_reward = Column(Float)
    rationale = Column(JSON)
    # Options-specific
    strike = Column(Float)
    expiration = Column(String(20))
    option_type = Column(String(4))
    breakeven = Column(Float)
    max_gain_pct = Column(Float)
    max_loss_pct = Column(Float)
    probability_profit = Column(Float)
    is_active = Column(Boolean, default=True)
    outcome = Column(String(20))  # pending, profit, loss, expired


# ─── Probability Forecasts ────────────────────────────────────────────────────

class ProbabilityForecast(Base):
    __tablename__ = "probability_forecasts"
    id = Column(Integer, primary_key=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    timeframe = Column(String(10))  # 1d, 1w, 1m, 3m, 6m, 12m
    bull_probability = Column(Float)
    base_probability = Column(Float)
    bear_probability = Column(Float)
    bull_price_target = Column(Float)
    base_price_target = Column(Float)
    bear_price_target = Column(Float)
    bull_scenario = Column(Text)
    base_scenario = Column(Text)
    bear_scenario = Column(Text)
    key_catalysts = Column(JSON)
    key_risks = Column(JSON)
