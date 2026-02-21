"""Orders handler"""
from telegram import Update
from telegram.ext import ContextTypes
import database as db
from utils.keyboards import orders_inline_keyboard

async def orders_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /orders command or 'Đơn hàng' button"""
    user = update.effective_user
    orders = db.get_user_orders(user.id)
    
    if not orders:
        message = """📦 <b>Danh sách đơn hàng</b>

Bạn chưa có đơn hàng nào đã hoàn thành.
Hãy mua sản phẩm và thanh toán để tạo đơn hàng đầu tiên!

👉 /products - Xem sản phẩm"""
        await update.message.reply_text(message, parse_mode='HTML')
        return
    
    # Count by status
    completed = sum(1 for o in orders if o['status'] == 'completed')
    pending = sum(1 for o in orders if o['status'] == 'pending')
    
    message = f"""📦 <b>Danh sách đơn hàng</b>

Tổng: {len(orders)} đơn hàng
✅ Hoàn thành: {completed}
⏳ Đang xử lý: {pending}

👇 Chọn đơn hàng để xem chi tiết:"""
    
    await update.message.reply_text(
        message,
        parse_mode='HTML',
        reply_markup=orders_inline_keyboard(orders)
    )

async def orders_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle orders inline button callbacks"""
    query = update.callback_query
    await query.answer()
    
    data = query.data
    user = update.effective_user
    
    if data == "close_orders":
        await query.delete_message()
    
    elif data.startswith("order_"):
        order_id = int(data.split("_")[1])
        
        # Get order details
        orders = db.get_user_orders(user.id)
        order = next((o for o in orders if o['id'] == order_id), None)
        
        if not order:
            await query.edit_message_text("❌ Đơn hàng không tồn tại.")
            return
        
        status_text = {
            'pending': '⏳ Đang xử lý',
            'completed': '✅ Hoàn thành',
            'cancelled': '❌ Đã hủy'
        }.get(order['status'], order['status'])
        
        message = f"""📦 <b>Chi tiết đơn hàng #{order['id']}</b>

🛍️ <b>Sản phẩm:</b> {order['product_name']}
💰 <b>Giá:</b> {order['total_price']:,.0f}đ
📊 <b>Trạng thái:</b> {status_text}
📅 <b>Ngày tạo:</b> {order['created_at']}"""

        if order['item_data'] and order['status'] == 'completed':
            message += f"""

📋 <b>Thông tin sản phẩm:</b>
<code>{order['item_data']}</code>"""
        
        if order['completed_at']:
            message += f"\n✅ <b>Hoàn thành lúc:</b> {order['completed_at']}"
        
        message += "\n\n👈 /orders - Quay lại danh sách"
        
        await query.edit_message_text(message, parse_mode='HTML')
