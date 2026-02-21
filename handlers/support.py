"""Support handler"""
from telegram import Update
from telegram.ext import ContextTypes
from config import SUPPORT_USERNAME, BOT_NAME

async def support_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /support command or 'Hỗ trợ' button"""
    message = f"""💬 <b>HỖ TRỢ KHÁCH HÀNG</b>

Nếu bạn gặp vấn đề hoặc cần hỗ trợ, vui lòng liên hệ:

👤 <b>Admin:</b> {SUPPORT_USERNAME}

📝 <b>Lưu ý khi liên hệ:</b>
• Cung cấp ID đơn hàng (nếu có)
• Mô tả chi tiết vấn đề gặp phải
• Gửi ảnh/video nếu cần thiết

⏰ <b>Thời gian phản hồi:</b>
Thường trong vòng 1-2 giờ trong giờ hành chính.

🌟 Cảm ơn bạn đã sử dụng {BOT_NAME}!"""

    await update.message.reply_text(message, parse_mode='HTML')
