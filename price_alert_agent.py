import requests
import time
import json
import os
import smtplib
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

class EnhancedCryptoAlertAgent:
    """Autonomous cryptocurrency monitoring agent with real-time notifications"""
    
    def __init__(self, config_file='alert_config.json'):
        self.api_url = "https://api.coingecko.com/api/v3/simple/price"
        self.state_file = 'alert_state.json'
        self.config_file = config_file
        
        # Load configuration
        self.config = self.load_config()
        
        # Load persistent state
        self.state = self.load_state()
        
        # Initialize if first run
        if not self.state:
            self.state = {
                'previous_prices': {},
                'price_history': {},
                'alerts_sent': [],
                'last_check': None,
                'total_alerts': 0,
                'agent_start_time': datetime.now().isoformat(),
                'alert_cooldowns': {}  # Prevent spam alerts
            }
            # Convert set to list for JSON serialization
            if 'processed_tweets' in self.state:
                self.state['processed_tweets'] = list(self.state['processed_tweets'])
    
    def load_config(self) -> dict:
        """Load agent configuration with notification settings"""
        default_config = {
            'coins': {
                'bitcoin': 'BTC',
                'ethereum': 'ETH', 
                'solana': 'SOL',
                'cardano': 'ADA',
                'polkadot': 'DOT',
                'chainlink': 'LINK',
                'avalanche-2': 'AVAX'
            },
            'alert_conditions': [
                {
                    'name': 'Major Drop Alert',
                    'type': 'price_change',
                    'threshold': -5.0,
                    'timeframe_minutes': 60,
                    'coins': ['BTC', 'ETH'],
                    'priority': 'HIGH'
                },
                {
                    'name': 'Surge Alert',
                    'type': 'price_change', 
                    'threshold': 10.0,
                    'timeframe_minutes': 30,
                    'coins': ['ALL'],
                    'priority': 'MEDIUM'
                },
                {
                    'name': 'Volatility Spike',
                    'type': 'volatility',
                    'threshold': 20.0,
                    'timeframe_minutes': 240,
                    'coins': ['ALL'],
                    'priority': 'LOW'
                }
            ],
            'notifications': {
                'email': {
                    'enabled': False,
                    'smtp_server': 'smtp.gmail.com',
                    'smtp_port': 587,
                    'sender_email': 'your_email@gmail.com',
                    'sender_password': 'your_app_password',
                    'recipients': ['trader@example.com']
                },
                'webhook': {
                    'enabled': False,
                    'url': 'https://hooks.slack.com/your/webhook/url',
                    'method': 'POST'
                },
                'console': {
                    'enabled': True
                }
            },
            'check_interval': 300,  # 5 minutes
            'max_history_length': 288,  # 24 hours of 5-min intervals
            'cooldown_minutes': 30  # Prevent alert spam
        }
        
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r') as f:
                    loaded_config = json.load(f)
                    # Properly merge configurations - loaded config should override defaults
                    for key, value in loaded_config.items():
                        if isinstance(value, dict) and key in default_config and isinstance(default_config[key], dict):
                            default_config[key].update(value)
                        else:
                            default_config[key] = value
                print(f"Loaded configuration from {self.config_file}")
            except Exception as e:
                print(f"Error loading config: {e}, using defaults")
        else:
            print(f"Config file {self.config_file} not found, using defaults")
        
        return default_config
    
    def load_state(self) -> Optional[dict]:
        """Load persistent state from file"""
        if os.path.exists(self.state_file):
            try:
                with open(self.state_file, 'r') as f:
                    return json.load(f)
            except Exception as e:
                print(f"Error loading state: {e}")
        return None
    
    def save_state(self):
        """Save current state to file"""
        try:
            # Convert any sets to lists for JSON serialization
            state_copy = self.state.copy()
            if 'processed_tweets' in state_copy and isinstance(state_copy['processed_tweets'], set):
                state_copy['processed_tweets'] = list(state_copy['processed_tweets'])
                
            with open(self.state_file, 'w') as f:
                json.dump(state_copy, f, indent=2)
        except Exception as e:
            print(f"Error saving state: {e}")
    
    def get_current_prices(self) -> Optional[Dict[str, float]]:
        """Fetch current cryptocurrency prices"""
        try:
            params = {
                'ids': ','.join(self.config['coins'].keys()),
                'vs_currencies': 'usd'
            }
            
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Fetching prices from CoinGecko...")
            response = requests.get(self.api_url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            current_prices = {}
            for coin_id, ticker in self.config['coins'].items():
                if coin_id in data and 'usd' in data[coin_id]:
                    current_prices[ticker] = data[coin_id]['usd']
                else:
                    print(f"Warning: Could not get price for {coin_id}")
            
            print(f"Successfully fetched {len(current_prices)} prices")
            return current_prices
            
        except requests.exceptions.RequestException as e:
            print(f"Network error fetching prices: {e}")
            return None
        except json.JSONDecodeError as e:
            print(f"JSON decode error: {e}")
            return None
        except Exception as e:
            print(f"Unexpected error fetching prices: {e}")
            return None
    
    def update_price_history(self, current_prices: Dict[str, float]):
        """Update price history for time-window analysis"""
        timestamp = datetime.now()
        
        for ticker, price in current_prices.items():
            if ticker not in self.state['price_history']:
                self.state['price_history'][ticker] = []
            
            self.state['price_history'][ticker].append({
                'price': price,
                'timestamp': timestamp.isoformat()
            })
            
            # Trim history to max length
            max_len = self.config['max_history_length']
            if len(self.state['price_history'][ticker]) > max_len:
                self.state['price_history'][ticker] = self.state['price_history'][ticker][-max_len:]
    
    def calculate_timeframe_change(self, ticker: str, minutes: int) -> Optional[float]:
        """Calculate price change over specific timeframe"""
        if ticker not in self.state['price_history']:
            return None
        
        history = self.state['price_history'][ticker]
        if len(history) < 2:
            return None
        
        current_time = datetime.now()
        target_time = current_time - timedelta(minutes=minutes)
        
        # Find price closest to target time
        target_price = None
        current_price = history[-1]['price']
        
        for entry in reversed(history):
            entry_time = datetime.fromisoformat(entry['timestamp'])
            if entry_time <= target_time:
                target_price = entry['price']
                break
        
        if target_price is None:
            return None
        
        return ((current_price - target_price) / target_price) * 100
    
    def calculate_volatility(self, ticker: str, minutes: int = None) -> float:
        """Calculate volatility over timeframe"""
        if ticker not in self.state['price_history']:
            return 0
        
        history = self.state['price_history'][ticker]
        if len(history) < 2:
            return 0
        
        # Filter by timeframe if specified
        if minutes:
            cutoff_time = datetime.now() - timedelta(minutes=minutes)
            history = [
                entry for entry in history 
                if datetime.fromisoformat(entry['timestamp']) >= cutoff_time
            ]
        
        if len(history) < 2:
            return 0
        
        prices = [entry['price'] for entry in history]
        avg_price = sum(prices) / len(prices)
        
        if avg_price == 0:
            return 0
        
        variance = sum((p - avg_price) ** 2 for p in prices) / len(prices)
        std_dev = variance ** 0.5
        return (std_dev / avg_price) * 100
    
    def check_alert_conditions(self) -> List[dict]:
        """Check all user-defined alert conditions"""
        alerts = []
        
        for condition in self.config['alert_conditions']:
            condition_alerts = self.evaluate_condition(condition)
            alerts.extend(condition_alerts)
        
        return alerts
    
    def evaluate_condition(self, condition: dict) -> List[dict]:
        """Evaluate a specific alert condition"""
        alerts = []
        coins_to_check = []
        
        # Determine which coins to check
        if condition['coins'] == ['ALL']:
            coins_to_check = list(self.config['coins'].values())
        else:
            coins_to_check = condition['coins']
        
        for ticker in coins_to_check:
            # Check cooldown
            cooldown_key = f"{condition['name']}_{ticker}"
            if self.is_in_cooldown(cooldown_key):
                continue
            
            alert = None
            
            if condition['type'] == 'price_change':
                change = self.calculate_timeframe_change(
                    ticker, condition['timeframe_minutes']
                )
                
                if change is not None:
                    if (condition['threshold'] < 0 and change <= condition['threshold']) or \
                       (condition['threshold'] > 0 and change >= condition['threshold']):
                        
                        alert = {
                            'condition': condition['name'],
                            'type': 'PRICE_CHANGE_ALERT',
                            'coin': ticker,
                            'change': change,
                            'threshold': condition['threshold'],
                            'timeframe': condition['timeframe_minutes'],
                            'priority': condition['priority'],
                            'timestamp': datetime.now().isoformat(),
                            'message': f"{ticker} {'dropped' if change < 0 else 'surged'} {abs(change):.2f}% in {condition['timeframe_minutes']} minutes"
                        }
            
            elif condition['type'] == 'volatility':
                volatility = self.calculate_volatility(
                    ticker, condition['timeframe_minutes']
                )
                
                if volatility >= condition['threshold']:
                    alert = {
                        'condition': condition['name'],
                        'type': 'VOLATILITY_ALERT',
                        'coin': ticker,
                        'volatility': volatility,
                        'threshold': condition['threshold'],
                        'timeframe': condition['timeframe_minutes'],
                        'priority': condition['priority'],
                        'timestamp': datetime.now().isoformat(),
                        'message': f"{ticker} volatility spike: {volatility:.2f}% over {condition['timeframe_minutes']} minutes"
                    }
            
            if alert:
                alerts.append(alert)
                # Set cooldown
                self.state['alert_cooldowns'][cooldown_key] = datetime.now().isoformat()
        
        return alerts
    
    def is_in_cooldown(self, cooldown_key: str) -> bool:
        """Check if alert is in cooldown period"""
        if cooldown_key not in self.state['alert_cooldowns']:
            return False
        
        last_alert = datetime.fromisoformat(self.state['alert_cooldowns'][cooldown_key])
        cooldown_period = timedelta(minutes=self.config['cooldown_minutes'])
        
        return datetime.now() - last_alert < cooldown_period
    
    def send_email_notification(self, alert: dict):
        """Send email notification"""
        try:
            email_config = self.config['notifications']['email']
            if not email_config['enabled']:
                return
            
            msg = MIMEMultipart()
            msg['From'] = email_config['sender_email']
            msg['To'] = ', '.join(email_config['recipients'])
            msg['Subject'] = f"CRYPTO ALERT: {alert['coin']} - {alert['priority']}"
            
            body = f"""
Crypto Alert Triggered!

Alert: {alert['condition']}
Coin: {alert['coin']}
Priority: {alert['priority']}
Message: {alert['message']}
Time: {alert['timestamp']}

---
Crypto Alert Agent
            """
            
            msg.attach(MIMEText(body, 'plain'))
            
            server = smtplib.SMTP(email_config['smtp_server'], email_config['smtp_port'])
            server.starttls()
            server.login(email_config['sender_email'], email_config['sender_password'])
            server.send_message(msg)
            server.quit()
            
            print(f"Email sent for {alert['coin']} alert")
            
        except Exception as e:
            print(f"Error sending email: {e}")
    
    def send_webhook_notification(self, alert: dict):
        """Send webhook notification (Slack, Discord, etc.)"""
        try:
            webhook_config = self.config['notifications']['webhook']
            if not webhook_config['enabled']:
                return
            
            payload = {
                'text': f"CRYPTO ALERT: {alert['message']}",
                'attachments': [{
                    'color': 'danger' if alert['priority'] == 'HIGH' else 'warning',
                    'fields': [
                        {'title': 'Coin', 'value': alert['coin'], 'short': True},
                        {'title': 'Priority', 'value': alert['priority'], 'short': True},
                        {'title': 'Condition', 'value': alert['condition'], 'short': False}
                    ]
                }]
            }
            
            response = requests.post(
                webhook_config['url'],
                json=payload,
                timeout=10
            )
            response.raise_for_status()
            
            print(f"Webhook sent for {alert['coin']} alert")
            
        except Exception as e:
            print(f"Error sending webhook: {e}")
    
    def send_console_notification(self, alert: dict):
        """Display alert in console"""
        priority_indicators = {'HIGH': '[CRITICAL]', 'MEDIUM': '[WARNING]', 'LOW': '[INFO]'}
        indicator = priority_indicators.get(alert['priority'], '[ALERT]')
        
        print(f"\n{'='*60}")
        print(f"{indicator} CRYPTO ALERT TRIGGERED")
        print(f"{'='*60}")
        print(f"Condition: {alert['condition']}")
        print(f"Coin: {alert['coin']}")
        print(f"Priority: {alert['priority']}")
        print(f"Message: {alert['message']}")
        print(f"Time: {alert['timestamp']}")
        print(f"{'='*60}\n")
    
    def send_notifications(self, alerts: List[dict]):
        """Send notifications through all enabled channels"""
        for alert in alerts:
            if self.config['notifications']['console']['enabled']:
                self.send_console_notification(alert)
            
            if self.config['notifications']['email']['enabled']:
                self.send_email_notification(alert)
            
            if self.config['notifications']['webhook']['enabled']:
                self.send_webhook_notification(alert)
            
            # Log alert
            self.state['alerts_sent'].append(alert)
            self.state['total_alerts'] += 1
    
    def display_status(self, current_prices: Dict[str, float]):
        """Display current market status"""
        print(f"\n{'='*60}")
        print(f"Crypto Alert Agent Status: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"Running since: {self.state['agent_start_time']}")
        print(f"Total alerts sent: {self.state['total_alerts']}")
        print(f"{'='*60}")
        
        for ticker, price in current_prices.items():
            print(f"{ticker}: ${price:,.2f}")
        
        print(f"{'='*60}")
    
    def run_agent(self):
        """Main autonomous agent loop with real-time notifications"""
        print("Enhanced Crypto Alert Agent Starting...")
        print(f"Monitoring: {', '.join(self.config['coins'].values())}")
        print(f"Alert conditions: {len(self.config['alert_conditions'])}")
        print(f"Check interval: {self.config['check_interval']} seconds")
        print("Press Ctrl+C to stop\n")
        
        try:
            while True:
                # Fetch current prices
                current_prices = self.get_current_prices()
                
                if current_prices:
                    # Update price history
                    self.update_price_history(current_prices)
                    
                    # Check alert conditions
                    alerts = self.check_alert_conditions()
                    
                    # Send notifications for any triggered alerts
                    if alerts:
                        self.send_notifications(alerts)
                    
                    # Display current status
                    self.display_status(current_prices)
                    
                    # Update state
                    self.state['last_check'] = datetime.now().isoformat()
                    self.save_state()
                
                else:
                    print("WARNING: Failed to fetch prices, retrying in next cycle...")
                
                # Wait for next check
                print(f"\nNext check in {self.config['check_interval']} seconds...")
                time.sleep(self.config['check_interval'])
                
        except KeyboardInterrupt:
            print("\n\nAgent stopped by user")
            print(f"Total alerts sent: {self.state['total_alerts']}")
            self.save_state()
            print("State saved successfully")
            
        except Exception as e:
            print(f"ERROR: {e}")
            self.save_state()


if __name__ == "__main__":
    # Create and run the enhanced alert agent
    agent = EnhancedCryptoAlertAgent()
    agent.run_agent()