# Crypto Alert Agent

An autonomous cryptocurrency monitoring agent that tracks price movements and sends real-time notifications when user-defined conditions are met.

## Features

- **Real-time Monitoring**: Continuously monitors 7 major cryptocurrencies (BTC, ETH, SOL, ADA, DOT, LINK, AVAX)
- **Custom Alert Conditions**: User-defined price drop/surge alerts with configurable timeframes
- **Multiple Notification Channels**: Console, email, and webhook notifications (Slack/Discord)
- **Volatility Detection**: Identifies unusual market volatility patterns
- **Anti-spam Protection**: Cooldown periods prevent notification flooding
- **Persistent State**: Maintains price history and alert data across restarts

## Quick Start

### Prerequisites
- Python 3.7+
- `requests` library

### Installation

1. Clone the repository:
```bash
git clone https://github.com/yourusername/crypto-alert-agent.git
cd crypto-alert-agent
```

2. Install dependencies:
```bash
pip install requests
```

3. Configure your alerts by editing `alert_config.json`

4. Run the agent:
```bash
python crypto_alert_agent.py
```

## Configuration

Edit `alert_config.json` to customize:

- **Monitored coins**
- **Alert thresholds** (e.g., -5% drop, +10% surge)
- **Time windows** (e.g., 1 hour, 30 minutes)
- **Notification settings**

### Example Alert Conditions

```json
{
  "name": "Major BTC Drop",
  "type": "price_change",
  "threshold": -5.0,
  "timeframe_minutes": 60,
  "coins": ["BTC"],
  "priority": "HIGH"
}
```

## Notification Setup

### Email Notifications
1. Enable 2-factor authentication on Gmail
2. Generate an app password
3. Update `alert_config.json` with your credentials

### Webhook Notifications
- Slack: Create webhook at https://api.slack.com/apps
- Discord: Create webhook in server settings

## Use Cases

- **Day Trading**: Quick alerts for rapid price movements
- **Portfolio Monitoring**: Track significant changes in holdings
- **Risk Management**: Early warning system for market crashes
- **Research**: Study cryptocurrency volatility patterns

## Sample Output

```
Enhanced Crypto Alert Agent Starting...
Monitoring: BTC, ETH, SOL, ADA, DOT, LINK, AVAX
Alert conditions: 3
Check interval: 300 seconds

[CRITICAL] CRYPTO ALERT TRIGGERED
============================================================
Condition: Major Drop Alert
Coin: BTC
Priority: HIGH
Message: BTC dropped 5.23% in 60 minutes
Time: 2025-08-01T14:35:22
============================================================
```

## Technical Architecture

- **Event-driven monitoring**: Only processes when conditions are met
- **API integration**: Uses CoinGecko API for real-time price data
- **Configurable timeframes**: Supports alerts from minutes to hours
- **Robust error handling**: Graceful handling of network issues
- **State persistence**: JSON-based state management

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/new-feature`)
3. Commit your changes (`git commit -am 'Add new feature'`)
4. Push to the branch (`git push origin feature/new-feature`)
5. Create a Pull Request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Roadmap

- [ ] Support for additional exchanges (Binance, Coinbase)
- [ ] Technical indicator alerts (RSI, MACD)
- [ ] Web dashboard interface
- [ ] Mobile app notifications
- [ ] Portfolio integration
- [ ] Machine learning price prediction

## Author

Built as part of autonomous system development research, demonstrating event-driven monitoring capabilities applicable to fraud detection and financial surveillance systems.