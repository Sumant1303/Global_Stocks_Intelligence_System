# """
# Flask Dashboard Server
# """
# from flask import Flask, jsonify, send_from_directory
# from flask_cors import CORS
# from config import Config
# import logging

# app = Flask(__name__, template_folder="templates")
# CORS(app)
# logger = logging.getLogger(__name__)

# def safe_float(v):
#     try: return float(v)
#     except: return 0.0

# @app.route("/")
# def index():
#     return send_from_directory("templates", "dashboard.html")

# @app.route("/api/market")
# def market_overview():
#     try:
#         import yfinance as yf
#         indices = {
#             "NIFTY 50":  "^NSEI",
#             "SENSEX":    "^BSESN",
#             "NASDAQ":    "^IXIC",
#             "S&P 500":   "^GSPC",
#             "DOW JONES": "^DJI",
#         }
#         result = []
#         for name, ticker in indices.items():
#             try:
#                 t    = yf.Ticker(ticker)
#                 hist = t.history(period="2d")
#                 if len(hist) >= 2:
#                     prev = safe_float(hist["Close"].iloc[-2])
#                     curr = safe_float(hist["Close"].iloc[-1])
#                     chg  = round(curr - prev, 2)
#                     chgp = round((chg / prev) * 100, 2) if prev else 0
#                 else:
#                     curr = chg = chgp = 0
#                 result.append({"name": name, "value": round(curr,2),
#                                 "change": chg, "change_pct": chgp})
#             except Exception as e:
#                 logger.warning(f"Index {ticker}: {e}")
#                 result.append({"name": name, "value": 0, "change": 0, "change_pct": 0})
#         return jsonify(result)
#     except Exception as e:
#         return jsonify({"error": str(e)}), 500

# @app.route("/api/stocks")
# def get_stocks():
#     try:
#         from database import SessionLocal, AIDecision
#         import yfinance as yf
#         from data_fetcher import DataFetcher
#         db = SessionLocal()
#         decisions = (db.query(AIDecision)
#                      .order_by(AIDecision.created_at.desc())
#                      .limit(200).all())
#         seen = set()
#         result = []
#         for d in decisions:
#             if d.symbol in seen:
#                 continue
#             seen.add(d.symbol)
#             price = DataFetcher.get_current_price(d.symbol)
#             try:
#                 t    = yf.Ticker(d.symbol)
#                 h    = t.history(period="2d")
#                 prev = safe_float(h["Close"].iloc[-2]) if len(h)>=2 else price
#                 chgp = round((price-prev)/prev*100,2) if prev else 0
#                 sector = t.info.get("sector","—") or "—"
#             except Exception:
#                 chgp=0; sector="—"
#             result.append({
#                 "symbol":     d.symbol,
#                 "action":     d.action,
#                 "confidence": round(safe_float(d.confidence),1),
#                 "price":      round(safe_float(price),2),
#                 "change_pct": chgp,
#                 "reason":     d.reason or "",
#                 "tech_score": round(safe_float(d.technical_score),1),
#                 "sector":     sector,
#                 "scanned_at": str(d.created_at)[:16],
#             })
#         db.close()
#         return jsonify(result)
#     except Exception as e:
#         logger.error(f"/api/stocks error: {e}")
#         return jsonify({"error": str(e)}), 500

# @app.route("/api/portfolio")
# def get_portfolio():
#     try:
#         from database import SessionLocal, Portfolio
#         from data_fetcher import DataFetcher
#         db = SessionLocal()
#         holdings = db.query(Portfolio).filter_by(is_active=True).all()
#         db.close()
#         items = []
#         total_inv = total_val = 0.0
#         for h in holdings:
#             curr = DataFetcher.get_current_price(h.symbol)
#             bp   = safe_float(h.buy_price)
#             qty  = safe_float(h.quantity)
#             inv  = safe_float(h.invested_amount)
#             pnl  = round((curr - bp) * qty, 2)
#             pnlp = round((curr - bp) / bp * 100, 2) if bp else 0
#             items.append({
#                 "symbol":    h.symbol,
#                 "quantity":  qty,
#                 "buy_price": round(bp,2),
#                 "current":   round(curr,2),
#                 "invested":  round(inv,2),
#                 "value":     round(curr*qty,2),
#                 "pnl":       pnl,
#                 "pnl_pct":   pnlp,
#                 "market":    h.market,
#             })
#             total_inv += inv
#             total_val += curr * qty
#         pnl_t  = round(total_val - total_inv, 2)
#         pnlp_t = round(pnl_t / total_inv * 100, 2) if total_inv else 0
#         return jsonify({
#             "holdings":       items,
#             "total_invested": round(total_inv,2),
#             "total_value":    round(total_val,2),
#             "total_pnl":      pnl_t,
#             "total_pnl_pct":  pnlp_t,
#         })
#     except Exception as e:
#         return jsonify({"error": str(e)}), 500

