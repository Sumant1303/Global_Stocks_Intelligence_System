import openai
from groq import Groq
from config import Config
from data_fetcher import DataFetcher
from analyzer import TechnicalAnalyzer
from news_fetcher import NewsFetcher
from database import AIDecision, SessionLocal
from datetime import datetime
import json
import logging

logger = logging.getLogger(__name__)

openai.api_key = Config.OPENAI_API_KEY
groq_client = Groq(api_key=Config.GROQ_API_KEY)


class AIEngine:

    @staticmethod
    def _build_prompt(symbol: str, tech: dict, news: list, sentiment: dict, price: float) -> str:
        news_text = "\n".join([f"- {n['title']}" for n in news[:8]])
        return f"""
You are an expert stock market analyst. Analyze the following data and make a decision.

STOCK: {symbol}
CURRENT PRICE: {price}

TECHNICAL ANALYSIS (Score 0-100, higher = more bullish):
- Overall Score: {tech['score']}
- Signal: {tech['signal']}
- RSI: {tech['indicators'].get('rsi', 'N/A')}
- MACD: {tech['indicators'].get('macd', 'N/A')}
- EMA20: {tech['indicators'].get('ema20', 'N/A')}
- EMA50: {tech['indicators'].get('ema50', 'N/A')}
- Volume Ratio: {tech['indicators'].get('volume_ratio', 'N/A')}
- 1-Day Change: {tech['indicators'].get('change_1d', 'N/A')}%
- 5-Day Change: {tech['indicators'].get('change_5d', 'N/A')}%
- 1-Month Change: {tech['indicators'].get('change_1m', 'N/A')}%

MARKET SENTIMENT:
- Bullish %: {sentiment.get('bullish_pct', 0)}%
- Bearish %: {sentiment.get('bearish_pct', 0)}%
- News Score: {sentiment.get('news_score', 0)}

RECENT NEWS:
{news_text}

Based on this data, provide your analysis in this exact JSON format:
{{
  "action": "BUY" or "SELL" or "HOLD",
  "confidence": <number 0-100>,
  "reason": "<2-3 sentence explanation in simple English>",
  "risk_level": "LOW" or "MEDIUM" or "HIGH",
  "target_price": <estimated target price as number>,
  "stop_loss": <suggested stop loss price as number>
}}

Return ONLY the JSON, no other text.
"""

    @staticmethod
    def _call_openai(prompt: str) -> dict:
        try:
            response = openai.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_tokens=300,
            )
            text = response.choices[0].message.content.strip()
            return json.loads(text)
        except Exception as e:
            logger.warning(f"[OpenAI] failed: {e}")
            return None

    @staticmethod
    def _call_groq(prompt: str) -> dict:
        try:
            response = groq_client.chat.completions.create(
                model="llama3-70b-8192",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_tokens=300,
            )
            text = response.choices[0].message.content.strip()
            text = text.replace("```json", "").replace("```", "").strip()
            return json.loads(text)
        except Exception as e:
            logger.warning(f"[Groq] failed: {e}")
            return None

    @staticmethod
    def analyze_stock(symbol: str) -> dict:
        logger.info(f"[AI] Analyzing {symbol}...")

        price = DataFetcher.get_current_price(symbol)
        if price == 0:
            return {"action": "HOLD", "confidence": 0, "reason": "Price data unavailable"}

        tech = TechnicalAnalyzer.analyze(symbol)
        company_info = DataFetcher.get_company_info(symbol)
        news = NewsFetcher.get_stock_news(symbol, company_info.get("name", ""))
        sentiment = NewsFetcher.get_market_sentiment(symbol)

        prompt = AIEngine._build_prompt(symbol, tech, news, sentiment, price)

        result = AIEngine._call_openai(prompt)
        if not result:
            result = AIEngine._call_groq(prompt)
        if not result:
            result = {
                "action": tech["signal"],
                "confidence": tech["score"],
                "reason": f"Technical analysis only. Score: {tech['score']}",
                "risk_level": "MEDIUM",
                "target_price": price * 1.05,
                "stop_loss": price * 0.95,
            }

        # ── Save to DB — float() wrap to fix np.float64 error ──
        try:
            db = SessionLocal()
            decision = AIDecision(
                symbol=symbol,
                action=result.get("action", "HOLD"),
                confidence=float(result.get("confidence", 0)),
                reason=result.get("reason", ""),
                price_at_decision=float(price),
                technical_score=float(tech.get("score", 0)),
                sentiment_score=float(sentiment.get("news_score", 0)),
            )
            db.add(decision)
            db.commit()
            db.close()
        except Exception as e:
            logger.error(f"[DB] Decision save failed: {e}")

        result["symbol"] = symbol
        result["current_price"] = float(price)
        result["technical_score"] = float(tech.get("score", 0))
        result["indicators"] = tech.get("indicators", {})

        logger.info(f"[AI] {symbol}: {result['action']} ({result['confidence']}%)")
        return result

    @staticmethod
    def analyze_portfolio_health(portfolio_items: list) -> str:
        if not portfolio_items:
            return "Portfolio is empty."

        summary = "\n".join([
            f"- {item['symbol']}: bought at {item['buy_price']}, "
            f"current {item['current_price']}, "
            f"P&L: {item['pnl_pct']:.1f}%"
            for item in portfolio_items
        ])

        prompt = f"""
You are a portfolio advisor. Here is the user's current portfolio:
{summary}

Give a brief health assessment (3-4 sentences) and one actionable suggestion.
Be direct and simple.
"""
        try:
            response = groq_client.chat.completions.create(
                model="llama3-70b-8192",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_tokens=200,
            )
            return response.choices[0].message.content.strip()
        except Exception:
            return "Portfolio analysis unavailable."