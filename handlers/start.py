"""Start command handler"""
from telegram import Update
from telegram.ext import ContextTypes
import database as db
from utils.keyboards import main_menu_keyboard
from config import BOT_NAME, SUPPORT_USERNAME

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command"""
    user = update.effective_user
    
    # Create or get user from database
    db.create_user(
        telegram_id=user.id,
        username=user.username,
        first_name=user.first_name,
        last_name=user.last_name
    )
    
    # Get user balance
    balance = db.get_user_balance(user.id)
    
    welcome_message = f"""👋 Chào mừng <b>{user.first_name}</b> đến với {BOT_NAME}!

Mua sản phẩm/dịch vụ số, thanh toán nhanh, giao hàng tự động.
Mỗi ngày bạn có thể chơi game trúng thưởng 1 lần, hãy ghé thăm bot hàng ngày để chơi game nhé!

💰 <b>Số dư:</b> {balance:,.0f}đ

<b>Lệnh nhanh:</b>
• /products - Sản phẩm
• /orders - Đơn hàng của bạn
• /minigame - Chơi game trúng thưởng
• /support - Liên hệ hỗ trợ
• /deposit - Nạp tiền
• /balance - Xem số dư

🌟 Nhóm cộng tác viên và hỗ trợ: {SUPPORT_USERNAME}"""

    await update.message.reply_text(
        welcome_message,
        parse_mode='HTML',
        reply_markup=main_menu_keyboard()
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /help command"""
    help_text = f"""📚 <b>Hướng dẫn sử dụng {BOT_NAME}</b>

<b>🛍️ Sản phẩm</b>
Xem danh sách sản phẩm đang bán, nhấn vào sản phẩm để mua.

<b>📦 Đơn hàng</b>
Xem lịch sử đơn hàng và trạng thái.

<b>🎲 Chơi game</b>
Tung 3 xúc xắc, nếu trúng tổ hợp đặc biệt sẽ nhận sản phẩm miễn phí.
Mỗi ngày chỉ được chơi 1 lần.

<b>💳 Nạp tiền</b>
Nạp tiền vào tài khoản qua chuyển khoản ngân hàng.
Hệ thống sẽ tự động cộng tiền sau khi xác nhận.

<b>💬 Hỗ trợ</b>
Liên hệ {SUPPORT_USERNAME} nếu cần hỗ trợ.

<b>Các lệnh:</b>
/start - Bắt đầu
/products - Xem sản phẩm
/orders - Đơn hàng của bạn
/minigame - Chơi game
/deposit - Nạp tiền
/balance - Xem số dư
/support - Hỗ trợ"""

    await update.message.reply_text(help_text, parse_mode='HTML')