# @app.route("/api/alerts")
# def get_alerts():
#     try:
#         from database import SessionLocal, Alert
#         db = SessionLocal()
#         alerts = (db.query(Alert)
#                   .order_by(Alert.sent_at.desc())
#                   .limit(20).all())
#         db.close()
#         return jsonify([{
#             "symbol":  a.symbol,
#             "type":    a.alert_type,
#             "message": a.message,
#             "time":    str(a.sent_at)[:16],
#         } for a in alerts])
#     except Exception as e:
#         return jsonify({"error": str(e)}), 500

# if __name__ == "__main__":
#     from database import init_db
#     init_db()
#     print("\n  Dashboard: http://localhost:5000\n")
#     app.run(debug=True, host="0.0.0.0", port=5000)






























# """
# Flask Dashboard Server
# Run: python dashboard.py
# Open: http://localhost:5000
# """
# from flask import Flask, jsonify, send_from_directory
# from flask_cors import CORS
# from config import Config
# import os
# import logging

# app = Flask(__name__, template_folder="templates")
# CORS(app)
# logger = logging.getLogger(__name__)


# def safe_float(v):
#     try:
#         return float(v)
#     except:
#         return 0.0


# @app.route("/")
# def index():
#     base = os.path.dirname(os.path.abspath(__file__))
#     tmpl = os.path.join(base, "templates", "dashboard.html")
#     with open(tmpl, "r", encoding="utf-8") as f:
#         return f.read()


# @app.route("/api/market")
# def market_overview():
#     try:
#         import yfinance as yf
#         indices = {
#             "NIFTY 50":  "^NSEI",
#             "SENSEX":    "^BSESN",
#             "NASDAQ":    "^IXIC",
#             "S&P 500":   "^GSPC",
#             "DOW JONES": "^DJI",
#         }
#         result = []
#         for name, ticker in indices.items():
#             try:
#                 t    = yf.Ticker(ticker)
#                 hist = t.history(period="2d")
#                 if len(hist) >= 2:
#                     prev = safe_float(hist["Close"].iloc[-2])
#                     curr = safe_float(hist["Close"].iloc[-1])
#                     chg  = round(curr - prev, 2)
#                     chgp = round((chg / prev) * 100, 2) if prev else 0
#                 else:
#                     curr = chg = chgp = 0
#                 result.append({"name": name, "value": round(curr, 2),
#                                 "change": chg, "change_pct": chgp})
#             except Exception as e:
#                 logger.warning(f"Index {ticker}: {e}")
#                 result.append({"name": name, "value": 0, "change": 0, "change_pct": 0})
#         return jsonify(result)
#     except Exception as e:
#         return jsonify({"error": str(e)}), 500


# @app.route("/api/stocks")
# def get_stocks():
#     try:
#         from database import SessionLocal, AIDecision
#         import yfinance as yf
#         from data_fetcher import DataFetcher
#         db = SessionLocal()
#         decisions = (db.query(AIDecision)
#                      .order_by(AIDecision.created_at.desc())
#                      .limit(200).all())
#         seen = set()
#         result = []
#         for d in decisions:
#             if d.symbol in seen:
#                 continue
#             seen.add(d.symbol)
#             price = DataFetcher.get_current_price(d.symbol)
#             try:
#                 t    = yf.Ticker(d.symbol)
#                 h    = t.history(period="2d")
#                 prev = safe_float(h["Close"].iloc[-2]) if len(h) >= 2 else price
#                 chgp = round((price - prev) / prev * 100, 2) if prev else 0
#                 sector = t.info.get("sector", "—") or "—"
#             except Exception:
#                 chgp = 0
#                 sector = "—"
#             result.append({
#                 "symbol":     d.symbol,
#                 "action":     d.action,
#                 "confidence": round(safe_float(d.confidence), 1),
#                 "price":      round(safe_float(price), 2),
#                 "change_pct": chgp,
#                 "reason":     d.reason or "",
#                 "tech_score": round(safe_float(d.technical_score), 1),
#                 "sector":     sector,
#                 "scanned_at": str(d.created_at)[:16],
#             })
#         db.close()
#         return jsonify(result)
#     except Exception as e:
#         logger.error(f"/api/stocks error: {e}")
#         return jsonify({"error": str(e)}), 500


