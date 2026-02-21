"""
Flask Admin Panel for dinhlong_bot
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
import requests
import database as db
from config import BOT_TOKEN, ADMIN_SECRET_KEY, ADMIN_PORT, ADMIN_ID

app = Flask(__name__)
app.secret_key = ADMIN_SECRET_KEY

# Initialize database tables (creates dealer_prices if missing)
try:
    db.init_db()
except Exception as e:
    print(f"Warning: Could not init db: {e}")

def send_telegram_message(chat_id, message):
    """Send message via Telegram Bot API"""
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    data = {
        "chat_id": chat_id,
        "text": message,
        "parse_mode": "HTML"
    }
    try:
        response = requests.post(url, data=data)
        return response.json()
    except:
        return None

@app.route('/bot_tele/')
def dashboard():
    """Dashboard page"""
    users = db.get_all_users()
    products = db.get_products(active_only=False)
    orders = db.get_all_orders()
    
    stats = {
        'total_users': len(users),
        'total_products': len(products),
        'active_products': sum(1 for p in products if p.get('is_active')),
        'total_orders': len(orders),
        'completed_orders': sum(1 for o in orders if o['status'] == 'completed'),
        'pending_orders': sum(1 for o in orders if o['status'] == 'pending'),
        'total_revenue': sum(o['total_price'] for o in orders if o['status'] == 'completed'),
        'total_balance': sum(u['balance'] for u in users)
    }
    
    recent_orders = orders[:5]
    recent_users = users[:5]
    
    return render_template('dashboard.html', 
                          stats=stats, 
                          recent_orders=recent_orders,
                          recent_users=recent_users)

@app.route('/bot_tele/users')
def users():
    """Users list page"""
    users = db.get_all_users()
    return render_template('users.html', users=users)

@app.route('/bot_tele/products')
def products():
    """Products list page"""
    products = db.get_products(active_only=False)
    return render_template('products.html', products=products)

@app.route('/bot_tele/products/add', methods=['GET', 'POST'])
def add_product():
    """Add new product"""
    if request.method == 'POST':
        name = request.form.get('name')
        description = request.form.get('description', '')
        price = float(request.form.get('price', 0))
        items_text = request.form.get('items', '')
        
        # Create product
        product_id = db.create_product(name, description, price)
        
        # Add items
        if items_text.strip():
            items = items_text.strip().split('\n')
            for item in items:
                if item.strip():
                    db.add_product_item(product_id, item.strip())
        
        flash(f'Đã thêm sản phẩm "{name}" thành công!', 'success')
        return redirect(url_for('products'))
    
    return render_template('add_product.html')

@app.route('/bot_tele/products/edit/<int:product_id>', methods=['GET', 'POST'])
def edit_product(product_id):
    """Edit product"""
    product = db.get_product(product_id)
    
    if not product:
        flash('Sản phẩm không tồn tại', 'error')
        return redirect(url_for('products'))
    
    if request.method == 'POST':
        name = request.form.get('name')
        description = request.form.get('description', '')
        price = float(request.form.get('price', 0))
        is_active = request.form.get('is_active') == 'on'
        
        db.update_product(product_id, name=name, description=description, 
                         price=price, is_active=is_active)
        
        flash(f'Đã cập nhật sản phẩm "{name}"!', 'success')
        return redirect(url_for('products'))
    
    return render_template('edit_product.html', product=product)

@app.route('/bot_tele/products/delete/<int:product_id>', methods=['POST'])
def delete_product(product_id):
    """Delete product"""
    product = db.get_product(product_id)
    if product:
        db.delete_product(product_id)
        flash(f'Đã xóa sản phẩm "{product["name"]}"', 'success')
    return redirect(url_for('products'))

@app.route('/bot_tele/products/<int:product_id>/add-items', methods=['POST'])
def add_product_items(product_id):
    """Add items to product"""
    items_text = request.form.get('items', '')
    
    if items_text.strip():
        items = items_text.strip().split('\n')
        count = 0
        for item in items:
            if item.strip():
                db.add_product_item(product_id, item.strip())
                count += 1
        flash(f'Đã thêm {count} mã vào sản phẩm!', 'success')
    
    return redirect(url_for('edit_product', product_id=product_id))

@app.route('/bot_tele/products/<int:product_id>/detail')
def product_detail(product_id):
    """View product detail with available codes and sold history"""
    product = db.get_product(product_id)
    
    if not product:
        flash('Sản phẩm không tồn tại', 'error')
        return redirect(url_for('products'))
    
    # Get all items for this product
    all_items = db.get_product_items(product_id, include_sold=True)
    
    # Separate available and sold items
    available_items = [i for i in all_items if not i.get('is_sold')]
    sold_items = [i for i in all_items if i.get('is_sold')]
    
    # Sort sold items by sold_at descending
    sold_items.sort(key=lambda x: x.get('sold_at') or '', reverse=True)
    
    # Calculate stats
    available_count = len(available_items)
    sold_count = len(sold_items)
    total_revenue = sold_count * product['price']
    
    return render_template('product_detail.html',
                          product=product,
                          available_items=available_items,
                          sold_items=sold_items,
                          available_count=available_count,
                          sold_count=sold_count,
                          total_revenue=total_revenue)


@app.route('/bot_tele/orders')
def orders():
    """Orders list page"""
    orders = db.get_all_orders()
    return render_template('orders.html', orders=orders)

@app.route('/bot_tele/broadcast', methods=['GET', 'POST'])
def broadcast():
    """Broadcast message to all users"""
    if request.method == 'POST':
        message = request.form.get('message', '')
        
        if not message.strip():
            flash('Vui lòng nhập nội dung tin nhắn', 'error')
            return redirect(url_for('broadcast'))
        
        users = db.get_all_users()
        success = 0
        failed = 0
        
        for user in users:
            result = send_telegram_message(
                user['telegram_id'],
                f"📢 <b>THÔNG BÁO TỪ ADMIN</b>\n\n{message}"
            )
            if result and result.get('ok'):
                success += 1
            else:
                failed += 1
        
        flash(f'Đã gửi tin nhắn: {success} thành công, {failed} thất bại', 'success')
        return redirect(url_for('broadcast'))
    
    users = db.get_all_users()
    return render_template('broadcast.html', user_count=len(users))

@app.route('/bot_tele/api/stats')
def api_stats():
    """API endpoint for stats"""
    users = db.get_all_users()
    products = db.get_products(active_only=False)
    orders = db.get_all_orders()
    
    return jsonify({
        'total_users': len(users),
        'total_products': len(products),
        'total_orders': len(orders),
        'total_revenue': sum(o['total_price'] for o in orders if o['status'] == 'completed')
    })

@app.route('/bot_tele/api/send-message/<int:telegram_id>', methods=['POST'])
def api_send_message(telegram_id):
    """API endpoint to send message to specific user"""
    data = request.json
    message = data.get('message', '')
    
    result = send_telegram_message(telegram_id, message)
    
    if result and result.get('ok'):
        return jsonify({'success': True})
    return jsonify({'success': False, 'error': result})

# ============= INVENTORY ROUTES =============

@app.route('/bot_tele/inventory')
def inventory():
    """Inventory page - view all items in stock and sold"""
    try:
        # Get filter parameters
        product_id = request.args.get('product_id', type=int)
        status = request.args.get('status', 'all')
        
        # Get all items
        all_items = db.get_all_inventory()
        
        # Apply filters
        items = all_items
        if product_id:
            items = [i for i in items if i.get('product_id') == product_id]
        
        if status == 'available':
            items = [i for i in items if not i.get('is_sold')]
        elif status == 'sold':
            items = [i for i in items if i.get('is_sold')]
        
        # Calculate stats
        available_count = sum(1 for i in all_items if not i.get('is_sold'))
        sold_count = sum(1 for i in all_items if i.get('is_sold'))
        total_count = len(all_items)
        
        # Get products for filter dropdown
        products = db.get_products(active_only=False)
        
        return render_template('inventory.html', 
                              items=items,
                              products=products,
                              selected_product=product_id,
                              status=status,
                              available_count=available_count,
                              sold_count=sold_count,
                              total_count=total_count)
    except Exception as e:
        flash(f'Lỗi khi tải kho hàng: {str(e)}', 'error')
        return redirect(url_for('dashboard'))

# ============= DEALER ROUTES =============

@app.route('/bot_tele/dealers')
def dealers():
    """Dealer prices management page"""
    try:
        dealer_prices = db.get_all_dealer_prices()
        products = db.get_products(active_only=False)
        
        return render_template('dealers.html',
                              dealers=dealer_prices,
                              products=products)
    except Exception as e:
        flash(f'Lỗi khi tải danh sách đại lý: {str(e)}', 'error')
        return redirect(url_for('dashboard'))

@app.route('/bot_tele/dealers/add', methods=['POST'])
def add_dealer():
    """Add new dealer price configuration"""
    try:
        telegram_id = request.form.get('telegram_id', '').strip()
        username = request.form.get('username', '').strip()
        product_id = request.form.get('product_id', type=int)
        custom_price = request.form.get('custom_price', type=float, default=0)
        note = request.form.get('note', '').strip()
        
        if not telegram_id and not username:
            flash('Vui lòng nhập Telegram ID hoặc Username', 'error')
            return redirect(url_for('dealers'))
        
        # Convert telegram_id to int if provided
        tid = int(telegram_id) if telegram_id.isdigit() else None
        
        db.add_dealer_price(
            telegram_id=tid,
            username=username if username else None,
            product_id=product_id if product_id else None,
            custom_price=custom_price,
            note=note if note else None
        )
        
        flash('Đã thêm cấu hình giá đại lý thành công!', 'success')
    except Exception as e:
        flash(f'Lỗi khi thêm đại lý: {str(e)}', 'error')
    return redirect(url_for('dealers'))

@app.route('/bot_tele/dealers/delete/<int:dealer_id>', methods=['POST'])
def delete_dealer(dealer_id):
    """Delete dealer price configuration"""
    try:
        db.delete_dealer_price(dealer_id)
        flash('Đã xóa cấu hình giá đại lý', 'success')
    except Exception as e:
        flash(f'Lỗi khi xóa: {str(e)}', 'error')
    return redirect(url_for('dealers'))

# ============= API STATUS ROUTES =============

@app.route('/bot_tele/api-status')
def api_status():
    """API status monitoring page"""
    try:
        last_check = db.get_last_api_check()
        stats = db.get_api_stats()
        recent_logs = db.get_api_logs(limit=20)
        
        return render_template('api_status.html',
                              last_check=last_check,
                              stats=stats,
                              logs=recent_logs)
    except Exception as e:
        flash(f'Lỗi khi tải trạng thái API: {str(e)}', 'error')
        return redirect(url_for('dashboard'))

@app.route('/bot_tele/transaction-logs')
def transaction_logs():
    """Transaction logs page"""
    try:
        log_type = request.args.get('type', '')
        logs = db.get_api_logs(limit=100, log_type=log_type if log_type else None)
        
        return render_template('transaction_logs.html',
                              logs=logs,
                              selected_type=log_type)
    except Exception as e:
        flash(f'Lỗi khi tải logs: {str(e)}', 'error')
        return redirect(url_for('dashboard'))

# ============= MANUAL BALANCE ROUTES =============

@app.route('/bot_tele/manual-balance')
def manual_balance():
    """Manual balance adjustment page"""
    try:
        users = db.get_all_users()
        adjustments = db.get_balance_adjustments(limit=50)
        
        return render_template('manual_balance.html',
                              users=users,
                              adjustments=adjustments)
    except Exception as e:
        flash(f'Lỗi khi tải trang: {str(e)}', 'error')
        return redirect(url_for('dashboard'))

@app.route('/bot_tele/manual-balance/add', methods=['POST'])
def add_manual_balance():
    """Add manual balance adjustment"""
    try:
        telegram_id = request.form.get('telegram_id', type=int)
        amount = request.form.get('amount', type=float)
        reason = request.form.get('reason', '').strip()
        admin_note = request.form.get('admin_note', '').strip()
        
        if not telegram_id or amount is None:
            flash('Vui lòng điền đầy đủ thông tin', 'error')
            return redirect(url_for('manual_balance'))
        
        db.add_balance_adjustment(telegram_id, amount, reason, admin_note)
        
        # Get new balance
        user = db.get_user(telegram_id)
        new_balance = user['balance'] if user else 0
        
        # Notify user via Telegram
        sign = '+' if amount >= 0 else ''
        send_telegram_message(
            telegram_id,
            f"""💰 <b>THÔNG BÁO SỐ DƯ</b>

