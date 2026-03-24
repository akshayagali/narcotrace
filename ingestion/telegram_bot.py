"""
PART 1: DATA INGESTION MODULE (ENHANCED + FIXED)
Purpose: Collect messages with emoji AND text-based risk detection
Author: [Your Name]
Date: February 2026

FIXES:
- Excludes innocent emojis (pizza, food, celebration)
- Better CSV encoding for emoji display
- Shorter timestamp format for Excel
- Smarter context-aware detection
"""

import logging
import pandas as pd
from datetime import datetime
from telegram import Update
from telegram.ext import Application, MessageHandler, filters, ContextTypes, CommandHandler
import os
import re

# ============================================
# CONFIGURATION
# ============================================

def get_bot_token():
    """Load Telegram bot token from config file"""
    try:
        with open('config/bot_token.txt', 'r') as f:
            return f.read().strip()
    except FileNotFoundError:
        print("❌ Error: config/bot_token.txt not found!")
        print("📝 Create the file and paste your bot token from @BotFather")
        exit(1)

BOT_TOKEN = get_bot_token()
CSV_FILE = 'data/live_messages.csv'

# Setup logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ============================================
# RISK DETECTION PATTERNS
# ============================================

# High-risk drug-related emoji combinations
HIGH_RISK_EMOJI_PATTERNS = [
    ['🌿', '💨'],  # cannabis + smoke
    ['💊', '💊'],  # pills
    ['💊', '💉'],  # pills + injection
    ['⚪', '🎱'],  # cocaine + 8ball
    ['❄️', '🌨️'],  # snow/ice (cocaine/meth)
    ['💎', '⚡'],  # crystal meth
    ['🔌', '💰'],  # dealer plug + money
    ['🍃', '🔥'],  # weed + fire
    ['🌿', '🔥'],  # cannabis + fire
    ['⚡', '💎'],  # meth
    ['🎱', '⚪'],  # 8ball reverse
    ['💀', '🌿'],  # danger + cannabis
    ['👅', '🌿'],  # taste + cannabis
    ['🔥', '💀'],  # fire + danger
]

# Drug-related emojis
DRUG_EMOJIS = ['🌿', '🍃', '💊', '💉', '⚪', '🎱', '❄️', '🌨️', '💎', '⚡', '🔌', '💰', '🚬']

# Danger/potency indicator emojis
DANGER_EMOJIS = ['💀', '☠️', '🔥', '👅', '😈', '🤤']

# ⭐ NEW: Innocent emojis (food, celebration, positive emotions)
INNOCENT_EMOJIS = [
    # Food & Drinks
    '🍕', '🍔', '🍟', '🌮', '🍝', '🍜', '🍱', '🥗', '🍰', '🍪', 
    '☕', '🎂', '🍎', '🍊', '🍇', '🥤', '🍺', '🍻', '🍷', '🥂',
    '🍉', '🍓', '🍌', '🍒', '🥑', '🥕', '🌽', '🍞', '🧀', '🥐',
    
    # Celebration & Positive
    '🎉', '🎊', '🎈', '🎁', '🎀', '✨', '🌟', '⭐', '💯', '🔥',
    
    # Emotions (positive)
    '😊', '😃', '😄', '😁', '😆', '🤗', '🥰', '😍', '🤩', '😎',
    '👍', '👏', '🙏', '💪', '🤝', '👌', '✌️', '🤞', '🙌',
    
    # Hearts & Love
    '❤️', '💙', '💚', '💛', '🧡', '💜', '🖤', '🤍', '💕', '💖',
    
    # Activities & Hobbies
    '🏀', '⚽', '🎮', '🎵', '🎶', '🎸', '🎹', '📚', '📖', '✏️',
    '🎨', '🖌️', '📷', '📸', '🎬', '🎭', '🎪', '🎢', '🎡'
]

# ============================================
# TEXT-BASED DETECTION
# ============================================

