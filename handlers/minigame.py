"""Minigame handler - Dice game"""
import random
from datetime import datetime, timedelta
from telegram import Update
from telegram.ext import ContextTypes
import database as db
from utils.keyboards import game_keyboard
from config import GAME_COOLDOWN_HOURS, WINNING_COMBINATIONS

async def minigame_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /minigame command or 'Chơi game' button"""
    message = """🎲 <b>LUẬT CHƠI</b>

Tung 3 xúc xắc, nếu kết quả là một trong các tổ hợp sau thì bạn sẽ trúng thưởng:

<b>Kết quả thắng:</b>
• 111, 222, 333, 444, 555, 666
• 123, 234, 345, 456

<b>Phần thưởng:</b>
🎁 Một sản phẩm bất kỳ mà {BOT_NAME} đang bán!

<b>Lưu ý:</b> Mỗi user chỉ được tham gia một lần duy nhất sau mỗi 24 giờ!"""

    from config import BOT_NAME
    message = message.replace("{BOT_NAME}", BOT_NAME)
    
    await update.message.reply_text(
        message,
        parse_mode='HTML',
        reply_markup=game_keyboard()
    )

async def minigame_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle minigame inline button callbacks"""
    query = update.callback_query
    user = update.effective_user
    
    data = query.data
    
    if data == "close_game":
        await query.answer()
        await query.delete_message()
        return
    
    if data == "roll_dice":
        # Check cooldown
        last_game = db.get_last_game_time(user.id)
        
        if last_game:
            # Parse datetime string
            if isinstance(last_game, str):
                last_game = datetime.fromisoformat(last_game)
            
            next_available = last_game + timedelta(hours=GAME_COOLDOWN_HOURS)
            
            if datetime.now() < next_available:
                time_left = next_available - datetime.now()
                hours = int(time_left.total_seconds() // 3600)
                minutes = int((time_left.total_seconds() % 3600) // 60)
                
                await query.answer(
                    f"⏰ Bạn cần chờ {hours} giờ {minutes} phút nữa mới được chơi lại!",
                    show_alert=True
                )
                return
        
        await query.answer("🎲 Đang tung xúc xắc...")
        
        # Roll 3 dice
        dice1 = random.randint(1, 6)
        dice2 = random.randint(1, 6)
        dice3 = random.randint(1, 6)
        
        # Check if winner
        result = (dice1, dice2, dice3)
        is_winner = result in WINNING_COMBINATIONS
        
        # Update last game time
        db.update_last_game_time(user.id)
        
        # Log game
        user_db_id = db.get_user_id(user.id)
        db.log_game(
            user_id=user_db_id,
            dice_results=f"{dice1},{dice2},{dice3}",
            is_winner=is_winner
        )
        
        # Build result message
        dice_emoji = {1: "⚀", 2: "⚁", 3: "⚂", 4: "⚃", 5: "⚄", 6: "⚅"}
        dice_display = f"{dice_emoji[dice1]} {dice_emoji[dice2]} {dice_emoji[dice3]}"
        
        if is_winner:
            # Get a random product as prize
            products = db.get_products(active_only=True)
            products_with_stock = [p for p in products if p.get('available_stock', 0) > 0]
            
            if products_with_stock:
                prize_product = random.choice(products_with_stock)
                
                # Get available item
                item = db.get_available_product_item(prize_product['id'])
                
                if item:
                    # Mark item as sold
                    db.mark_item_sold(item['id'], user_db_id)
                    
                    # Create order
                    order_id = db.create_order(
                        user_id=user_db_id,
                        product_id=prize_product['id'],
                        total_price=0,
                        product_item_id=item['id'],
                        item_data=item['item_data'],
                        status='completed'
                    )
                    
                    message = f"""🎲 <b>KẾT QUẢ: {dice1} - {dice2} - {dice3}</b>
{dice_display}

🎉🎉🎉 <b>CHÚC MỪNG BẠN ĐÃ THẮNG!</b> 🎉🎉🎉

🎁 <b>Phần thưởng:</b> {prize_product['name']}

📋 <b>Thông tin sản phẩm:</b>
<code>{item['item_data']}</code>

⚠️ Vui lòng lưu lại thông tin trên!"""
                else:
                    message = f"""🎲 <b>KẾT QUẢ: {dice1} - {dice2} - {dice3}</b>
{dice_display}

🎉 <b>CHÚC MỪNG BẠN ĐÃ THẮNG!</b>

⚠️ Rất tiếc, hiện tại hết hàng thưởng. Vui lòng liên hệ admin để nhận thưởng!"""
            else:
                message = f"""🎲 <b>KẾT QUẢ: {dice1} - {dice2} - {dice3}</b>
{dice_display}

🎉 <b>CHÚC MỪNG BẠN ĐÃ THẮNG!</b>

⚠️ Hiện tại chưa có sản phẩm để tặng. Vui lòng liên hệ admin!"""
        else:
            message = f"""🎲 <b>KẾT QUẢ: {dice1} - {dice2} - {dice3}</b>
{dice_display}

😢 Rất tiếc bạn chưa trúng thưởng lần này!

⏰ Hãy quay lại sau 24 giờ để thử lại nhé!"""
        
        await query.edit_message_text(
            message,
            parse_mode='HTML',
            reply_markup=game_keyboard()
        )
