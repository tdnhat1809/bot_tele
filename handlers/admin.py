"""Admin handler - Bot admin functions"""
from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler
import database as db
from utils.keyboards import admin_keyboard
from config import ADMIN_ID

# States
BROADCAST_MESSAGE = 1
ADD_PRODUCT_NAME = 2
ADD_PRODUCT_DESC = 3
ADD_PRODUCT_PRICE = 4
ADD_PRODUCT_ITEMS = 5

def is_admin(user_id):
    """Check if user is admin"""
    return user_id == ADMIN_ID

async def admin_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /admin command"""
    user = update.effective_user
    
    if not is_admin(user.id):
        await update.message.reply_text("❌ Bạn không có quyền truy cập.")
        return
    
    # Get stats
    users = db.get_all_users()
    products = db.get_products(active_only=False)
    orders = db.get_all_orders()
    
    total_revenue = sum(o['total_price'] for o in orders if o['status'] == 'completed')
    
    message = f"""👑 <b>ADMIN PANEL</b>

📊 <b>Thống kê:</b>
• 👥 Tổng users: {len(users)}
• 🛍️ Tổng sản phẩm: {len(products)}
• 📦 Tổng đơn hàng: {len(orders)}
• 💰 Doanh thu: {total_revenue:,.0f}đ

👇 Chọn chức năng:"""
    
    await update.message.reply_text(
        message,
        parse_mode='HTML',
        reply_markup=admin_keyboard()
    )

async def admin_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle admin inline button callbacks"""
    query = update.callback_query
    user = update.effective_user
    
    if not is_admin(user.id):
        await query.answer("❌ Không có quyền", show_alert=True)
        return
    
    await query.answer()
    data = query.data
    
    if data == "admin_stats":
        users = db.get_all_users()
        products = db.get_products(active_only=False)
        orders = db.get_all_orders()
        
        total_revenue = sum(o['total_price'] for o in orders if o['status'] == 'completed')
        today_orders = sum(1 for o in orders if o['created_at'] and 'today' in str(o['created_at']))
        
        message = f"""📊 <b>THỐNG KÊ CHI TIẾT</b>

<b>👥 Users:</b>
• Tổng: {len(users)}
• Hôm nay: {sum(1 for u in users if u.get('joined_at') and 'today' in str(u.get('joined_at', '')))}

<b>🛍️ Sản phẩm:</b>
• Tổng: {len(products)}
• Đang bán: {sum(1 for p in products if p.get('is_active'))}

<b>📦 Đơn hàng:</b>
• Tổng: {len(orders)}
• Hoàn thành: {sum(1 for o in orders if o['status'] == 'completed')}
• Đang xử lý: {sum(1 for o in orders if o['status'] == 'pending')}

<b>💰 Doanh thu:</b>
• Tổng: {total_revenue:,.0f}đ"""
        
        await query.edit_message_text(message, parse_mode='HTML', reply_markup=admin_keyboard())
    
    elif data == "admin_users":
        users = db.get_all_users()[:20]  # Limit to 20
        
        message = f"👥 <b>DANH SÁCH USERS</b> (20 gần nhất)\n\n"
        
        for i, user in enumerate(users, 1):
            username = f"@{user['username']}" if user.get('username') else "N/A"
            message += f"{i}. {user['first_name']} ({username})\n"
            message += f"   💰 {user['balance']:,.0f}đ | ID: {user['telegram_id']}\n\n"
        
        await query.edit_message_text(message, parse_mode='HTML', reply_markup=admin_keyboard())
    
    elif data == "admin_products":
        products = db.get_products(active_only=False)
        
        message = f"🛍️ <b>DANH SÁCH SẢN PHẨM</b>\n\n"
        
        for p in products:
            status = "✅" if p.get('is_active') else "❌"
            stock = p.get('available_stock', 0)
            message += f"{status} <b>{p['name']}</b>\n"
            message += f"   💰 {p['price']:,.0f}đ | 📦 {stock} còn\n\n"
        
        message += "\n📝 Để thêm sản phẩm: /addproduct"
        
        await query.edit_message_text(message, parse_mode='HTML', reply_markup=admin_keyboard())
    
    elif data == "admin_orders":
        orders = db.get_all_orders()[:10]  # Limit to 10
        
        message = f"📦 <b>ĐƠN HÀNG GẦN NHẤT</b>\n\n"
        
        for o in orders:
            status_emoji = "✅" if o['status'] == 'completed' else "⏳"
            username = f"@{o['username']}" if o.get('username') else o.get('first_name', 'N/A')
            message += f"{status_emoji} <b>#{o['id']}</b> - {o['product_name']}\n"
            message += f"   👤 {username} | 💰 {o['total_price']:,.0f}đ\n\n"
        
        await query.edit_message_text(message, parse_mode='HTML', reply_markup=admin_keyboard())
    
    elif data == "admin_broadcast":
        await query.edit_message_text(
            "📢 <b>BROADCAST MESSAGE</b>\n\nGửi tin nhắn đến tất cả users.\n\n"
            "Nhập nội dung tin nhắn:",
            parse_mode='HTML'
        )
        context.user_data['waiting_broadcast'] = True
    
    elif data == "admin_giveaway":
        products = db.get_products(active_only=True)
        products_with_stock = [p for p in products if p.get('available_stock', 0) > 0]
        
        if not products_with_stock:
            await query.edit_message_text(
                "❌ Không có sản phẩm nào còn hàng để giveaway.",
                reply_markup=admin_keyboard()
            )
            return
        
        message = "🎁 <b>GIVEAWAY</b>\n\nChọn sản phẩm để giveaway:\n\n"
        for p in products_with_stock:
            message += f"• /giveaway_{p['id']} - {p['name']} (còn {p.get('available_stock', 0)})\n"
        
        await query.edit_message_text(message, parse_mode='HTML', reply_markup=admin_keyboard())

