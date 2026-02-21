"""
DinhLong Bot - Telegram Sales Bot
Main entry point
"""
import asyncio
import logging
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    filters
)

from config import BOT_TOKEN, ADMIN_ID
import database as db

# Import handlers
from handlers.start import start_command, help_command
from handlers.products import products_command, products_callback, handle_custom_quantity_input
from handlers.orders import orders_command, orders_callback
from handlers.minigame import minigame_command, minigame_callback
from handlers.support import support_command
from handlers.deposit import (
    balance_command, 
    deposit_command, 
    deposit_callback,
    handle_custom_amount
)
from handlers.admin import (
    admin_command,
    admin_callback,
    handle_broadcast_message,
    addproduct_command,
    handle_addproduct_input,
    giveaway_command,
    is_admin
)

# Payment monitor
from payment_monitor import PaymentMonitor

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Filter for menu button presses
async def menu_button_handler(update: Update, context):
    """Handle menu button presses"""
    text = update.message.text
    
    if text == "🛍️ Sản phẩm":
        await products_command(update, context)
    elif text == "📦 Đơn hàng":
        await orders_command(update, context)
    elif text == "🎲 Chơi game":
        await minigame_command(update, context)
    elif text == "💬 Hỗ trợ":
        await support_command(update, context)

async def text_message_handler(update: Update, context):
    """Handle text messages for various states"""
    user = update.effective_user
    text = update.message.text
    
    # Check for menu buttons
    if text in ["🛍️ Sản phẩm", "📦 Đơn hàng", "🎲 Chơi game", "💬 Hỗ trợ"]:
        await menu_button_handler(update, context)
        return
    
    # Check for giveaway command
    if text.startswith('/giveaway_') and is_admin(user.id):
        await giveaway_command(update, context)
        return
    
    # Admin broadcast message
    if context.user_data.get('waiting_broadcast') and is_admin(user.id):
        await handle_broadcast_message(update, context)
        return
    
    # Admin add product
    if context.user_data.get('adding_product') and is_admin(user.id):
        await handle_addproduct_input(update, context)
        return
    
    # Custom deposit amount
    if context.user_data.get('waiting_deposit_amount'):
        await handle_custom_amount(update, context)
        return
    
    # Custom quantity for bulk purchase
    if context.user_data.get('awaiting_quantity_for_product'):
        await handle_custom_quantity_input(update, context)
        return

async def callback_router(update: Update, context):
    """Route callback queries to appropriate handlers"""
    query = update.callback_query
    data = query.data
    
    # Products callbacks (including deposit for product flow and bulk purchase)
    if data in ["refresh_products", "close_products", "back_to_products"] or \
       data.startswith("product_") or data.startswith("buy_") or data.startswith("confirm_buy_") or \
       data.startswith("quick_deposit_") or data.startswith("deposit_for_product_") or \
       data.startswith("proddeposit_") or data.startswith("check_proddeposit_") or \
       data.startswith("confirm_bulk_"):
        await products_callback(update, context)
    
    # Orders callbacks
    elif data == "close_orders" or data.startswith("order_"):
        await orders_callback(update, context)
    
    # Game callbacks
    elif data in ["roll_dice", "close_game"]:
        await minigame_callback(update, context)
    
    # Deposit callbacks
    elif data in ["show_deposit", "close_balance", "cancel_deposit", "deposit_custom"] or \
         data.startswith("deposit_") or data.startswith("check_deposit_"):
        await deposit_callback(update, context)
    
    # Admin callbacks
    elif data.startswith("admin_"):
        await admin_callback(update, context)
    
    else:
        await query.answer()

async def error_handler(update: Update, context):
    """Handle errors"""
    logger.error(f"Exception while handling an update: {context.error}")
    
    if update and update.effective_user:
        try:
            await context.bot.send_message(
                chat_id=update.effective_user.id,
                text="❌ Đã xảy ra lỗi. Vui lòng thử lại sau."
            )
        except:
            pass

async def post_init(application):
    """Post initialization - start payment monitor"""
    global payment_monitor
    
    # Start payment monitor
    payment_monitor = PaymentMonitor(bot=application.bot)
    asyncio.create_task(payment_monitor.run())
    
    # # Notify admin that bot started
    # try:
    #     await application.bot.send_message(
    #         chat_id=ADMIN_ID,
    #         text="🤖 <b>Bot đã khởi động!</b>\n\n"
    #              "✅ Tất cả handlers đã sẵn sàng\n"
    #              "💳 Payment monitor đang chạy",
    #         parse_mode='HTML'
    #     )
    # except:
    #     pass
    
    logger.info("Bot started successfully!")

def main():
    """Main function"""
    # Initialize database
    db.init_db()
    
    # Create application
    application = Application.builder().token(BOT_TOKEN).post_init(post_init).build()
    
    # Add command handlers
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("products", products_command))
    application.add_handler(CommandHandler("orders", orders_command))
    application.add_handler(CommandHandler("minigame", minigame_command))
    application.add_handler(CommandHandler("support", support_command))
    application.add_handler(CommandHandler("balance", balance_command))
    application.add_handler(CommandHandler("deposit", deposit_command))
    application.add_handler(CommandHandler("admin", admin_command))
    application.add_handler(CommandHandler("addproduct", addproduct_command))
    
    # Add callback query handler
    application.add_handler(CallbackQueryHandler(callback_router))
    
    # Add message handler for menu buttons and states
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_message_handler))
    
    # Add error handler
    application.add_error_handler(error_handler)
    
    # Run bot
    logger.info("Starting bot...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
