"""Payment monitor - Check bank transactions and auto credit users"""
import asyncio
import re
import time
import os
import sys
import hashlib
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from TCB_Check_LSGD_Fix import TechcombankAPI
import database as db
from config import ADMIN_ID

class PaymentMonitor:
    def __init__(self, bot=None):
        self.api = TechcombankAPI()
        self.bot = bot
        self.running = False
        self.check_interval = 15  # seconds
        self.max_retries = 3
        self.last_check_time = None
        self.last_check_status = None
        self.total_processed = 0
        
    async def notify_user(self, telegram_id, message):
        """Send notification to user"""
        if self.bot:
            try:
                await self.bot.send_message(
                    chat_id=telegram_id,
                    text=message,
                    parse_mode='HTML'
                )
            except Exception as e:
                self.log_event('error', f"Failed to notify user {telegram_id}", str(e))
    
    async def notify_admin(self, message):
        """Send notification to admin"""
        if self.bot:
            try:
                await self.bot.send_message(
                    chat_id=ADMIN_ID,
                    text=message,
                    parse_mode='HTML'
                )
            except Exception as e:
                self.log_event('error', f"Failed to notify admin", str(e))
    
    def log_event(self, log_type, message, details=None, trans_count=0):
        """Log event to database and console"""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        # Console log
        icons = {'check': '🔍', 'error': '❌', 'success': '✅', 'deposit': '💰', 'info': 'ℹ️'}
        icon = icons.get(log_type, '📝')
        print(f"[{timestamp}] {icon} {message}")
        if details:
            print(f"    └─ {details[:100]}")
        
        # Database log
        try:
            db.log_api_event(log_type, message, details, trans_count)
        except Exception as e:
            print(f"    └─ Failed to log to DB: {e}")
    
    def parse_deposit_content(self, description):
        """
        Parse transaction description to find deposit info
        Format: NAP {telegram_id}
        """
        patterns = [
            r'NAP\s*(\d{5,15})',
            r'nap\s*(\d{5,15})',
            r'Nap\s*(\d{5,15})',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, description, re.IGNORECASE)
            if match:
                return int(match.group(1))
        
        return None
    
    def generate_transaction_id(self, trans):
        """Generate unique transaction ID to avoid duplicates"""
        # Try to use API's transaction ID first
        api_trans_id = trans.get('id') or trans.get('transactionId') or trans.get('reference')
        
        if api_trans_id:
            return str(api_trans_id)
        
        # Fallback: create hash from transaction details
        booking_date = trans.get('bookingDate', '')
        description = trans.get('description', '')
        amount_data = trans.get('transactionAmountCurrency', {})
        amount = amount_data.get('amount', 0)
        
        # Create unique string
        unique_str = f"{booking_date}|{description}|{amount}"
        hash_id = hashlib.md5(unique_str.encode()).hexdigest()[:16]
        
        return f"{booking_date}_{hash_id}_{amount}"
    
    def get_transactions_with_retry(self):
        """Get transactions with retry logic"""
        for attempt in range(1, self.max_retries + 1):
            try:
                transactions = self._fetch_transactions()
                if transactions is not None:
                    return transactions
                    
                if attempt < self.max_retries:
                    wait_time = attempt * 2  # Exponential backoff: 2s, 4s, 6s
                    self.log_event('info', f"Retry {attempt}/{self.max_retries} in {wait_time}s...")
                    time.sleep(wait_time)
                    
            except Exception as e:
                self.log_event('error', f"Attempt {attempt} failed", str(e))
                if attempt < self.max_retries:
                    wait_time = attempt * 2
                    time.sleep(wait_time)
        
        self.log_event('error', f"All {self.max_retries} attempts failed")
        return []
    
    def _fetch_transactions(self):
        """Internal method to fetch transactions"""
        # Ensure logged in
        if not self.api.is_logged_in():
            self.log_event('info', "Session expired, logging in...")
            if not self.api.login():
                self.log_event('error', "Login failed")
                return None
        
        # Ensure token valid
        self.api.ensure_token_valid()
        
        # Refresh cache
        self.api.refresh_transactions_cache()
        
        # Get transactions
        from urllib.parse import urlencode
        
        params = {
            'from': 0,
            'size': 20,
            'orderBy': 'bookingDate',
            'direction': 'DESC'
        }
        
        url = f"https://onlinebanking.techcombank.com.vn/api/transaction-manager/client-api/v2/transactions?{urlencode(params)}"
        
        response = self.api.session.get(url, headers=self.api.get_headers('api'), timeout=30)
        
        if response.status_code != 200:
            self.log_event('error', f"API response: {response.status_code}")
            return None
        
        transactions = response.json()
        
        if isinstance(transactions, list):
            return transactions
        else:
            return transactions.get('content', [])
    
    async def process_transaction(self, trans):
        """Process a single transaction"""
        # Only process credit transactions (money in)
        if trans.get('creditDebitIndicator') != 'CRDT':
            return False
        
        description = trans.get('description', '')
        amount_data = trans.get('transactionAmountCurrency', {})
        amount = float(amount_data.get('amount', 0))
        booking_date = trans.get('bookingDate', '')
        
        # Generate unique transaction ID
        trans_id = self.generate_transaction_id(trans)
        
        # Check if already processed
        if db.is_transaction_processed(trans_id):
            return False
        
        # Log transaction
        db.log_transaction(trans_id, description, amount, 'CRDT', booking_date)
        
        # Try to parse deposit content
        telegram_id = self.parse_deposit_content(description)
        
        if telegram_id:
            # Find user
            user = db.get_user(telegram_id)
            
            if user:
                # Credit user balance
                db.update_user_balance(telegram_id, amount)
                
                # Mark transaction as processed
                db.mark_transaction_processed(trans_id)
                
                new_balance = db.get_user_balance(telegram_id)
                
                # Log success
                self.log_event('deposit', 
                    f"Credited {amount:,.0f}đ to user {telegram_id}",
                    f"New balance: {new_balance:,.0f}đ")
                
                # Notify user
                await self.notify_user(
                    telegram_id,
                    f"""✅ <b>NẠP TIỀN THÀNH CÔNG!</b>

💰 Số tiền: +{amount:,.0f}đ
💵 Số dư mới: {new_balance:,.0f}đ

Cảm ơn bạn đã sử dụng dịch vụ! ❤️"""
                )
                
                # Notify admin
                await self.notify_admin(
                    f"""💰 <b>GIAO DỊCH NẠP TIỀN</b>

👤 User: {user['first_name']} (ID: {telegram_id})
💵 Số tiền: +{amount:,.0f}đ
📝 Nội dung: {description[:50]}"""
                )
                
                self.total_processed += 1
                return True
            else:
                # User not found
                self.log_event('error', 
                    f"User not found: {telegram_id}",
                    f"Amount: {amount:,.0f}đ")
                    
                await self.notify_admin(
                    f"""⚠️ <b>GIAO DỊCH KHÔNG XÁC ĐỊNH</b>

💵 Số tiền: +{amount:,.0f}đ
📝 Nội dung: {description}
❓ Telegram ID {telegram_id} không tìm thấy trong hệ thống."""
                )
        
        return False
    
    async def check_once(self):
        """Check transactions once"""
        self.last_check_time = datetime.now()
        
        self.log_event('check', "Checking transactions...")
        
        transactions = self.get_transactions_with_retry()
        
        if not transactions:
            self.last_check_status = 'error'
            self.log_event('error', "No transactions fetched", "API may be down or login required")
            return 0
        
        self.last_check_status = 'success'
        self.log_event('success', f"Fetched {len(transactions)} transactions")
        
        processed_count = 0
        for trans in transactions:
            if await self.process_transaction(trans):
                processed_count += 1
        
        if processed_count > 0:
            self.log_event('info', f"Processed {processed_count} new deposits")
        
        return processed_count
    
    async def run(self):
        """Run payment monitor loop"""
        self.running = True
        self.log_event('info', "Payment monitor started", f"Check interval: {self.check_interval}s")
        
        while self.running:
            try:
                await self.check_once()
            except Exception as e:
                self.log_event('error', "Payment monitor error", str(e))
            
            await asyncio.sleep(self.check_interval)
    
    def stop(self):
        """Stop payment monitor"""
        self.running = False
        self.log_event('info', "Payment monitor stopped")
    
    def get_status(self):
        """Get current monitor status for admin panel"""
        return {
            'running': self.running,
            'last_check_time': self.last_check_time,
            'last_check_status': self.last_check_status,
            'total_processed': self.total_processed,
            'check_interval': self.check_interval
        }

# Standalone run
if __name__ == "__main__":
    import asyncio
    
    monitor = PaymentMonitor()
    
    async def main():
        await monitor.run()
    
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        monitor.stop()