async def handle_broadcast_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle broadcast message input"""
    if not context.user_data.get('waiting_broadcast'):
        return
    
    user = update.effective_user
    if not is_admin(user.id):
        return
    
    context.user_data['waiting_broadcast'] = False
    
    message_text = update.message.text
    users = db.get_all_users()
    
    success_count = 0
    fail_count = 0
    
    status_msg = await update.message.reply_text(
        f"📢 Đang gửi tin nhắn đến {len(users)} users..."
    )
    
    for u in users:
        try:
            await context.bot.send_message(
                chat_id=u['telegram_id'],
                text=f"📢 <b>THÔNG BÁO TỪ ADMIN</b>\n\n{message_text}",
                parse_mode='HTML'
            )
            success_count += 1
        except Exception as e:
            fail_count += 1
    
    await status_msg.edit_text(
        f"✅ <b>BROADCAST HOÀN TẤT</b>\n\n"
        f"• Thành công: {success_count}\n"
        f"• Thất bại: {fail_count}",
        parse_mode='HTML'
    )

async def addproduct_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /addproduct command"""
    user = update.effective_user
    
    if not is_admin(user.id):
        await update.message.reply_text("❌ Bạn không có quyền.")
        return
    
    await update.message.reply_text(
        "🛍️ <b>THÊM SẢN PHẨM MỚI</b>\n\n"
        "Bước 1/4: Nhập <b>tên sản phẩm</b>:",
        parse_mode='HTML'
    )
    context.user_data['adding_product'] = {'step': 'name'}