# @app.route("/api/portfolio")
# def get_portfolio():
#     try:
#         from database import SessionLocal, Portfolio
#         from data_fetcher import DataFetcher
#         db = SessionLocal()
#         holdings = db.query(Portfolio).filter_by(is_active=True).all()
#         db.close()
#         items = []
#         total_inv = total_val = 0.0
#         for h in holdings:
#             curr = DataFetcher.get_current_price(h.symbol)
#             bp   = safe_float(h.buy_price)
#             qty  = safe_float(h.quantity)
#             inv  = safe_float(h.invested_amount)
#             pnl  = round((curr - bp) * qty, 2)
#             pnlp = round((curr - bp) / bp * 100, 2) if bp else 0
#             items.append({
#                 "symbol":    h.symbol,
#                 "quantity":  qty,
#                 "buy_price": round(bp, 2),
#                 "current":   round(curr, 2),
#                 "invested":  round(inv, 2),
#                 "value":     round(curr * qty, 2),
#                 "pnl":       pnl,
#                 "pnl_pct":   pnlp,
#                 "market":    h.market,
#             })
#             total_inv += inv
#             total_val += curr * qty
#         pnl_t  = round(total_val - total_inv, 2)
#         pnlp_t = round(pnl_t / total_inv * 100, 2) if total_inv else 0
#         return jsonify({
#             "holdings":       items,
#             "total_invested": round(total_inv, 2),
#             "total_value":    round(total_val, 2),
#             "total_pnl":      pnl_t,
#             "total_pnl_pct":  pnlp_t,
#         })
#     except Exception as e:
#         return jsonify({"error": str(e)}), 500


# @app.route("/api/alerts")
# def get_alerts():
#     try:
#         from database import SessionLocal, Alert
#         db = SessionLocal()
#         alerts = (db.query(Alert)
#                   .order_by(Alert.sent_at.desc())
#                   .limit(20).all())
#         db.close()
#         return jsonify([{
#             "symbol":  a.symbol,
#             "type":    a.alert_type,
#             "message": a.message,
#             "time":    str(a.sent_at)[:16],
#         } for a in alerts])
#     except Exception as e:
#         return jsonify({"error": str(e)}), 500


# @app.route("/api/history/<symbol>")
# def get_history(symbol):
#     try:
#         import yfinance as yf
#         import pandas_ta as ta
#         t    = yf.Ticker(symbol)
#         hist = t.history(period="3mo")
#         if hist.empty:
#             return jsonify({"dates": [], "prices": [], "rsi": []})
#         dates  = [str(d)[:10] for d in hist.index]
#         prices = [round(safe_float(p), 2) for p in hist["Close"]]
#         close  = hist["Close"]
#         rsi_s  = ta.rsi(close, length=14)
#         rsi    = [round(safe_float(v), 1) if v == v else 50 for v in rsi_s]
#         return jsonify({"dates": dates, "prices": prices, "rsi": rsi})
#     except Exception as e:
#         return jsonify({"dates": [], "prices": [], "rsi": [], "error": str(e)})


# if __name__ == "__main__":
#     from database import init_db
#     init_db()
#     print("\n  Dashboard: http://localhost:5000\n")
#     app.run(debug=False, host="0.0.0.0", port=5000)




















"""
Flask Dashboard Server
Run: python dashboard.py
Open: http://localhost:5000
"""
from flask import Flask, jsonify
from flask_cors import CORS
from config import Config
import os, logging

app = Flask(__name__, template_folder="templates")
CORS(app)
logger = logging.getLogger(__name__)

def safe_float(v):
    try: return float(v)
    except: return 0.0

USD_TO_INR = 84.0

def get_usd_inr():
    global USD_TO_INR
    try:
        import yfinance as yf
        t = yf.Ticker("USDINR=X")
        h = t.history(period="1d")
        if not h.empty:
            USD_TO_INR = safe_float(h["Close"].iloc[-1])
    except Exception:
        pass
    return USD_TO_INR