{sign}{amount:,.0f}đ đã được {'cộng' if amount >= 0 else 'trừ'} vào tài khoản.
📝 Lý do: {reason if reason else 'Admin điều chỉnh'}

💵 Số dư mới: {new_balance:,.0f}đ"""
        )
        
        flash(f'Đã cộng {amount:,.0f}đ cho user {telegram_id}!', 'success')
    except Exception as e:
        flash(f'Lỗi: {str(e)}', 'error')
    return redirect(url_for('manual_balance'))

# ============= INVENTORY ITEM EDIT/DELETE =============

@app.route('/bot_tele/inventory/edit/<int:item_id>', methods=['POST'])
def edit_inventory_item(item_id):
    """Edit inventory item"""
    try:
        new_data = request.form.get('item_data', '').strip()
        
        if not new_data:
            flash('Nội dung mã không được để trống', 'error')
            return redirect(url_for('inventory'))
        
        item = db.get_product_item(item_id)
        if not item:
            flash('Mã không tồn tại', 'error')
            return redirect(url_for('inventory'))
        
        if item.get('is_sold'):
            flash('Không thể sửa mã đã bán', 'error')
            return redirect(url_for('inventory'))
        
        if db.update_product_item(item_id, new_data):
            flash('Đã cập nhật mã thành công!', 'success')
        else:
            flash('Không thể cập nhật mã', 'error')
    except Exception as e:
        flash(f'Lỗi: {str(e)}', 'error')
    return redirect(url_for('inventory'))

@app.route('/bot_tele/inventory/delete/<int:item_id>', methods=['POST'])
def delete_inventory_item(item_id):
    """Delete inventory item"""
    try:
        item = db.get_product_item(item_id)
        if not item:
            flash('Mã không tồn tại', 'error')
            return redirect(url_for('inventory'))
        
        if item.get('is_sold'):
            flash('Không thể xóa mã đã bán', 'error')
            return redirect(url_for('inventory'))
        
        if db.delete_product_item(item_id):
            flash('Đã xóa mã thành công!', 'success')
        else:
            flash('Không thể xóa mã', 'error')
    except Exception as e:
        flash(f'Lỗi: {str(e)}', 'error')
    return redirect(url_for('inventory'))

if __name__ == '__main__':
    print(f"🌐 Admin Panel running at http://localhost:{ADMIN_PORT}")
    app.run(host="127.0.0.1", port=ADMIN_PORT, debug=False)
