from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from config import Config
from ai_engine import AIEngine
from trader import Trader
from notifier import Notifier
from database import PriceHistory, SessionLocal
from data_fetcher import DataFetcher
import logging

logger = logging.getLogger(__name__)
scheduler = BackgroundScheduler(timezone="Asia/Kolkata")


def scan_and_decide():
    """Main job: scan all stocks and execute decisions."""
    logger.info("[Scheduler] Starting market scan...")
    results = []

    for symbol in Config.WATCHLIST:
        try:
            result = AIEngine.analyze_stock(symbol)
            results.append(result)
            action = result.get("action")
            confidence = result.get("confidence", 0)

            # BUY — only if confidence above threshold
            if (action == "BUY"
                    and confidence >= Config.BUY_CONFIDENCE_THRESHOLD):
                Trader.buy_stock(
                    symbol,
                    Config.MAX_INVESTMENT_PER_STOCK,
                    result
                )

            # SELL — check existing portfolio
            elif action == "SELL":
                portfolio = Trader.get_portfolio_value()
                holding_symbols = [h["symbol"] for h in portfolio["holdings"]]
                if symbol in holding_symbols:
                    Trader.sell_stock(symbol, result.get("reason", "AI signal"))

        except Exception as e:
            logger.error(f"[Scheduler] Error for {symbol}: {e}")

    Notifier.send_daily_summary(results)
    logger.info(f"[Scheduler] Scan done. {len(results)} stocks analyzed.")


def check_portfolio_pnl():
    """Check portfolio P&L and alert on big drops."""
    portfolio = Trader.get_portfolio_value()
    for holding in portfolio["holdings"]:
        if holding["pnl_pct"] <= Config.SELL_THRESHOLD:
            Notifier.send_warning(
                holding["symbol"],
                f"Stock dropped {holding['pnl_pct']:.1f}% from your buy price "
                f"({holding['buy_price']} → {holding['current_price']}). "
                f"Consider selling to limit losses."
            )


def record_prices():
    """Save current prices to DB every 15 min for history."""
    db = SessionLocal()
    for symbol in Config.WATCHLIST[:10]:   # top 10 only to save API calls
        try:
            price = DataFetcher.get_current_price(symbol)
            if price > 0:
                record = PriceHistory(symbol=symbol, price=price)
                db.add(record)
        except Exception:
            pass
    db.commit()
    db.close()


def send_portfolio_report():
    """Daily portfolio report at 4 PM IST."""
    portfolio = Trader.get_portfolio_value()
    Notifier.send_portfolio_update(portfolio)


def setup_scheduler():
    # Market scan every N minutes
    scheduler.add_job(
        scan_and_decide,
        IntervalTrigger(minutes=Config.SCAN_INTERVAL_MINUTES),
        id="market_scan",
        name="Market Scan",
        replace_existing=True,
    )

    # Portfolio P&L check every 30 min
    scheduler.add_job(
        check_portfolio_pnl,
        IntervalTrigger(minutes=30),
        id="pnl_check",
        name="P&L Check",
        replace_existing=True,
    )

    # Record prices every 15 min
    scheduler.add_job(
        record_prices,
        IntervalTrigger(minutes=15),
        id="price_record",
        name="Price Recorder",
        replace_existing=True,
    )

    # Daily report at 4 PM IST (market close)
    scheduler.add_job(
        send_portfolio_report,
        CronTrigger(hour=16, minute=0, timezone="Asia/Kolkata"),
        id="daily_report",
        name="Daily Report",
        replace_existing=True,
    )

    scheduler.start()
    logger.info("[Scheduler] All jobs started.")
    return scheduler