@app.route("/")
def index():
    base = os.path.dirname(os.path.abspath(__file__))
    tmpl = os.path.join(base, "templates", "dashboard.html")
    with open(tmpl, "r", encoding="utf-8") as f:
        return f.read()

@app.route("/api/market")
def market_overview():
    try:
        import yfinance as yf
        indices = {
            "NIFTY 50":  "^NSEI",
            "SENSEX":    "^BSESN",
            "NASDAQ":    "^IXIC",
            "S&P 500":   "^GSPC",
            "DOW JONES": "^DJI",
        }
        result = []
        for name, ticker in indices.items():
            try:
                t    = yf.Ticker(ticker)
                hist = t.history(period="2d")
                if len(hist) >= 2:
                    prev = safe_float(hist["Close"].iloc[-2])
                    curr = safe_float(hist["Close"].iloc[-1])
                    chg  = round(curr - prev, 2)
                    chgp = round((chg / prev) * 100, 2) if prev else 0
                else:
                    curr = chg = chgp = 0
                result.append({"name": name, "value": round(curr,2), "change": chg, "change_pct": chgp})
            except Exception as e:
                result.append({"name": name, "value": 0, "change": 0, "change_pct": 0})
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/stocks")
def get_stocks():
    try:
        from database import SessionLocal, AIDecision
        import yfinance as yf
        from data_fetcher import DataFetcher
        rate = get_usd_inr()
        db = SessionLocal()
        decisions = (db.query(AIDecision).order_by(AIDecision.created_at.desc()).limit(300).all())
        seen = set()
        result = []
        for d in decisions:
            if d.symbol in seen: continue
            seen.add(d.symbol)
            is_indian = ".NS" in d.symbol or ".BO" in d.symbol
            price_raw = DataFetcher.get_current_price(d.symbol)
            price_inr = price_raw if is_indian else round(price_raw * rate, 2)
            try:
                t    = yf.Ticker(d.symbol)
                h    = t.history(period="2d")
                prev = safe_float(h["Close"].iloc[-2]) if len(h)>=2 else price_raw
                chgp = round((price_raw-prev)/prev*100,2) if prev else 0
                info = t.info
                sector   = info.get("sector","—") or "—"
                mktcap   = info.get("marketCap",0) or 0
                pe       = info.get("trailingPE",0) or 0
                pb       = info.get("priceToBook",0) or 0
                week52h  = info.get("fiftyTwoWeekHigh",0) or 0
                week52l  = info.get("fiftyTwoWeekLow",0) or 0
                avg_vol  = info.get("averageVolume",0) or 0
                div_yield= info.get("dividendYield",0) or 0
                beta     = info.get("beta",0) or 0
                longname = info.get("longName", d.symbol)
            except Exception:
                chgp=0; sector="—"; mktcap=0; pe=0; pb=0
                week52h=0; week52l=0; avg_vol=0; div_yield=0; beta=0; longname=d.symbol

            if not is_indian:
                week52h = round(week52h * rate, 2)
                week52l = round(week52l * rate, 2)

            result.append({
                "symbol":     d.symbol,
                "name":       longname,
                "action":     d.action,
                "confidence": round(safe_float(d.confidence),1),
                "price":      price_inr,
                "price_raw":  price_raw,
                "change_pct": chgp,
                "reason":     d.reason or "",
                "tech_score": round(safe_float(d.technical_score),1),
                "sector":     sector,
                "market_cap": mktcap,
                "pe":         round(safe_float(pe),2),
                "pb":         round(safe_float(pb),2),
                "week52h":    week52h,
                "week52l":    week52l,
                "avg_vol":    avg_vol,
                "div_yield":  round(safe_float(div_yield)*100,2),
                "beta":       round(safe_float(beta),2),
                "is_indian":  is_indian,
                "scanned_at": str(d.created_at)[:16],
            })
        db.close()
        return jsonify(result)
    except Exception as e:
        logger.error(f"/api/stocks error: {e}")
        return jsonify({"error": str(e)}), 500

