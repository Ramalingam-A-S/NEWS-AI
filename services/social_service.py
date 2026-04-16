import os
import logging
import requests
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger("newsbot_social")

# Pull Telegram tokens from environment placeholders
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "YOUR_TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "YOUR_TELEGRAM_CHAT_ID")

def post_to_telegram(image_path: str, caption: str) -> bool:
    """Disperse the rendered asset straight into the designated Telegram Channel/Group."""
    if TELEGRAM_BOT_TOKEN == "YOUR_TELEGRAM_BOT_TOKEN":
        logger.warning("Telegram Bot Token is a placeholder. Skipping Telegram API post.")
        return False
        
    if not os.path.exists(image_path):
        logger.error(f"Cannot post to Telegram: Image not found at {image_path}")
        return False
        
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendPhoto"
        
        with open(image_path, "rb") as photo:
            files = {"photo": photo}
            data = {
                "chat_id": TELEGRAM_CHAT_ID,
                "caption": caption
            }
            res = requests.post(url, files=files, data=data, timeout=15)
            res.raise_for_status()
            
        logger.info(f"Successfully posted to Telegram broadcast: {caption[:30]}...")
        return True
        
    except Exception as e:
        logger.error(f"Failed to push graphic to Telegram API: {e}")
        return False
