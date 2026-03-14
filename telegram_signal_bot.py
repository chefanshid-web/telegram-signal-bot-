
import requests
import json
import time
import os
from datetime import datetime
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

# --- Configuration ---
TELEGRAM_BOT_TOKEN = "8687095575:AAFYZfnrtnCnu1iTxgbfRSsAaUftfzRqFiE"
TELEGRAM_CHANNEL_ID = "-1003894864429"
COINGECKO_API_KEY = "CG-DhyJtbaUY5LhHMN9796QtoVF"

# --- CoinGecko API Endpoints ---
COINGECKO_BASE_URL = "https://api.coingecko.com/api/v3"
COINS_MARKETS_URL = f"{COINGECKO_BASE_URL}/coins/markets"

# --- Function to fetch market data from CoinGecko ---
def get_market_data(vs_currency="usd", ids=None, price_change_percentage="24h"):
    params = {
        "vs_currency": vs_currency,
        "price_change_percentage": price_change_percentage,
        "per_page": 250,
        "page": 1
    }
    if ids:
        params["ids"] = ",".join(ids)
    
    headers = {
        "x-cg-demo-api-key": COINGECKO_API_KEY
    }

    try:
        response = requests.get(COINS_MARKETS_URL, params=params, headers=headers)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"Error fetching market data: {e}")
        return None

# --- Function to send message to Telegram ---
async def send_telegram_message(context: ContextTypes.DEFAULT_TYPE, chat_id: int, message: str):
    try:
        await context.bot.send_message(chat_id=chat_id, text=message, parse_mode="Markdown")
        print("Message sent to Telegram successfully!")
    except Exception as e:
        print(f"Error sending message to Telegram: {e}")

# --- Main logic to process signals ---
async def process_signals(context: ContextTypes.DEFAULT_TYPE, chat_id: int, signal_content_file: str):
    await send_telegram_message(context, chat_id, "🔍 Scanning market for setups... This might take a moment.")

    if not os.path.exists(signal_content_file):
        await send_telegram_message(context, chat_id, f"❌ Error: Rules file '{signal_content_file}' not found. Please make sure it's on your Desktop.")
        return

    with open(signal_content_file, "r") as f:
        signal_rules = f.read()

    # Extract coin universe from the signal rules
    coin_universe_start = signal_rules.find("COIN UNIVERSE TO SCAN (Top Liquid Coins Only):")
    coin_universe_end = signal_rules.find("MANDATORY SCREENING CRITERIA - ALL MUST BE MET:")
    coin_universe_str = signal_rules[coin_universe_start:coin_universe_end].split("\n")[1].strip()
    coin_symbols = [coin.strip().lower() for coin in coin_universe_str.split(",")]
    
    # Map common symbols to CoinGecko IDs
    coin_id_map = {
        "btc": "bitcoin", "eth": "ethereum", "sol": "solana", "avax": "avalanche-2",
        "link": "chainlink", "matic": "matic-network", "arb": "arbitrum", "op": "optimism",
        "uni": "uniswap", "aave": "aave", "comp": "compound-governance-token", "mkr": "maker",
        "ldo": "lido-dao", "rndr": "render-token", "near": "near", "apt": "aptos",
        "sui": "sui", "sei": "sei-network", "pyth": "pyth-network", "jto": "jito",
        "jup": "jupiter", "tia": "celestia", "dym": "dymension", "strk": "starknet",
        "zk": "zkswap", "inj": "injective-protocol", "gmx": "gmx", "snx": "synthetix",
        "crv": "curve-dao-token", "cvx": "convex-finance", "lunc": "terra-luna", "ftm": "fantom",
        "sand": "the-sandbox", "mana": "decentraland", "axs": "axie-infinity", "gala": "gala",
        "enj": "enjin-coin", "chz": "chiliz", "xrp": "ripple", "doge": "dogecoin",
        "shib": "shiba-inu", "trx": "tron", "ada": "cardano", "dot": "polkadot",
        "ltc": "litecoin", "bch": "bitcoin-cash", "xlm": "stellar", "etc": "ethereum-classic",
        "vet": "vechain", "fil": "filecoin", "eos": "eos", "xtz": "tezos",
        "algo": "algorand", "zil": "zilliqa"
    }
    ids_to_fetch = [coin_id_map.get(s, s) for s in coin_symbols]

    market_data = get_market_data(ids=ids_to_fetch)

    if not market_data:
        await send_telegram_message(context, chat_id, "❌ Could not fetch market data. Please check your internet connection.")
        return

    found_setups = []
    for coin in market_data:
        # Implementing simplified volume and price change criteria
        if coin.get("total_volume", 0) > 50000000: # > $50M USD
            price_change = coin.get("price_change_percentage_24h", 0)
            if abs(price_change) > 2.0: # > 2% change
                alert_message = f"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🎯 SETUP ALERT: {coin["name"]} ({coin["symbol"].upper()})
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Market Data:
• Current Price: ${coin["current_price"]:,.2f}
• 24h Volume: ${coin["total_volume"]:,.2f}
• 24h Change: {price_change:.2f}%

Setup Classification:
• Type: Volume & Momentum Play
• Direction: {"LONG" if price_change > 0 else "SHORT"}
• Confidence: MEDIUM (Based on CoinGecko Data)

Technical Context:
• Source: CoinGecko API (Using your API Key)
• Status: High Volume Detected ✅

⚠️ ALERT EXPIRY: This setup is for demonstration purposes only.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""
                found_setups.append(alert_message)
    
    if found_setups:
        for setup in found_setups:
            await send_telegram_message(context, chat_id, setup)
            time.sleep(1)
    else:
        await send_telegram_message(context, chat_id, "ℹ️ No valid setups found based on current market data.")

# --- Telegram Bot Commands ---
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text("👋 Hello! I am your crypto scanner bot. Send /scan to get the latest trading setups.")

async def scan_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    # Look for the rules file in the same folder as the script
    script_dir = os.path.dirname(os.path.abspath(__file__))
    rules_path = os.path.join(script_dir, "Pasted_content.txt")
    await process_signals(context, chat_id, rules_path)

# --- Main Bot Application ---
def main() -> None:
    application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()

    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("scan", scan_command))

    print("Bot started. Listening for commands...")
    application.run_polling()

if __name__ == "__main__":
    main()
