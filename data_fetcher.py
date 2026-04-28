import yfinance as yf
import requests
import finnhub
import pandas as pd
from twelvedata import TDClient
from config import Config
from database import cache_get, cache_set
import logging

logger = logging.getLogger(__name__)

finnhub_client = finnhub.Client(api_key=Config.FINNHUB_KEY)
td_client = TDClient(apikey=Config.TWELVE_DATA_KEY)


class DataFetcher:

    @staticmethod
    def get_stock_data(symbol: str, period: str = "3mo") -> pd.DataFrame:
        """
        Fetch OHLCV data — tries yfinance first, falls back to Twelve Data,
        then Alpha Vantage.
        """
        cache_key = f"stock:{symbol}:{period}"
        cached = cache_get(cache_key)
        if cached:
            return pd.DataFrame(cached)

        # 1️⃣ yfinance (free, no key)
        try:
            ticker = yf.Ticker(symbol)
            df = ticker.history(period=period)
            if not df.empty:
                cache_set(cache_key, df.reset_index().to_dict("records"), ttl=300)
                logger.info(f"[yfinance] {symbol} data fetched")
                return df
        except Exception as e:
            logger.warning(f"[yfinance] {symbol} failed: {e}")

        # 2️⃣ Twelve Data fallback
        try:
            ts = td_client.time_series(symbol=symbol, interval="1day", outputsize=90)
            df = ts.as_pandas()
            if not df.empty:
                cache_set(cache_key, df.reset_index().to_dict("records"), ttl=300)
                logger.info(f"[TwelveData] {symbol} data fetched")
                return df
        except Exception as e:
            logger.warning(f"[TwelveData] {symbol} failed: {e}")

        # 3️⃣ Alpha Vantage fallback
        try:
            url = (
                f"https://www.alphavantage.co/query"
                f"?function=TIME_SERIES_DAILY&symbol={symbol}"
                f"&outputsize=compact&apikey={Config.ALPHA_VANTAGE_KEY}"
            )
            res = requests.get(url, timeout=10).json()
            ts_data = res.get("Time Series (Daily)", {})
            if ts_data:
                rows = [
                    {
                        "Date": date,
                        "Open": float(v["1. open"]),
                        "High": float(v["2. high"]),
                        "Low": float(v["3. low"]),
                        "Close": float(v["4. close"]),
                        "Volume": float(v["5. volume"]),
                    }
                    for date, v in list(ts_data.items())[:90]
                ]
                df = pd.DataFrame(rows).set_index("Date")
                cache_set(cache_key, df.reset_index().to_dict("records"), ttl=300)
                logger.info(f"[AlphaVantage] {symbol} data fetched")
                return df
        except Exception as e:
            logger.warning(f"[AlphaVantage] {symbol} failed: {e}")

        logger.error(f"All data sources failed for {symbol}")
        return pd.DataFrame()

    @staticmethod
    def get_current_price(symbol: str) -> float:
        """Get latest price — Finnhub first, yfinance fallback."""
        try:
            quote = finnhub_client.quote(symbol)
            if quote and quote.get("c", 0) > 0:
                return float(quote["c"])
        except Exception as e:
            logger.warning(f"[Finnhub] price {symbol}: {e}")

        try:
            ticker = yf.Ticker(symbol)
            info = ticker.fast_info
            return float(info.last_price)
        except Exception as e:
            logger.warning(f"[yfinance] price {symbol}: {e}")

        return 0.0

    @staticmethod
    def get_company_info(symbol: str) -> dict:
        """Get company name, sector, market cap."""
        try:
            ticker = yf.Ticker(symbol)
            info = ticker.info
            return {
                "name": info.get("longName", symbol),
                "sector": info.get("sector", "Unknown"),
                "industry": info.get("industry", "Unknown"),
                "market_cap": info.get("marketCap", 0),
                "country": info.get("country", "Unknown"),
            }
        except Exception:
            return {"name": symbol, "sector": "Unknown", "industry": "Unknown",
                    "market_cap": 0, "country": "Unknown"}

    @staticmethod
    def get_bulk_prices(symbols: list) -> dict:
        """Fetch prices for multiple symbols at once."""
        prices = {}
        for symbol in symbols:
            prices[symbol] = DataFetcher.get_current_price(symbol)
        return prices