# Drug slang terms (common street names)
DRUG_SLANG = [
    # Cannabis
    'weed', 'pot', 'grass', 'herb', 'mary jane', 'ganja', 'bud', 'dope',
    'chronic', 'loud', 'gas', 'za', 'exotic', 'tree', 'green', 'kush',
    'reefer', 'skunk', 'blunt', 'joint', 'spliff',
    
    # Cocaine
    'coke', 'blow', 'snow', 'white', 'powder', 'nose candy', 'flake',
    'crack', 'rock', 'base', 'freebase', 'yayo', 'yeyo',
    
    # Meth/Amphetamines
    'meth', 'crystal', 'ice', 'glass', 'speed', 'crank', 'tina',
    'tweak', 'chalk', 'go fast',
    
    # Heroin/Opioids
    'smack', 'junk', 'tar', 'china white', 'h', 'brown',
    'horse', 'skag', 'oxy', 'percs', 'blues', 'fent', 'fentanyl',
    
    # MDMA/Ecstasy
    'molly', 'ecstasy', 'x', 'e', 'rolls', 'beans',
    
    # Other
    'acid', 'lsd', 'shrooms', 'mushrooms', 'k', 'ketamine', 'special k',
    'spice', 'spices', 'bath salts', 'synthetic',
    
    # Pills
    'xanax', 'xans', 'bars', 'benzos', 'addies', 'adderall', 'vyvanse',
    'ritalin', 'percocet', 'vicodin', 'roxys'
]

# Selling/dealing keywords
SELLING_KEYWORDS = [
    'available', 'got', 'have', 'selling', 'sell', 'hmu', 'hit me up',
    'plug', 'connect', 'hook up', 'delivery', 'deliver', 'stock',
    'supply', 'supplier', 'dealer', 'trap', 'serve', 'serving',
    'dm me', 'text me', 'call me', 'message me', 'contact',
    'looking for', 'need', 'want', 'buy', 'cop', 'score',
    'fresh', 'new batch', 'just in', 'restocked'
]

# Quality/pricing terms
QUALITY_KEYWORDS = [
    'pure', 'quality', 'premium', 'top shelf', 'fire', 'gas', 'loud',
    'grade', 'a+', 'aaa', 'exotic', 'potent', 'strong', 'best',
    'cheap', 'good price', 'deal', 'discount', 'special',
    'bulk', 'wholesale', 'quantity'
]

# Quantity terms
QUANTITY_KEYWORDS = [
    'gram', 'g', 'oz', 'ounce', 'eighth', 'quarter', 'half',
    'pound', 'lb', 'kilo', 'ki', 'brick', 'zip', 'bag',
    'dime', 'dub', 'twenty', 'fifty', 'hundred'
]

# Medium-risk distress patterns
DISTRESS_EMOJIS = ['😢', '😭', '💔', '😞', '😔', '😪', '⚠️', '🚨']
DISTRESS_KEYWORDS = [
    'help', 'desperate', 'struggling', 'emergency', 'dangerous',
    'careful', 'overdose', 'od', 'dying', 'sick', 'withdrawal'
]

# ============================================
# HELPER FUNCTIONS
# ============================================

def extract_emojis(text):
    """Extract all emojis from text"""
    emoji_pattern = re.compile(
        "["
        "\U0001F600-\U0001F64F"  # emoticons
        "\U0001F300-\U0001F5FF"  # symbols & pictographs
        "\U0001F680-\U0001F6FF"  # transport & map symbols
        "\U0001F1E0-\U0001F1FF"  # flags
        "\U00002702-\U000027B0"
        "\U000024C2-\U0001F251"
        "]+", 
        flags=re.UNICODE
    )
    return ''.join(emoji_pattern.findall(text))

def contains_drug_slang(text):
    """Check if text contains drug slang"""
    text_lower = text.lower()
    return any(slang in text_lower for slang in DRUG_SLANG)

