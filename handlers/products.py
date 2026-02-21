"""Products handler"""
from telegram import Update
from telegram.ext import ContextTypes
import database as db
from utils.keyboards import (
    products_inline_keyboard, 
    product_detail_keyboard, 
    confirm_purchase_keyboard,
    insufficient_balance_keyboard,
    deposit_for_product_keyboard,
    deposit_with_product_keyboard
)
from utils.vietqr import get_payment_info

async def products_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /products command or 'Sản phẩm' button"""
    products = db.get_products(active_only=True)
    
    if not products:
        await update.message.reply_text("❌ Hiện tại chưa có sản phẩm nào.")
        return
    
    # Count available products
    available_count = sum(1 for p in products if p.get('available_stock', 0) > 0)
    
    message = f"""🛍️ <b>CHỌN SẢN PHẨM BÊN DƯỚI:</b>

Tổng: {len(products)} sản phẩm ({available_count} còn hàng)

🎁 Các sản phẩm sẽ được tự động giao hàng nhanh 24/7 sau khi thanh toán thành công.

👇 Vui lòng chọn danh mục bên dưới:"""

    await update.message.reply_text(
        message,
        parse_mode='HTML',
        reply_markup=products_inline_keyboard(products)
    )

async def products_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle products inline button callbacks"""
    query = update.callback_query
    await query.answer()
    
    data = query.data
    user = update.effective_user
    
    if data == "refresh_products":
        # Refresh products list
        products = db.get_products(active_only=True)
        available_count = sum(1 for p in products if p.get('available_stock', 0) > 0)
        
        message = f"""🛍️ <b>CHỌN SẢN PHẨM BÊN DƯỚI:</b>

Tổng: {len(products)} sản phẩm ({available_count} còn hàng)

🎁 Các sản phẩm sẽ được tự động giao hàng nhanh 24/7 sau khi thanh toán thành công.

👇 Vui lòng chọn danh mục bên dưới:"""
        
        await query.edit_message_text(
            message,
            parse_mode='HTML',
            reply_markup=products_inline_keyboard(products)
        )
    
    elif data == "close_products":
        await query.delete_message()
    
    elif data == "back_to_products":
        products = db.get_products(active_only=True)
        available_count = sum(1 for p in products if p.get('available_stock', 0) > 0)
        
        message = f"""🛍️ <b>CHỌN SẢN PHẨM BÊN DƯỚI:</b>

Tổng: {len(products)} sản phẩm ({available_count} còn hàng)

🎁 Các sản phẩm sẽ được tự động giao hàng nhanh 24/7 sau khi thanh toán thành công.

👇 Vui lòng chọn danh mục bên dưới:"""
        
        await query.edit_message_text(
            message,
            parse_mode='HTML',
            reply_markup=products_inline_keyboard(products)
        )
    
    elif data.startswith("product_"):
        # Show product detail
        product_id = int(data.split("_")[1])
        product = db.get_product(product_id)
        
        if not product:
            await query.edit_message_text("❌ Sản phẩm không tồn tại.")
            return
        
        stock = product.get('available_stock', 0)
        has_stock = stock > 0
        stock_status = f"✅ Còn {stock} sản phẩm" if has_stock else "❌ Hết hàng"
        
        # Check for dealer price
        dealer_price = db.get_dealer_price(user.id, user.username, product_id)
        if dealer_price is not None:
            display_price = dealer_price
            price_note = f"\n🏷️ <b>Giá đại lý:</b> {dealer_price:,.0f}đ" if dealer_price > 0 else "\n🏷️ <b>Giá đại lý:</b> MIỄN PHÍ"
        else:
            display_price = product['price']
            price_note = ""
        
        message = f"""🛍️ <b>{product['name']}</b>

📝 {product.get('description', 'Không có mô tả')}

💰 <b>Giá:</b> {product['price']:,.0f}đ{price_note}
📦 <b>Tồn kho:</b> {stock_status}

{'👇 Nhấn nút bên dưới để mua:' if has_stock else '⏳ Vui lòng quay lại sau.'}"""
        
        # Import the new keyboard function
        from utils.keyboards import product_detail_with_quantity_keyboard
        
        await query.edit_message_text(
            message,
            parse_mode='HTML',
            reply_markup=product_detail_with_quantity_keyboard(product_id, stock, has_stock)
        )
    
    elif data.startswith("buy_") and not data.startswith("buy_bulk_") and not data.startswith("buy_custom_"):
        # Show purchase confirmation for single item
        product_id = int(data.split("_")[1])
        product = db.get_product(product_id)
        
        if not product or product.get('available_stock', 0) <= 0:
            await query.edit_message_text("❌ Sản phẩm đã hết hàng.")
            return
        
        # Check for dealer price
        dealer_price = db.get_dealer_price(user.id, user.username, product_id)
        actual_price = dealer_price if dealer_price is not None else product['price']
        
        # Check user balance
        balance = db.get_user_balance(user.id)
        
        if balance < actual_price:
            # Not enough balance - ask if user wants to deposit
            needed = actual_price - balance
            
            message = f"""❌ <b>Số dư không đủ!</b>

🛍️ <b>Sản phẩm:</b> {product['name']}
💰 Số dư hiện tại: {balance:,.0f}đ
💵 Giá sản phẩm: {actual_price:,.0f}đ{"" if dealer_price is None else " (giá đại lý)"}
📉 Thiếu: {needed:,.0f}đ

💳 <b>Bạn có muốn nạp tiền không?</b>
Sau khi nạp xong sẽ tự động quay lại mua sản phẩm này."""
            
            await query.edit_message_text(
                message,
                parse_mode='HTML',
                reply_markup=insufficient_balance_keyboard(product_id, needed)
            )
            return
        
        price_label = f"{actual_price:,.0f}đ" if dealer_price is None else f"{actual_price:,.0f}đ (giá đại lý)"
        
        message = f"""🛒 <b>XÁC NHẬN MUA HÀNG</b>

Sản phẩm: <b>{product['name']}</b>
Giá: <b>{price_label}</b>

💰 Số dư hiện tại: {balance:,.0f}đ
📉 Sau khi mua: {balance - actual_price:,.0f}đ

⚠️ Nhấn xác nhận để hoàn tất giao dịch."""
        
        await query.edit_message_text(
            message,
            parse_mode='HTML',
            reply_markup=confirm_purchase_keyboard(product_id)
        )
    
    # Quick deposit - deposit exact amount needed for product
    elif data.startswith("quick_deposit_"):
        parts = data.split("_")
        product_id = int(parts[2])
        amount = int(parts[3])
        
        # Store product_id in user context for after deposit
        context.user_data['pending_product_id'] = product_id
        
        product = db.get_product(product_id)
        payment_info = get_payment_info(amount, user.id)
        
        message = f"""💳 <b>NẠP TIỀN ĐỂ MUA HÀNG</b>

🛍️ Sản phẩm: <b>{product['name']}</b>

🏦 <b>Ngân hàng:</b> {payment_info['bank_name']}
💳 <b>Số tài khoản:</b> <code>{payment_info['account_number']}</code>
👤 <b>Chủ tài khoản:</b> {payment_info['account_name']}
💰 <b>Số tiền:</b> <code>{amount:,.0f}</code> VND
📝 <b>Nội dung:</b> <code>{payment_info['content']}</code>

⚠️ <b>LƯU Ý:</b> Chuyển khoản đúng nội dung!
✅ Sau khi nạp xong, nhấn "Đã chuyển khoản" để tiếp tục mua hàng.

📱 Quét mã QR bên dưới:"""

        await query.message.reply_photo(
            photo=payment_info['qr_url'],
            caption=message,
            parse_mode='HTML',
            reply_markup=deposit_with_product_keyboard(amount, product_id)
        )
        await query.delete_message()
    
    # Show deposit amounts for product
    elif data.startswith("deposit_for_product_"):
        product_id = int(data.split("_")[3])
        product = db.get_product(product_id)
        
        balance = db.get_user_balance(user.id)
        needed = product['price'] - balance
        
        message = f"""💳 <b>CHỌN SỐ TIỀN NẠP</b>

🛍️ Sản phẩm: <b>{product['name']}</b>
💰 Giá: {product['price']:,.0f}đ
📉 Thiếu: {needed:,.0f}đ

👇 Chọn số tiền bạn muốn nạp:"""
        
        await query.edit_message_text(
            message,
            parse_mode='HTML',
            reply_markup=deposit_for_product_keyboard(product_id)
        )
    
    # Product deposit with specific amount
    elif data.startswith("proddeposit_"):
        parts = data.split("_")
        product_id = int(parts[1])
        amount = int(parts[2])
        
        context.user_data['pending_product_id'] = product_id
        
        product = db.get_product(product_id)
        payment_info = get_payment_info(amount, user.id)
        
        message = f"""💳 <b>NẠP TIỀN ĐỂ MUA HÀNG</b>

🛍️ Sản phẩm: <b>{product['name']}</b>

🏦 <b>Ngân hàng:</b> {payment_info['bank_name']}
💳 <b>Số tài khoản:</b> <code>{payment_info['account_number']}</code>
👤 <b>Chủ tài khoản:</b> {payment_info['account_name']}
💰 <b>Số tiền:</b> <code>{amount:,.0f}</code> VND
📝 <b>Nội dung:</b> <code>{payment_info['content']}</code>

⚠️ <b>LƯU Ý:</b> Chuyển khoản đúng nội dung!
✅ Sau khi nạp xong, nhấn "Đã chuyển khoản" để tiếp tục mua hàng.

📱 Quét mã QR bên dưới:"""

        await query.message.reply_photo(
            photo=payment_info['qr_url'],
            caption=message,
            parse_mode='HTML',
            reply_markup=deposit_with_product_keyboard(amount, product_id)
        )
        await query.delete_message()
    
    # Check deposit and return to product
    elif data.startswith("check_proddeposit_"):
        parts = data.split("_")
        product_id = int(parts[2])
        amount = int(parts[3])
        
        product = db.get_product(product_id)
        balance = db.get_user_balance(user.id)
        
        # Check if balance is now sufficient
        if balance >= product['price']:
            # Enough balance - show purchase confirmation
            message = f"""✅ <b>SỐ DƯ ĐÃ ĐỦ!</b>

🛒 <b>XÁC NHẬN MUA HÀNG</b>

Sản phẩm: <b>{product['name']}</b>
Giá: <b>{product['price']:,.0f}đ</b>

💰 Số dư hiện tại: {balance:,.0f}đ
📉 Sau khi mua: {balance - product['price']:,.0f}đ

⚠️ Nhấn xác nhận để hoàn tất giao dịch."""
            
            await query.message.reply_text(
                message,
                parse_mode='HTML',
                reply_markup=confirm_purchase_keyboard(product_id)
            )
        else:
            # Still not enough
            needed = product['price'] - balance
            message = f"""⏳ <b>ĐANG XỬ LÝ</b>

Hệ thống đang kiểm tra giao dịch của bạn.

💰 Số dư hiện tại: {balance:,.0f}đ
📉 Còn thiếu: {needed:,.0f}đ

✅ Nếu đã chuyển khoản, số dư sẽ được cộng tự động trong vài phút.
Sau khi cộng tiền, hãy nhấn nút bên dưới để tiếp tục mua hàng."""
            
            await query.message.reply_text(
                message,
                parse_mode='HTML',
                reply_markup=insufficient_balance_keyboard(product_id, needed)
            )
    
    elif data.startswith("confirm_buy_"):
        # Process single item purchase
        product_id = int(data.split("_")[2])
        product = db.get_product(product_id)
        
        if not product:
            await query.edit_message_text("❌ Sản phẩm không tồn tại.")
            return
        
        # Get available item
        item = db.get_available_product_item(product_id)
        if not item:
            await query.edit_message_text("❌ Sản phẩm đã hết hàng.")
            return
        
        # Check for dealer price
        dealer_price = db.get_dealer_price(user.id, user.username, product_id)
        actual_price = dealer_price if dealer_price is not None else product['price']
        
        # Check balance again
        balance = db.get_user_balance(user.id)
        if balance < actual_price:
            needed = actual_price - balance
            await query.edit_message_text(
                f"❌ Số dư không đủ. Còn thiếu {needed:,.0f}đ.\n\n/deposit để nạp tiền.",
                parse_mode='HTML'
            )
            return
        
        # Get user db id
        user_db_id = db.get_user_id(user.id)
        
        # Deduct balance
        db.update_user_balance(user.id, -actual_price)
        
        # Mark item as sold
        db.mark_item_sold(item['id'], user_db_id)
        
        # Create order
        order_id = db.create_order(
            user_id=user_db_id,
            product_id=product_id,
            total_price=actual_price,
            product_item_id=item['id'],
            item_data=item['item_data'],
            status='completed'
        )
        
        # Clear pending product
        context.user_data.pop('pending_product_id', None)
        
        # Get new balance
        new_balance = db.get_user_balance(user.id)
        
        price_note = "" if dealer_price is None else " (giá đại lý)"
        message = f"""✅ <b>MUA HÀNG THÀNH CÔNG!</b>

📦 <b>Đơn hàng #{order_id}</b>
🛍️ Sản phẩm: {product['name']}
💰 Giá: {actual_price:,.0f}đ{price_note}

📋 <b>Thông tin sản phẩm:</b>
<code>{item['item_data']}</code>

💰 Số dư còn lại: {new_balance:,.0f}đ

⚠️ Vui lòng lưu lại thông tin trên. Nếu cần hỗ trợ, liên hệ /support."""
        
        await query.edit_message_text(message, parse_mode='HTML')
    
    # ============= BULK PURCHASE HANDLERS =============
    
    elif data.startswith("buy_bulk_"):
        # Show bulk purchase confirmation
        parts = data.split("_")
        product_id = int(parts[2])
        quantity = int(parts[3])
        
        product = db.get_product(product_id)
        if not product:
            await query.edit_message_text("❌ Sản phẩm không tồn tại.")
            return
        
        stock = product.get('available_stock', 0)
        if stock < quantity:
            await query.edit_message_text(f"❌ Không đủ hàng. Chỉ còn {stock} sản phẩm.")
            return
        
        # Check for dealer price
        dealer_price = db.get_dealer_price(user.id, user.username, product_id)
        unit_price = dealer_price if dealer_price is not None else product['price']
        total_price = unit_price * quantity
        
        # Check user balance
        balance = db.get_user_balance(user.id)
        
        if balance < total_price:
            needed = total_price - balance
            await query.edit_message_text(
                f"""❌ <b>Số dư không đủ!</b>

🛍️ <b>Sản phẩm:</b> {product['name']} x {quantity}
💰 Số dư hiện tại: {balance:,.0f}đ
💵 Tổng giá: {total_price:,.0f}đ
📉 Thiếu: {needed:,.0f}đ

/deposit để nạp tiền.""",
                parse_mode='HTML'
            )
            return
        
        price_note = "" if dealer_price is None else " (giá đại lý)"
        from utils.keyboards import confirm_bulk_purchase_keyboard
        
        message = f"""🛒 <b>XÁC NHẬN MUA SỐ LƯỢNG LỚN</b>

Sản phẩm: <b>{product['name']}</b>
Số lượng: <b>{quantity} sản phẩm</b>
Đơn giá: {unit_price:,.0f}đ{price_note}
Tổng giá: <b>{total_price:,.0f}đ</b>

💰 Số dư hiện tại: {balance:,.0f}đ
📉 Sau khi mua: {balance - total_price:,.0f}đ

⚠️ Nhấn xác nhận để hoàn tất giao dịch."""
        
        await query.edit_message_text(
            message,
            parse_mode='HTML',
            reply_markup=confirm_bulk_purchase_keyboard(product_id, quantity)
        )
    
    elif data.startswith("confirm_bulk_"):
        # Process bulk purchase
        parts = data.split("_")
        product_id = int(parts[2])
        quantity = int(parts[3])
        
        product = db.get_product(product_id)
        if not product:
            await query.edit_message_text("❌ Sản phẩm không tồn tại.")
            return
        
        # Get multiple available items
        items = db.get_available_product_items(product_id, quantity)
        if len(items) < quantity:
            await query.edit_message_text(f"❌ Không đủ hàng. Chỉ còn {len(items)} sản phẩm.")
            return
        
        # Check for dealer price
        dealer_price = db.get_dealer_price(user.id, user.username, product_id)
        unit_price = dealer_price if dealer_price is not None else product['price']
        total_price = unit_price * quantity
        
        # Check balance again
        balance = db.get_user_balance(user.id)
        if balance < total_price:
            needed = total_price - balance
            await query.edit_message_text(
                f"❌ Số dư không đủ. Còn thiếu {needed:,.0f}đ.\n\n/deposit để nạp tiền.",
                parse_mode='HTML'
            )
            return
        
        # Get user db id
        user_db_id = db.get_user_id(user.id)
        
        # Deduct balance
        db.update_user_balance(user.id, -total_price)
        
        # Process each item
        item_data_list = []
        order_ids = []
        for item in items:
            # Mark item as sold
            db.mark_item_sold(item['id'], user_db_id)
            
            # Create order for each item
            order_id = db.create_order(
                user_id=user_db_id,
                product_id=product_id,
                total_price=unit_price,
                product_item_id=item['id'],
                item_data=item['item_data'],
                status='completed'
            )
            order_ids.append(order_id)
            item_data_list.append(item['item_data'])
        
        # Clear pending product
        context.user_data.pop('pending_product_id', None)
        
        # Get new balance
        new_balance = db.get_user_balance(user.id)
        
        # Format item data
        items_text = "\n".join([f"{i+1}. <code>{data}</code>" for i, data in enumerate(item_data_list)])
        price_note = "" if dealer_price is None else " (giá đại lý)"
        
        message = f"""✅ <b>MUA HÀNG THÀNH CÔNG!</b>

📦 <b>Đơn hàng #{order_ids[0]} - #{order_ids[-1]}</b>
🛍️ Sản phẩm: {product['name']}
📊 Số lượng: {quantity} sản phẩm
💰 Tổng giá: {total_price:,.0f}đ{price_note}

📋 <b>Thông tin sản phẩm:</b>
{items_text}

💰 Số dư còn lại: {new_balance:,.0f}đ

⚠️ Vui lòng lưu lại thông tin trên. Nếu cần hỗ trợ, liên hệ /support."""
        
        await query.edit_message_text(message, parse_mode='HTML')
    
    elif data.startswith("buy_custom_"):
        # Show prompt for custom quantity input
        product_id = int(data.split("_")[2])
        product = db.get_product(product_id)
        
        if not product:
            await query.edit_message_text("❌ Sản phẩm không tồn tại.")
            return
        
        stock = product.get('available_stock', 0)
        
        # Store in context for handling message
        context.user_data['awaiting_quantity_for_product'] = product_id
        
        from utils.keyboards import cancel_bulk_input_keyboard
        
        message = f"""📥 <b>NHẬP SỐ LƯỢNG</b>

Sản phẩm: <b>{product['name']}</b>
Tồn kho: {stock} sản phẩm

Vui lòng nhập số lượng bạn muốn mua (tối đa {stock}):"""
        
        await query.edit_message_text(
            message,
            parse_mode='HTML',
            reply_markup=cancel_bulk_input_keyboard(product_id)
        )


