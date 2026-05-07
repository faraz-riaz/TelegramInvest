# Personal Market Alert App

Self-hosted market alerts for one personal user. The app fetches Alpaca 5-minute stock bars, calculates indicators, evaluates rule-based strategies, stores signal history, and sends Telegram BUY / SELL / RISK alerts. It does not execute trades and has no brokerage order code.

## Stack

- Python 3.11, FastAPI, SQLAlchemy 2.0, Alembic
- PostgreSQL
- APScheduler worker every 5 minutes
- Simple browser frontend served by FastAPI
- Docker Compose
- Alpaca Market Data API
- Telegram Bot API

## Local Run

1. Copy environment settings:

```bash
cp .env.example .env
```

2. Edit `.env` with your Alpaca keys, Telegram bot token, chat ID later in the UI, and `ADMIN_PASSWORD`.

3. Build and start:

```bash
docker compose up -d --build
```

4. Run migrations:

```bash
docker compose exec app alembic upgrade head
```

5. Open the app:

```text
http://localhost:8000
```

Use your `ADMIN_PASSWORD` on the login screen. The same password is sent as the `X-Admin-Password` header for API calls.

## Manual Checks

```bash
curl http://localhost:8000/health
curl -H "X-Admin-Password: your-password" http://localhost:8000/watchlist
```

Run one scan from the UI or:

```bash
curl -X POST -H "X-Admin-Password: your-password" http://localhost:8000/worker/run-once
```

## Configuration

Environment variables:

- `DATABASE_URL`
- `ALPACA_API_KEY`
- `ALPACA_API_SECRET`
- `ALPACA_FEED=iex`
- `TELEGRAM_BOT_TOKEN`
- `TELEGRAM_CHAT_ID=8308110284`
- `ADMIN_PASSWORD`
- `APP_TIMEZONE=Asia/Qatar`
- `DEFAULT_TIMEFRAME=5Min`
- `CORS_ORIGINS=http://localhost:8000`

Secrets stay in `.env`; they are not stored in the database. If `TELEGRAM_CHAT_ID` is set in `.env`, that chat ID is locked and the app UI/API will not change it. The database stores app settings such as alert toggles, default timeframe, and Alpaca feed.

## Strategy Rules

Rules are evaluated by signal side in this order:

1. RISK
2. SELL
3. BUY
4. WATCH
5. NO_SIGNAL

Required rules must pass. Optional rules add confidence based on weight.

Confidence:

```text
sum(weights of passed rules) / sum(weights of all relevant rules) * 100
```

Telegram sends BUY, SELL, and RISK by default. WATCH Telegram alerts can be enabled in Settings. Cooldown prevents repeat Telegram spam for the same ticker, strategy, and signal type.

Supported comparison operators in the builder:

- `>`
- `>=`
- `<`
- `<=`
- `between`
- `eq`

Metric-to-metric rules are supported by using another metric name as the value, for example `close > ema_20`.

## Indicators

The worker calculates:

- SMA 20 / 50
- EMA 20 / 50
- RSI 14
- MACD line, signal, histogram
- Bollinger Bands 20, 2 std
- ATR 14
- Average volume 20
- Volume ratio
- Previous high / low in the evaluation snapshot
- 20-period high / low

Detector functions for common patterns live in `app/services/detectors.py`; the MVP strategy builder uses generic indicator/operator rules so custom strategies can be edited from the UI.

## Watchlist Charts

The Watchlist page includes candlestick charts with volume for saved tickers. Chart ranges are fetched from Alpaca on demand using OHLCV bars:

- `2H`: 1-minute candles
- `1D`: 5-minute candles
- `5D`: 15-minute candles
- `1M`: 1-hour candles
- `3M`, `6M`, `1Y`: 1-day candles

The browser loads Lightweight Charts from a pinned CDN URL, so the chart panel needs browser network access in addition to configured Alpaca credentials.

The chart panel also supports toggleable overlays for SMA 20, SMA 50, EMA 20, EMA 50, Bollinger Bands, and 20-period average volume.

## GCP VM Deployment

1. Create an Ubuntu Compute Engine VM.
2. Open firewall only for SSH and HTTP/HTTPS. Avoid exposing PostgreSQL.
3. Install Docker and the Compose plugin:

```bash
sudo apt-get update
sudo apt-get install -y ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo tee /etc/apt/keyrings/docker.asc >/dev/null
sudo chmod a+r /etc/apt/keyrings/docker.asc
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | sudo tee /etc/apt/sources.list.d/docker.list >/dev/null
sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo usermod -aG docker "$USER"
```

4. Clone this repo on the VM.
5. Create `.env` from `.env.example` and fill in secrets.
6. Start the app:

```bash
docker compose up -d --build
```

7. Run migrations:

```bash
docker compose exec app alembic upgrade head
```

8. Check health:

```bash
curl http://localhost:8000/health
```

9. Configure a reverse proxy later with Caddy or Nginx.
10. Use HTTPS if exposed publicly.

## Tests

```bash
pip install -r requirements.txt
pytest
```

## Non-Goals

This project intentionally excludes auto-trading, brokerage order execution, multi-user accounts, payments, AI trading models, options flow, and news scraping.
