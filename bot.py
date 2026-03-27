import telebot
import MetaTrader5 as mt5
import pandas as pd
import time
import threading
from datetime import datetime

# Telegram bot token from BotFather
API_TOKEN = "YOUR_TELEGRAM_BOT_TOKEN"
CHANNEL_ID = "@YourChannelName"  # Replace with your channel username
bot = telebot.TeleBot(API_TOKEN)

# MT5 login details (demo first, then real)
mt5.initialize(login=YOUR_MT5_LOGIN, password="YOUR_MT5_PASSWORD", server="YOUR_BROKER_SERVER")

# Unlock system
unlocked_users = set()
SECRET_CODE = "131191"

@bot.message_handler(commands=['start'])
def welcome(message):
    bot.reply_to(message, "Welcome to S-Y-C TRADING BOT\nGet code from admin to unlock all features @cruxifeed_codm")

@bot.message_handler(commands=['unlock'])
def unlock(message):
    code = message.text.split(" ")[1] if len(message.text.split()) > 1 else ""
    if code == SECRET_CODE:
        unlocked_users.add(message.chat.id)
        bot.reply_to(message, "✅ Successfully unlocked all features!")
    else:
        bot.reply_to(message, "❌ Permission denied. Code invalid.")

def within_session():
    now = datetime.now().hour
    return (8 <= now <= 11) or (18 <= now <= 21)

def candlestick_confirmation(df):
    last = df.iloc[-1]
    prev = df.iloc[-2]
    if last['close'] > last['open'] and prev['close'] < prev['open'] and last['close'] > prev['open']:
        return "Bullish Engulfing"
    elif last['close'] < last['open'] and prev['close'] > prev['open'] and last['close'] < prev['open']:
        return "Bearish Engulfing"
    return None

def get_signal():
    rates = mt5.copy_rates_from_pos("EURUSD", mt5.TIMEFRAME_H1, 0, 200)
    df = pd.DataFrame(rates)
    df['MA50'] = df['close'].rolling(50).mean()
    df['MA200'] = df['close'].rolling(200).mean()
    trend = "Bullish" if df['MA50'].iloc[-1] > df['MA200'].iloc[-1] else "Bearish"

    pattern = candlestick_confirmation(df)
    if not pattern:
        return None

    # Entry slightly offset from current price to give time to execute
    entry = df['close'].iloc[-1] + (0.0023 if trend == "Bullish" else -0.0023)
    current = df['close'].iloc[-1]
    sl = entry - 0.0030 if trend == "Bullish" else entry + 0.0030
    tp = entry + 0.0060 if trend == "Bullish" else entry - 0.0060

    return f"""
📊 Forex Signal Alert
Pair: EUR/USD
Action: {trend.upper()}
Entry: {entry:.4f}
Current Price: {current:.4f}
Stop-Loss: {sl:.4f}
Take-Profit: {tp:.4f}
Reason: {pattern} + {trend} trend
Risk: 1% of account
⏰ {'Morning' if 8 <= datetime.now().hour <= 11 else 'Evening'} Session Signal
"""

def auto_signal_loop():
    while True:
        if within_session():
            signal = get_signal()
            if signal:
                bot.send_message(CHANNEL_ID, signal)
        time.sleep(900)  # check every 15 minutes

# Run auto loop in background
threading.Thread(target=auto_signal_loop, daemon=True).start()

bot.polling()