def contains_selling_terms(text):
    """Check if text contains selling/dealing terms"""
    text_lower = text.lower()
    return any(term in text_lower for term in SELLING_KEYWORDS)

def contains_quality_terms(text):
    """Check if text contains quality/pricing terms"""
    text_lower = text.lower()
    return any(term in text_lower for term in QUALITY_KEYWORDS)

def contains_quantity_terms(text):
    """Check if text contains quantity measurements"""
    text_lower = text.lower()
    return any(term in text_lower for term in QUANTITY_KEYWORDS)

# ============================================
# RISK DETECTION ENGINE (FIXED & IMPROVED)
# ============================================

def detect_risk_level(text):
    """
    HYBRID DETECTION: Emoji-based AND text-based risk detection
    Now excludes innocent emojis and requires context!
    Returns: 'high', 'medium', or 'low'
    """
    text_lower = text.lower()
    emojis = extract_emojis(text)
    
    # ==========================================
    # STEP 0: CHECK FOR INNOCENT CONTENT FIRST
    # ==========================================
    
    # If message only has innocent emojis AND no drug slang, it's safe
    if emojis:
        emoji_list = list(emojis)
        all_innocent = all(emoji in INNOCENT_EMOJIS for emoji in emoji_list)
        
        if all_innocent and not contains_drug_slang(text):
            # Check if it's just normal conversation
            if not contains_selling_terms(text):
                return 'low'
    
    # ==========================================
    # HIGH RISK - EMOJI PATTERNS
    # ==========================================
    
    # Check for high-risk emoji combinations
    for pattern in HIGH_RISK_EMOJI_PATTERNS:
        if all(emoji in emojis for emoji in pattern):
            return 'high'
    
    # Drug emoji + danger emoji combination (but NOT if innocent emojis present)
    drug_emojis_found = [emoji for emoji in DRUG_EMOJIS if emoji in emojis]
    danger_emojis_found = [emoji for emoji in DANGER_EMOJIS if emoji in emojis]
    
    if drug_emojis_found and danger_emojis_found:
        return 'high'
    
    # Drug emoji + selling keywords (must have BOTH)
    if drug_emojis_found and contains_selling_terms(text):
        return 'high'
    
    # ==========================================
    # HIGH RISK - TEXT-ONLY PATTERNS
    # ==========================================
    
    has_drug_slang = contains_drug_slang(text)
    has_selling = contains_selling_terms(text)
    has_quality = contains_quality_terms(text)
    has_quantity = contains_quantity_terms(text)
    
    # Drug slang + selling terms = HIGH RISK
    if has_drug_slang and has_selling:
        return 'high'
    
    # Drug slang + quality terms = HIGH RISK
    if has_drug_slang and has_quality:
        return 'high'
    
    # Drug slang + quantity terms = HIGH RISK
    if has_drug_slang and has_quantity:
        return 'high'
    
    # Calculate risk score for edge cases
    risk_score = 0
    if has_drug_slang:
        risk_score += 2
    if has_selling:
        risk_score += 1
    if has_quality:
        risk_score += 1
    if has_quantity:
        risk_score += 1
    
    if risk_score >= 3:
        return 'high'
    
    # ==========================================
    # MEDIUM RISK - DISTRESS SIGNALS
    # ==========================================
    
    # Distress emojis (but not skull/danger if already checked above)
    distress_found = [emoji for emoji in DISTRESS_EMOJIS if emoji in emojis]
    if distress_found:
        return 'medium'
    
    # Distress keywords
    if any(keyword in text_lower for keyword in DISTRESS_KEYWORDS):
        return 'medium'
    
    # Single drug reference without selling context = MEDIUM
    if has_drug_slang and not has_selling and not has_quality and not has_quantity:
        return 'medium'
    
    # ==========================================
    # LOW RISK - DEFAULT
    # ==========================================
    
    return 'low'

