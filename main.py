import yfinance as yf
import telebot
import pandas as pd
import os
from flask import Flask
from threading import Thread

TOKEN = os.environ.get("TOKEN")
bot = telebot.TeleBot(TOKEN)

PAIR_MAP = {
    "EURUSD": "EURUSD=X",
    "GBPUSD": "GBPUSD=X",
    "USDJPY": "USDJPY=X",
    "AUDUSD": "AUDUSD=X",
    "USDCAD": "USDCAD=X",
    "EURJPY": "EURJPY=X",
    "GBPJPY": "GBPJPY=X",
    "USDCHF": "USDCHF=X",
}

def signal_banao(pair_name):
    pair_name = pair_name.upper().replace("/", "").replace(" ", "")
    if pair_name not in PAIR_MAP:
        return "❌ এই পেয়ারটা নাই। লিখো: EURUSD, GBPUSD, USDJPY"
    symbol = PAIR_MAP[pair_name]
    try:
        data = yf.download(symbol, period="1d", interval="1m", progress=False)
    except:
        return "ডাটা আসছে না, ১০ সেকেন্ড পর আবার লিখো"
    if len(data) < 50:
        return "ডাটা কম, একটু পরে চেষ্টা করো"
    close = data['Close']
    price = float(close.iloc[-1])
    delta = close.diff()
    gain = delta.where(delta > 0, 0).rolling(14).mean()
    loss = -delta.where(delta < 0, 0).rolling(14).mean()
    rsi = 100 - (100 / (1 + gain / loss))
    last_rsi = float(rsi.iloc[-1])
    ema9 = float(close.ewm(span=9).mean().iloc[-1])
    ema21 = float(close.ewm(span=21).mean().iloc[-1])
    ema12 = close.ewm(span=12).mean()
    ema26 = close.ewm(span=26).mean()
    macd = ema12 - ema26
    macd_signal = macd.ewm(span=9).mean()
    macd_up = float(macd.iloc[-1]) > float(macd_signal.iloc[-1])
    macd_down = float(macd.iloc[-1]) < float(macd_signal.iloc[-1])
    support = float(close.tail(50).min())
    resistance = float(close.tail(50).max())
    up_score = 0
    down_score = 0
    karon = []
    if last_rsi < 35:
        up_score += 1
        karon.append("RSI নিচে, ঘুরে যাওয়ার চান্স")
    if last_rsi > 65:
        down_score += 1
        karon.append("RSI উপরে, পড়ে যাওয়ার চান্স")
    if price > ema21 and ema9 > ema21:
        up_score += 1
        karon.append("ট্রেন্ড উপরে")
    if price < ema21 and ema9 < ema21:
        down_score += 1
        karon.append("ট্রেন্ড নিচে")
    if macd_up: up_score += 1
    if macd_down: down_score += 1
    if abs(price - support) / price < 0.0005:
        up_score += 1
        karon.append("সাপোর্টের কাছে আছে")
    if abs(price - resistance) / price < 0.0005:
        down_score += 1
        karon.append("রেজিস্ট্যান্সের কাছে আছে")
    total = max(up_score, down_score)
    confidence = int((total / 4) * 100)
    if up_score >= 3 and up_score > down_score:
        return f"🟢 {pair_name} - UP ⬆️\n\nকনফিডেন্স: {confidence}%\nপ্রাইস: {price:.5f}\nRSI: {last_rsi:.1f}\n\nকারণ:\n- " + "\n- ".join(karon) + "\n\n⏱️ ১ মিনিটের জন্য"
    elif down_score >= 3 and down_score > up_score:
        return f"🔴 {pair_name} - DOWN ⬇️\n\nকনফিডেন্স: {confidence}%\nপ্রাইস: {price:.5f}\nRSI: {last_rsi:.1f}\n\nকারণ:\n- " + "\n- ".join(karon) + "\n\n⏱️ ১ মিনিটের জন্য"
    else:
        return f"🟡 {pair_name} - WAIT ✋\n\nকনফিডেন্স: {confidence}%\nপ্রাইস: {price:.5f}\nRSI: {last_rsi:.1f}\n\nএখন সিগন্যাল পরিষ্কার না, ট্রেড নিও না।"

@bot.message_handler(commands=['start'])
def start(message):
    bot.reply_to(message, "👋 স্বাগতম!\n\nপেয়ার লিখো, সিগন্যাল দিবো।\nযেমন: EURUSD")

@bot.message_handler(func=lambda m: True)
def reply(message):
    result = signal_banao(message.text.strip())
    bot.reply_to(message, result)

app = Flask('')
@app.route('/')
def home():
    return "Bot is Alive!"
def run():
    app.run(host='0.0.0.0', port=8080)
Thread(target=run).start()
bot.polling()
