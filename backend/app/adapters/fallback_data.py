"""
UPST Intelligence Platform - Fallback/Sample Data
Used when live market data APIs are unavailable.
All values represent realistic UPST data as of early 2025.
"""
from datetime import datetime, timedelta
import random
import math


def get_fallback_quote(ticker: str = "UPST") -> dict:
    """Realistic UPST quote data."""
    base_price = 68.43  # Representative price
    # Add small random walk to simulate movement
    random.seed(int(datetime.now().timestamp() / 30))  # Changes every 30s
    price = base_price + random.uniform(-2, 2)
    prev_close = 67.85
    day_change = price - prev_close
    day_change_pct = day_change / prev_close * 100

    return {
        "ticker": ticker,
        "price": round(price, 2),
        "prev_close": prev_close,
        "day_change": round(day_change, 2),
        "day_change_pct": round(day_change_pct, 2),
        "day_open": 68.10,
        "day_high": round(price * 1.015, 2),
        "day_low": round(price * 0.985, 2),
        "volume": random.randint(2_500_000, 4_500_000),
        "avg_volume_3m": 3_200_000,
        "market_cap": price * 89_500_000,
        "week_52_high": 95.28,
        "week_52_low": 22.25,
        "relative_volume": round(random.uniform(0.7, 1.8), 2),
        "timestamp": datetime.utcnow().isoformat(),
        "source": "fallback_sample_data",
        "data_note": "Live data unavailable - using representative sample data",
    }


def get_fallback_returns() -> dict:
    """Typical UPST return profile."""
    return {
        "1d": round(random.uniform(-3, 3), 2),
        "5d": round(random.uniform(-8, 8), 2),
        "1m": round(random.uniform(-15, 20), 2),
        "3m": round(random.uniform(-20, 35), 2),
        "6m": round(random.uniform(-15, 50), 2),
        "ytd": round(random.uniform(-10, 45), 2),
        "1y": round(random.uniform(-30, 80), 2),
        "2y": round(random.uniform(-60, 40), 2),
        "timestamp": datetime.utcnow().isoformat(),
        "source": "fallback_estimate",
    }


def get_fallback_ohlcv(days: int = 252) -> list:
    """Generate synthetic OHLCV data."""
    bars = []
    base = 68.43
    price = base * 0.6  # Start lower for a trend
    date = datetime.now() - timedelta(days=days)

    for i in range(days):
        date += timedelta(days=1)
        if date.weekday() >= 5:  # Skip weekends
            continue

        # Random walk with slight upward drift
        change = random.uniform(-0.04, 0.045)
        open_price = price
        close_price = price * (1 + change)
        high = max(open_price, close_price) * (1 + abs(random.uniform(0, 0.02)))
        low = min(open_price, close_price) * (1 - abs(random.uniform(0, 0.02)))
        volume = random.randint(1_500_000, 6_000_000)

        bars.append({
            "date": date.strftime("%Y-%m-%d"),
            "open": round(open_price, 2),
            "high": round(high, 2),
            "low": round(low, 2),
            "close": round(close_price, 2),
            "volume": volume,
        })
        price = close_price

    return bars


def get_fallback_fundamentals() -> dict:
    """Representative UPST fundamentals."""
    price = 68.43
    shares = 89_500_000
    market_cap = price * shares
    revenue_ttm = 624_800_000  # ~$625M TTM revenue
    cash = 456_000_000

    return {
        "ticker": "UPST",
        "price": price,
        "market_cap": market_cap,
        "market_cap_m": market_cap / 1e6,
        "enterprise_value": market_cap - cash,
        "enterprise_value_m": (market_cap - cash) / 1e6,
        "revenue_ttm": revenue_ttm,
        "revenue_ttm_m": revenue_ttm / 1e6,
        "gross_profit": revenue_ttm * 0.72,
        "ebitda": revenue_ttm * -0.03,
        "eps_ttm": -0.85,
        "pe_ratio": None,
        "ps_ratio": round(market_cap / revenue_ttm, 2),
        "pb_ratio": 5.2,
        "ev_revenue": round((market_cap - cash) / revenue_ttm, 2),
        "gross_margin": 0.72,
        "ebitda_margin": -0.03,
        "cash": cash,
        "cash_m": cash / 1e6,
        "total_debt": 515_000_000,
        "total_debt_m": 515.0,
        "net_debt": 59_000_000,
        "net_debt_m": 59.0,
        "shares_outstanding": shares,
        "float_shares": 87_000_000,
        "short_float": 0.22,
        "short_ratio": 3.2,
        "book_value": 13.5,
        "revenue_growth": 0.25,
        "earnings_growth": None,
        "analyst_target": 82.0,
        "analyst_low": 35.0,
        "analyst_high": 130.0,
        "analyst_rating": 2.5,  # 1=buy, 5=sell
        "beta": 2.8,
        "sector": "Financial Technology",
        "industry": "Consumer Lending - AI Platform",
        "employees": 1800,
        "timestamp": datetime.utcnow().isoformat(),
        "source": "fallback_sample_data",
    }