async def handle_custom_quantity_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle user's custom quantity input for bulk purchase"""
    # Check if we're waiting for quantity input
    product_id = context.user_data.get('awaiting_quantity_for_product')
    if not product_id:
        return False
    
    user = update.effective_user
    text = update.message.text.strip()
    
    # Clear the waiting state
    del context.user_data['awaiting_quantity_for_product']
    
    # Validate input
    try:
        quantity = int(text)
        if quantity <= 0:
            await update.message.reply_text("❌ Số lượng phải lớn hơn 0.")
            return True
    except ValueError:
        await update.message.reply_text("❌ Vui lòng nhập số hợp lệ.")
        return True
    
    # Get product
    product = db.get_product(product_id)
    if not product:
        await update.message.reply_text("❌ Sản phẩm không tồn tại.")
        return True
    
    stock = product.get('available_stock', 0)
    if quantity > stock:
        await update.message.reply_text(f"❌ Không đủ hàng. Chỉ còn {stock} sản phẩm.")
        return True
    
    # Check for dealer price
    dealer_price = db.get_dealer_price(user.id, user.username, product_id)
    unit_price = dealer_price if dealer_price is not None else product['price']
    total_price = unit_price * quantity
    
    # Check user balance
    balance = db.get_user_balance(user.id)
    
    if balance < total_price:
        needed = total_price - balance
        await update.message.reply_text(
            f"""❌ <b>Số dư không đủ!</b>

🛍️ <b>Sản phẩm:</b> {product['name']} x {quantity}
💰 Số dư hiện tại: {balance:,.0f}đ
💵 Tổng giá: {total_price:,.0f}đ
📉 Thiếu: {needed:,.0f}đ

/deposit để nạp tiền.""",
            parse_mode='HTML'
        )
        return True
    
    price_note = "" if dealer_price is None else " (giá đại lý)"
    from utils.keyboards import confirm_bulk_purchase_keyboard
    
    message = f"""🛒 <b>XÁC NHẬN MUA SỐ LƯỢNG LỚN</b>

Sản phẩm: <b>{product['name']}</b>
Số lượng: <b>{quantity} sản phẩm</b>
Đơn giá: {unit_price:,.0f}đ{price_note}
Tổng giá: <b>{total_price:,.0f}đ</b>

💰 Số dư hiện tại: {balance:,.0f}đ
📉 Sau khi mua: {balance - total_price:,.0f}đ

⚠️ Nhấn xác nhận để hoàn tất giao dịch."""
    
    await update.message.reply_text(
        message,
        parse_mode='HTML',
        reply_markup=confirm_bulk_purchase_keyboard(product_id, quantity)
    )
    return True