# ============================================
# CSV INITIALIZATION
# ============================================

def initialize_csv():
    """Create CSV file with headers if it doesn't exist"""
    os.makedirs('data', exist_ok=True)
    
    if not os.path.exists(CSV_FILE):
        df = pd.DataFrame(columns=['timestamp', 'message_text', 'user_id', 'username', 'risk_label'])
        # UTF-8 with BOM for Excel emoji compatibility
        df.to_csv(CSV_FILE, index=False, encoding='utf-8-sig')
        logger.info(f"✅ Created new CSV file: {CSV_FILE}")
    else:
        logger.info(f"📂 Using existing CSV file: {CSV_FILE}")

# ============================================
# MESSAGE HANDLER
# ============================================

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Save incoming messages to CSV with risk detection"""
    
    message_text = update.message.text
    
    # ⭐ FIXED: Shorter timestamp format (Excel-friendly)
    timestamp = datetime.now().strftime('%m/%d/%Y %I:%M %p')
    
    user_id = update.message.from_user.id
    
    # Better username detection
    if update.message.from_user.username:
        username = update.message.from_user.username
    else:
        first_name = update.message.from_user.first_name or ""
        last_name = update.message.from_user.last_name or ""
        full_name = f"{first_name} {last_name}".strip()
        username = full_name if full_name else f"user{user_id}"
    
    # Detect risk level
    risk_label = detect_risk_level(message_text)
    
    new_data = {
        'timestamp': timestamp,
        'message_text': message_text,
        'user_id': user_id,
        'username': username,
        'risk_label': risk_label
    }
    
    try:
        df = pd.read_csv(CSV_FILE, encoding='utf-8-sig')
        df = pd.concat([df, pd.DataFrame([new_data])], ignore_index=True)
        
        # ⭐ FIXED: UTF-8 with BOM for proper emoji display in Excel
        df.to_csv(CSV_FILE, index=False, encoding='utf-8-sig')
        
        # Log with risk indicator
        risk_emoji = "🔴" if risk_label == "high" else "🟡" if risk_label == "medium" else "🟢"
        logger.info(f"{risk_emoji} [{risk_label.upper()}] {username}: {message_text[:40]}...")
        
    except Exception as e:
        logger.error(f"❌ Error: {e}")

# ============================================
# START COMMAND
# ============================================

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Welcome message"""
    await update.message.reply_text(
        "🤖 NarcoTrace Bot Active (v2.0)\n\n"
        "✅ Smart Detection System:\n"
        "   • Emoji pattern recognition\n"
        "   • Text-based drug slang detection\n"
        "   • Context-aware analysis\n"
        "   • Excludes innocent content\n\n"
        "Risk Levels:\n"
        "🔴 HIGH - Drug-related activity\n"
        "🟡 MEDIUM - Distress/suspicion\n"
        "🟢 LOW - Normal conversation"
    )

# ============================================
# MAIN FUNCTION
# ============================================

def main():
    """Start the bot"""
    
    print("🚀 Starting NarcoTrace Bot v2.0 (Smart Detection)...")
    print("🎯 Features:")
    print("   ✅ Emoji pattern detection")
    print("   ✅ Drug slang recognition")
    print("   ✅ Selling term detection")
    print("   ✅ Context-aware analysis")
    print("   ✅ Innocent content filtering")
    print("   ✅ Excel-friendly CSV format\n")
    
    initialize_csv()
    
    app = Application.builder().token(BOT_TOKEN).build()
    
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    print("✅ Bot is running!")
    print(f"📊 Saving to: {CSV_FILE}")
    print("💡 Add bot to a Telegram group and send messages")
    print("⏹️  Press Ctrl+C to stop\n")
    
    app.run_polling(allowed_updates=Update.ALL_TYPES)

# ============================================
# RUN THE BOT
# ============================================

if __name__ == '__main__':
    main()

    