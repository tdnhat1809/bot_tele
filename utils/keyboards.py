from telegram import ReplyKeyboardMarkup, InlineKeyboardButton, InlineKeyboardMarkup

def main_menu_keyboard():
    """Main menu with 4 buttons"""
    keyboard = [
        ["🛍️ Sản phẩm", "📦 Đơn hàng"],
        ["🎲 Chơi game", "💬 Hỗ trợ"]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

def products_inline_keyboard(products):
    """Inline keyboard for products list"""
    buttons = []
    for product in products:
        stock = product.get('available_stock', 0)
        stock_emoji = "📦" if stock > 0 else "❌"
        stock_text = str(stock) if stock < 100 else "∞"
        
        button_text = f"{product['name']} - {product['price']:,.0f}đ | {stock_emoji} {stock_text}"
        buttons.append([InlineKeyboardButton(button_text, callback_data=f"product_{product['id']}")])
    
    # Add refresh and close buttons
    buttons.append([
        InlineKeyboardButton("🔄 Làm mới", callback_data="refresh_products"),
        InlineKeyboardButton("❌ Đóng", callback_data="close_products")
    ])
    
    return InlineKeyboardMarkup(buttons)

def product_detail_keyboard(product_id, has_stock=True):
    """Keyboard for product detail view"""
    buttons = []
    if has_stock:
        buttons.append([InlineKeyboardButton("🛒 Mua ngay", callback_data=f"buy_{product_id}")])
    buttons.append([
        InlineKeyboardButton("⬅️ Quay lại", callback_data="back_to_products"),
        InlineKeyboardButton("❌ Đóng", callback_data="close_products")
    ])
    return InlineKeyboardMarkup(buttons)

def confirm_purchase_keyboard(product_id):
    """Keyboard to confirm purchase"""
    buttons = [
        [
            InlineKeyboardButton("✅ Xác nhận mua", callback_data=f"confirm_buy_{product_id}"),
            InlineKeyboardButton("❌ Hủy", callback_data="back_to_products")
        ]
    ]
    return InlineKeyboardMarkup(buttons)

def game_keyboard():
    """Keyboard for dice game"""
    buttons = [
        [InlineKeyboardButton("🎲 Tung xúc xắc", callback_data="roll_dice")],
        [InlineKeyboardButton("❌ Đóng", callback_data="close_game")]
    ]
    return InlineKeyboardMarkup(buttons)

def deposit_keyboard(amount, user_telegram_id):
    """Keyboard for deposit options"""
    buttons = [
        [InlineKeyboardButton("✅ Đã chuyển khoản", callback_data=f"check_deposit_{amount}")],
        [InlineKeyboardButton("❌ Hủy", callback_data="cancel_deposit")]
    ]
    return InlineKeyboardMarkup(buttons)

def orders_inline_keyboard(orders):
    """Inline keyboard for orders list"""
    buttons = []
    for order in orders[:10]:  # Limit to 10 orders
        status_emoji = "✅" if order['status'] == 'completed' else "⏳"
        button_text = f"{status_emoji} #{order['id']} - {order['product_name']}"
        buttons.append([InlineKeyboardButton(button_text, callback_data=f"order_{order['id']}")])
    
    buttons.append([InlineKeyboardButton("❌ Đóng", callback_data="close_orders")])
    return InlineKeyboardMarkup(buttons)

def balance_keyboard():
    """Keyboard for balance/deposit options"""
    buttons = [
        [InlineKeyboardButton("💳 Nạp tiền", callback_data="show_deposit")],
        [InlineKeyboardButton("❌ Đóng", callback_data="close_balance")]
    ]
    return InlineKeyboardMarkup(buttons)

def deposit_amounts_keyboard():
    """Keyboard with preset deposit amounts"""
    buttons = [
        [
            InlineKeyboardButton("10,000đ", callback_data="deposit_10000"),
            InlineKeyboardButton("20,000đ", callback_data="deposit_20000"),
            InlineKeyboardButton("50,000đ", callback_data="deposit_50000"),
        ],
        [
            InlineKeyboardButton("100,000đ", callback_data="deposit_100000"),
            InlineKeyboardButton("200,000đ", callback_data="deposit_200000"),
            InlineKeyboardButton("500,000đ", callback_data="deposit_500000"),
        ],
        [InlineKeyboardButton("💰 Số khác", callback_data="deposit_custom")],
        [InlineKeyboardButton("❌ Hủy", callback_data="close_balance")]
    ]
    return InlineKeyboardMarkup(buttons)

def insufficient_balance_keyboard(product_id, needed_amount):
    """Keyboard when balance is insufficient - ask if user wants to deposit"""
    buttons = [
        [InlineKeyboardButton(f"💳 Nạp {needed_amount:,.0f}đ", callback_data=f"quick_deposit_{product_id}_{int(needed_amount)}")],
        [
            InlineKeyboardButton("💰 Nạp số khác", callback_data=f"deposit_for_product_{product_id}"),
        ],
        [
            InlineKeyboardButton("⬅️ Quay lại", callback_data="back_to_products"),
            InlineKeyboardButton("❌ Đóng", callback_data="close_products")
        ]
    ]
    return InlineKeyboardMarkup(buttons)

def deposit_for_product_keyboard(product_id):
    """Keyboard with preset deposit amounts when buying a product"""
    buttons = [
        [
            InlineKeyboardButton("10,000đ", callback_data=f"proddeposit_{product_id}_10000"),
            InlineKeyboardButton("20,000đ", callback_data=f"proddeposit_{product_id}_20000"),
            InlineKeyboardButton("50,000đ", callback_data=f"proddeposit_{product_id}_50000"),
        ],
        [
            InlineKeyboardButton("100,000đ", callback_data=f"proddeposit_{product_id}_100000"),
            InlineKeyboardButton("200,000đ", callback_data=f"proddeposit_{product_id}_200000"),
            InlineKeyboardButton("500,000đ", callback_data=f"proddeposit_{product_id}_500000"),
        ],
        [InlineKeyboardButton("⬅️ Quay lại sản phẩm", callback_data=f"buy_{product_id}")]
    ]
    return InlineKeyboardMarkup(buttons)

def deposit_with_product_keyboard(amount, product_id):
    """Keyboard for deposit with product context - will return to product after deposit"""
    buttons = [
        [InlineKeyboardButton("✅ Đã chuyển khoản", callback_data=f"check_proddeposit_{product_id}_{amount}")],
        [InlineKeyboardButton("❌ Hủy", callback_data=f"buy_{product_id}")]
    ]
    return InlineKeyboardMarkup(buttons)

def admin_keyboard():
    """Admin panel keyboard"""
    buttons = [
        [
            InlineKeyboardButton("📊 Thống kê", callback_data="admin_stats"),
            InlineKeyboardButton("👥 Users", callback_data="admin_users"),
        ],
        [
            InlineKeyboardButton("🛍️ Sản phẩm", callback_data="admin_products"),
            InlineKeyboardButton("📦 Đơn hàng", callback_data="admin_orders"),
        ],
        [
            InlineKeyboardButton("📢 Broadcast", callback_data="admin_broadcast"),
            InlineKeyboardButton("🎁 Giveaway", callback_data="admin_giveaway"),
        ]
    ]
    return InlineKeyboardMarkup(buttons)

def product_detail_with_quantity_keyboard(product_id, max_qty, has_stock=True):
    """Keyboard for product detail view with quantity options for bulk purchase"""
    buttons = []
    if has_stock:
        # Single purchase button
        buttons.append([InlineKeyboardButton("🛒 Mua 1 sản phẩm", callback_data=f"buy_{product_id}")])
        
        # Bulk purchase options if stock > 1
        if max_qty > 1:
            qty_row = []
            for qty in [2, 5, 10]:
                if qty <= max_qty:
                    qty_row.append(InlineKeyboardButton(f"📦 Mua {qty}", callback_data=f"buy_bulk_{product_id}_{qty}"))
            if qty_row:
                buttons.append(qty_row)
            
            # Custom quantity option
            if max_qty > 10:
                buttons.append([InlineKeyboardButton(f"📥 Nhập số lượng (tối đa {max_qty})", callback_data=f"buy_custom_{product_id}")])
    
    buttons.append([
        InlineKeyboardButton("⬅️ Quay lại", callback_data="back_to_products"),
        InlineKeyboardButton("❌ Đóng", callback_data="close_products")
    ])
    return InlineKeyboardMarkup(buttons)

def confirm_bulk_purchase_keyboard(product_id, quantity):
    """Keyboard to confirm bulk purchase"""
    buttons = [
        [
            InlineKeyboardButton(f"✅ Xác nhận mua {quantity} sản phẩm", callback_data=f"confirm_bulk_{product_id}_{quantity}"),
        ],
        [
            InlineKeyboardButton("❌ Hủy", callback_data=f"product_{product_id}")
        ]
    ]
    return InlineKeyboardMarkup(buttons)

def cancel_bulk_input_keyboard(product_id):
    """Keyboard to cancel bulk quantity input"""
    buttons = [
        [InlineKeyboardButton("❌ Hủy", callback_data=f"product_{product_id}")]
    ]
    return InlineKeyboardMarkup(buttons)

