"""Deposit handler - Handle deposits and balance"""
from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler
import database as db
from utils.keyboards import balance_keyboard, deposit_amounts_keyboard, deposit_keyboard
from utils.vietqr import get_payment_info
from config import ADMIN_ID

# Conversation states
WAITING_CUSTOM_AMOUNT = 1

async def balance_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /balance command"""
    user = update.effective_user
    balance = db.get_user_balance(user.id)
    
    message = f"""💰 <b>SỐ DƯ TÀI KHOẢN</b>

👤 <b>User:</b> {user.first_name}
💵 <b>Số dư:</b> {balance:,.0f}đ

👇 Nhấn nút bên dưới để nạp tiền:"""
    
    await update.message.reply_text(
        message,
        parse_mode='HTML',
        reply_markup=balance_keyboard()
    )

async def deposit_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /deposit command"""
    message = """💳 <b>NẠP TIỀN VÀO TÀI KHOẢN</b>

Chọn số tiền bạn muốn nạp:"""
    
    await update.message.reply_text(
        message,
        parse_mode='HTML',
        reply_markup=deposit_amounts_keyboard()
    )

async def deposit_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle deposit inline button callbacks"""
    query = update.callback_query
    await query.answer()
    
    data = query.data
    user = update.effective_user
    
    if data == "show_deposit":
        message = """💳 <b>NẠP TIỀN VÀO TÀI KHOẢN</b>

Chọn số tiền bạn muốn nạp:"""
        await query.edit_message_text(
            message,
            parse_mode='HTML',
            reply_markup=deposit_amounts_keyboard()
        )
    
    elif data == "close_balance" or data == "cancel_deposit":
        await query.delete_message()
    
    elif data.startswith("deposit_") and data != "deposit_custom":
        # Get amount from callback data
        amount = int(data.split("_")[1])
        await show_payment_qr(query, user, amount)
    
    elif data == "deposit_custom":
        await query.edit_message_text(
            "💰 Vui lòng nhập số tiền bạn muốn nạp (VND):\n\nVí dụ: 50000",
            parse_mode='HTML'
        )
        context.user_data['waiting_deposit_amount'] = True
        context.user_data['deposit_message_id'] = query.message.message_id
    
    elif data.startswith("check_deposit_"):
        amount = int(data.split("_")[2])
        await query.answer("✅ Hệ thống đang kiểm tra giao dịch...", show_alert=True)
        
        # The actual checking is done by the payment monitor
        await query.edit_message_text(
            f"""⏳ <b>ĐANG XỬ LÝ</b>

Hệ thống đang kiểm tra giao dịch của bạn.
Số tiền: {amount:,.0f}đ

✅ Nếu giao dịch thành công, số dư sẽ được cộng tự động trong vài phút.

⚠️ Lưu ý: Vui lòng chuyển khoản đúng NỘI DUNG để hệ thống tự động xác nhận.""",
            parse_mode='HTML'
        )

async def show_payment_qr(query, user, amount):
    """Show payment QR code"""
    payment_info = get_payment_info(amount, user.id)
    
    message = f"""💳 <b>THÔNG TIN CHUYỂN KHOẢN</b>

🏦 <b>Ngân hàng:</b> {payment_info['bank_name']}
💳 <b>Số tài khoản:</b> <code>{payment_info['account_number']}</code>
👤 <b>Chủ tài khoản:</b> {payment_info['account_name']}
💰 <b>Số tiền:</b> <code>{amount:,.0f}</code> VND
📝 <b>Nội dung:</b> <code>{payment_info['content']}</code>

⚠️ <b>LƯU Ý QUAN TRỌNG:</b>
• Chuyển khoản ĐÚNG số tiền và nội dung
• Nội dung phải là: <code>{payment_info['content']}</code>
• Hệ thống sẽ TỰ ĐỘNG cộng tiền sau vài phút

📱 Quét mã QR bên dưới để chuyển khoản nhanh:"""

    # Send QR code image
    await query.message.reply_photo(
        photo=payment_info['qr_url'],
        caption=message,
        parse_mode='HTML',
        reply_markup=deposit_keyboard(amount, user.id)
    )
    
    await query.delete_message()

async def handle_custom_amount(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle custom deposit amount input"""
    if not context.user_data.get('waiting_deposit_amount'):
        return
    
    user = update.effective_user
    text = update.message.text.strip()
    
    try:
        amount = int(text.replace(',', '').replace('.', ''))
        
        if amount < 10000:
            await update.message.reply_text("❌ Số tiền tối thiểu là 10,000đ")
            return
        
        if amount > 10000000:
            await update.message.reply_text("❌ Số tiền tối đa là 10,000,000đ")
            return
        
        context.user_data['waiting_deposit_amount'] = False
        
        # Show payment QR
        payment_info = get_payment_info(amount, user.id)
        
        message = f"""💳 <b>THÔNG TIN CHUYỂN KHOẢN</b>

🏦 <b>Ngân hàng:</b> {payment_info['bank_name']}
💳 <b>Số tài khoản:</b> <code>{payment_info['account_number']}</code>
👤 <b>Chủ tài khoản:</b> {payment_info['account_name']}
💰 <b>Số tiền:</b> <code>{amount:,.0f}</code> VND
📝 <b>Nội dung:</b> <code>{payment_info['content']}</code>

⚠️ <b>LƯU Ý QUAN TRỌNG:</b>
• Chuyển khoản ĐÚNG số tiền và nội dung
• Nội dung phải là: <code>{payment_info['content']}</code>
• Hệ thống sẽ TỰ ĐỘNG cộng tiền sau vài phút

📱 Quét mã QR bên dưới để chuyển khoản nhanh:"""

        await update.message.reply_photo(
            photo=payment_info['qr_url'],
            caption=message,
            parse_mode='HTML',
            reply_markup=deposit_keyboard(amount, user.id)
        )
        
    except ValueError:
        await update.message.reply_text("❌ Vui lòng nhập số tiền hợp lệ (VD: 50000)")