async def handle_addproduct_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle add product input"""
    if not context.user_data.get('adding_product'):
        return
    
    user = update.effective_user
    if not is_admin(user.id):
        return
    
    product_data = context.user_data['adding_product']
    text = update.message.text.strip()
    
    if product_data['step'] == 'name':
        product_data['name'] = text
        product_data['step'] = 'description'
        await update.message.reply_text(
            "Bước 2/4: Nhập <b>mô tả sản phẩm</b>:",
            parse_mode='HTML'
        )
    
    elif product_data['step'] == 'description':
        product_data['description'] = text
        product_data['step'] = 'price'
        await update.message.reply_text(
            "Bước 3/4: Nhập <b>giá sản phẩm</b> (VND):",
            parse_mode='HTML'
        )
    
    elif product_data['step'] == 'price':
        try:
            price = int(text.replace(',', '').replace('.', ''))
            product_data['price'] = price
            product_data['step'] = 'items'
            await update.message.reply_text(
                "Bước 4/4: Nhập <b>các mã/code sản phẩm</b>\n"
                "(mỗi dòng 1 mã, nhập 'done' khi xong):",
                parse_mode='HTML'
            )
            product_data['items'] = []
        except ValueError:
            await update.message.reply_text("❌ Vui lòng nhập số hợp lệ.")
    
    elif product_data['step'] == 'items':
        if text.lower() == 'done':
            # Create product
            product_id = db.create_product(
                name=product_data['name'],
                description=product_data['description'],
                price=product_data['price']
            )
            
            # Add items
            for item in product_data['items']:
                db.add_product_item(product_id, item)
            
            context.user_data['adding_product'] = None
            
            await update.message.reply_text(
                f"✅ <b>ĐÃ THÊM SẢN PHẨM</b>\n\n"
                f"• Tên: {product_data['name']}\n"
                f"• Giá: {product_data['price']:,.0f}đ\n"
                f"• Số lượng: {len(product_data['items'])} mã",
                parse_mode='HTML'
            )
        else:
            product_data['items'].append(text)
            await update.message.reply_text(
                f"✓ Đã thêm mã #{len(product_data['items'])}. "
                f"Tiếp tục nhập hoặc 'done' để hoàn tất."
            )

async def giveaway_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /giveaway_ID command"""
    user = update.effective_user
    
    if not is_admin(user.id):
        return
    
    text = update.message.text
    if not text.startswith('/giveaway_'):
        return
    
    try:
        product_id = int(text.split('_')[1])
    except:
        await update.message.reply_text("❌ ID sản phẩm không hợp lệ")
        return
    
    product = db.get_product(product_id)
    if not product or product.get('available_stock', 0) <= 0:
        await update.message.reply_text("❌ Sản phẩm không tồn tại hoặc hết hàng")
        return
    
    # Get all users
    users = db.get_all_users()
    
    if not users:
        await update.message.reply_text("❌ Chưa có user nào")
        return
    
    # Random winner
    import random
    winner = random.choice(users)
    
    # Get item
    item = db.get_available_product_item(product_id)
    if not item:
        await update.message.reply_text("❌ Hết hàng")
        return
    
    # Mark sold
    db.mark_item_sold(item['id'], winner['id'])
    
    # Create order
    db.create_order(
        user_id=winner['id'],
        product_id=product_id,
        total_price=0,
        product_item_id=item['id'],
        item_data=item['item_data'],
        status='completed'
    )
    
    # Notify winner
    try:
        await context.bot.send_message(
            chat_id=winner['telegram_id'],
            text=f"""🎉🎉🎉 <b>CHÚC MỪNG!</b> 🎉🎉🎉

Bạn đã được chọn ngẫu nhiên từ GIVEAWAY!

🎁 <b>Phần thưởng:</b> {product['name']}

📋 <b>Thông tin sản phẩm:</b>
<code>{item['item_data']}</code>

Cảm ơn bạn đã tham gia! ❤️""",
            parse_mode='HTML'
        )
    except:
        pass
    
    # Broadcast to all
    for u in users:
        try:
            if u['telegram_id'] != winner['telegram_id']:
                await context.bot.send_message(
                    chat_id=u['telegram_id'],
                    text=f"""🎁 <b>KẾT QUẢ GIVEAWAY</b>

Người thắng cuộc: <b>{winner['first_name']}</b>
Giải thưởng: {product['name']}

Chúc mừng người chiến thắng! 🎉
Hãy tiếp tục theo dõi để có cơ hội nhận quà tiếp theo!""",
                    parse_mode='HTML'
                )
        except:
            pass
    
    await update.message.reply_text(
        f"✅ Giveaway hoàn tất!\n"
        f"Người thắng: {winner['first_name']} (ID: {winner['telegram_id']})"
    )