def get_fallback_options_chain() -> dict:
    """Realistic synthetic options chain for UPST."""
    spot = 68.43
    expirations = [
        (datetime.now() + timedelta(days=d)).strftime("%Y-%m-%d")
        for d in [7, 14, 21, 35, 56, 91, 182]
    ]

    calls = []
    puts = []

    for exp in expirations[:4]:  # Use first 4 expirations
        days = (datetime.strptime(exp, "%Y-%m-%d") - datetime.now()).days
        T = days / 365

        # Generate strikes from 0.7 to 1.4 of spot
        strikes = [round(spot * mult / 5) * 5 for mult in [0.70, 0.80, 0.85, 0.90, 0.95, 1.0, 1.05, 1.10, 1.15, 1.20, 1.30, 1.40]]
        strikes = sorted(set(strikes))

        for strike in strikes:
            # Simplified option pricing
            moneyness = (strike - spot) / spot
            # IV varies with moneyness (smile)
            atm_iv = 0.90  # 90% IV typical for UPST
            iv = atm_iv * (1 + 0.3 * moneyness**2 + 0.1 * abs(moneyness))
            iv = min(2.5, max(0.4, iv))

            # Simplified intrinsic + time value
            call_intrinsic = max(spot - strike, 0)
            put_intrinsic = max(strike - spot, 0)

            call_time = spot * iv * (T**0.5) * 0.4
            put_time = spot * iv * (T**0.5) * 0.4

            call_price = call_intrinsic + call_time * max(0.1, 1 - abs(moneyness))
            put_price = put_intrinsic + put_time * max(0.1, 1 - abs(moneyness))

            # OI and volume (concentrated near ATM)
            oi_factor = max(10, int(3000 * math.exp(-5 * moneyness**2)))
            vol_factor = int(oi_factor * random.uniform(0.05, 0.3))

            calls.append({
                "strike": strike,
                "expiration": exp,
                "type": "call",
                "bid": round(max(0, call_price * 0.95), 2),
                "ask": round(call_price * 1.05, 2),
                "lastPrice": round(call_price, 2),
                "volume": vol_factor,
                "openInterest": oi_factor + random.randint(-200, 200),
                "impliedVolatility": round(iv, 4),
                "inTheMoney": strike < spot,
                "contractSymbol": f"UPST{exp.replace('-','')[:6]}C{int(strike)}",
            })

            puts.append({
                "strike": strike,
                "expiration": exp,
                "type": "put",
                "bid": round(max(0, put_price * 0.95), 2),
                "ask": round(put_price * 1.05, 2),
                "lastPrice": round(put_price, 2),
                "volume": int(vol_factor * 1.2),  # Slight put bias
                "openInterest": int(oi_factor * 1.3) + random.randint(-200, 200),
                "impliedVolatility": round(iv * 1.05, 4),  # Slight put skew
                "inTheMoney": strike > spot,
                "contractSymbol": f"UPST{exp.replace('-','')[:6]}P{int(strike)}",
            })

    return {
        "ticker": "UPST",
        "expirations": expirations,
        "calls": calls,
        "puts": puts,
        "timestamp": datetime.utcnow().isoformat(),
        "source": "fallback_synthetic",
        "data_note": "Synthetic options data - live data unavailable",
    }
