"""
Global Stock AI Agent
=====================
Run: python main.py

Commands:
  python main.py            → Start agent (continuous mode)
  python main.py scan       → Run one manual scan
  python main.py portfolio  → Show portfolio
  python main.py analyze AAPL  → Analyze one stock
"""

import sys
import time
import logging
from database import init_db
from scheduler import setup_scheduler
from ai_engine import AIEngine
from trader import Trader
from portfolio import PortfolioManager
from notifier import Notifier
from config import Config

# ── Logging Setup ─────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("agent.log"),
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger(__name__)


def run_agent():
    """Main agent loop."""
    logger.info("=" * 50)
    logger.info("  Global Stock AI Agent Starting...")
    logger.info(f"  PAPER MODE: {Config.PAPER_MODE}")
    logger.info(f"  Watchlist: {len(Config.WATCHLIST)} stocks")
    logger.info(f"  Scan every: {Config.SCAN_INTERVAL_MINUTES} min")
    logger.info("=" * 50)

    # Init DB
    init_db()

    # Send startup message to Telegram
    Notifier._send_telegram(
        f"🤖 <b>Stock AI Agent Started</b>\n\n"
        f"📋 Watching {len(Config.WATCHLIST)} stocks\n"
        f"⏱ Scanning every {Config.SCAN_INTERVAL_MINUTES} minutes\n"
        f"📄 Paper mode: {Config.PAPER_MODE}"
    )

    # Start scheduler
    sched = setup_scheduler()

    try:
        while True:
            time.sleep(60)
    except (KeyboardInterrupt, SystemExit):
        sched.shutdown()
        logger.info("[Agent] Stopped by user.")


def run_manual_scan():
    """One-time scan of all watchlist stocks."""
    init_db()
    results = []
    print(f"\nScanning {len(Config.WATCHLIST)} stocks...\n")
    for symbol in Config.WATCHLIST:
        result = AIEngine.analyze_stock(symbol)
        results.append(result)
        action = result.get("action")
        conf = result.get("confidence", 0)
        price = result.get("current_price", 0)
        indicator = "🟢" if action == "BUY" else "🔴" if action == "SELL" else "🟡"
        print(f"{indicator} {symbol:20s} | {action:4s} | Conf: {conf:.0f}% | Price: {price}")
    Notifier.send_daily_summary(results)


def analyze_single(symbol: str):
    """Analyze and print one stock."""
    init_db()
    print(f"\nAnalyzing {symbol}...\n")
    result = AIEngine.analyze_stock(symbol)
    print(f"Symbol   : {result['symbol']}")
    print(f"Action   : {result['action']}")
    print(f"Confidence: {result['confidence']}%")
    print(f"Price    : {result.get('current_price', 0)}")
    print(f"Tech Score: {result.get('technical_score', 0)}")
    print(f"\nReason:\n{result.get('reason', '')}")
    indicators = result.get("indicators", {})
    if indicators:
        print(f"\nIndicators:")
        for k, v in indicators.items():
            print(f"  {k}: {v}")


if __name__ == "__main__":
    args = sys.argv[1:]

    if not args:
        run_agent()
    elif args[0] == "scan":
        run_manual_scan()
    elif args[0] == "portfolio":
        init_db()
        PortfolioManager.print_portfolio()
    elif args[0] == "analyze" and len(args) > 1:
        analyze_single(args[1].upper())
    elif args[0] == "health":
        init_db()
        PortfolioManager.generate_health_report()
    else:
        print(__doc__)