@app.route("/api/portfolio")
def get_portfolio():
    try:
        from database import SessionLocal, Portfolio
        from data_fetcher import DataFetcher
        rate = get_usd_inr()
        db = SessionLocal()
        holdings = db.query(Portfolio).filter_by(is_active=True).all()
        db.close()
        items = []
        total_inv = total_val = 0.0
        for h in holdings:
            is_indian = ".NS" in h.symbol or ".BO" in h.symbol
            curr_raw = DataFetcher.get_current_price(h.symbol)
            curr_inr = curr_raw if is_indian else round(curr_raw * rate, 2)
            bp   = safe_float(h.buy_price)
            qty  = safe_float(h.quantity)
            inv  = safe_float(h.invested_amount)
            pnl  = round((curr_inr - bp) * qty, 2)
            pnlp = round((curr_inr - bp) / bp * 100, 2) if bp else 0
            items.append({
                "symbol": h.symbol, "quantity": qty,
                "buy_price": round(bp,2), "current": curr_inr,
                "invested": round(inv,2), "value": round(curr_inr*qty,2),
                "pnl": pnl, "pnl_pct": pnlp, "market": h.market,
            })
            total_inv += inv
            total_val += curr_inr * qty
        pnl_t  = round(total_val - total_inv, 2)
        pnlp_t = round(pnl_t / total_inv * 100, 2) if total_inv else 0
        return jsonify({"holdings": items, "total_invested": round(total_inv,2),
                        "total_value": round(total_val,2), "total_pnl": pnl_t, "total_pnl_pct": pnlp_t})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/alerts")
def get_alerts():
    try:
        from database import SessionLocal, Alert
        db = SessionLocal()
        alerts = db.query(Alert).order_by(Alert.sent_at.desc()).limit(20).all()
        db.close()
        return jsonify([{"symbol": a.symbol, "type": a.alert_type,
                         "message": a.message, "time": str(a.sent_at)[:16]} for a in alerts])
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/history/<symbol>")
def get_history(symbol):
    try:
        import yfinance as yf
        import pandas_ta as ta
        rate = get_usd_inr()
        is_indian = ".NS" in symbol or ".BO" in symbol
        t    = yf.Ticker(symbol)
        hist = t.history(period="3mo")
        if hist.empty:
            return jsonify({"dates":[],"prices":[],"rsi":[],"macd":[],"volume":[]})
        dates   = [str(d)[:10] for d in hist.index]
        close   = hist["Close"]
        volume  = hist["Volume"]
        prices  = [round(safe_float(p) if is_indian else safe_float(p)*rate, 2) for p in close]
        vols    = [int(safe_float(v)) for v in volume]
        rsi_s   = ta.rsi(close, length=14)
        rsi     = [round(safe_float(v),1) if v==v else 50 for v in rsi_s]
        macd_df = ta.macd(close)
        if macd_df is not None and not macd_df.empty:
            macd = [round(safe_float(v),4) if v==v else 0 for v in macd_df.iloc[:,0]]
        else:
            macd = [0]*len(dates)
        ema20 = ta.ema(close, length=20)
        ema50 = ta.ema(close, length=50)
        ema20_vals = [round(safe_float(v) if is_indian else safe_float(v)*rate,2) if v==v else None for v in ema20]
        ema50_vals = [round(safe_float(v) if is_indian else safe_float(v)*rate,2) if v==v else None for v in ema50]
        return jsonify({"dates":dates,"prices":prices,"rsi":rsi,"macd":macd,
                        "volume":vols,"ema20":ema20_vals,"ema50":ema50_vals})
    except Exception as e:
        return jsonify({"dates":[],"prices":[],"rsi":[],"macd":[],"volume":[],"error":str(e)})

@app.route("/api/summary")
def get_summary():
    try:
        from database import SessionLocal, AIDecision
        db = SessionLocal()
        decisions = db.query(AIDecision).order_by(AIDecision.created_at.desc()).limit(300).all()
        seen = set()
        buy=sell=hold=0
        sector_map = {}
        conf_list = []
        for d in decisions:
            if d.symbol in seen: continue
            seen.add(d.symbol)
            if d.action=="BUY": buy+=1
            elif d.action=="SELL": sell+=1
            else: hold+=1
            conf_list.append(safe_float(d.confidence))
        db.close()
        return jsonify({"buy":buy,"sell":sell,"hold":hold,
                        "avg_confidence":round(sum(conf_list)/len(conf_list),1) if conf_list else 0,
                        "total":len(seen)})
    except Exception as e:
        return jsonify({"error":str(e)}), 500

if __name__ == "__main__":
    from database import init_db
    init_db()
    print("\n  Dashboard: http://localhost:5000\n")
    app.run(debug=False, host="0.0.0.0", port=5000)