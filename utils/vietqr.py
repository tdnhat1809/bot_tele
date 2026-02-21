"""VietQR utilities for generating payment QR codes"""
import urllib.parse
from config import BANK_CODE, ACCOUNT_NUMBER, ACCOUNT_NAME

def generate_vietqr_url(amount, content):
    """
    Generate VietQR URL for payment
    
    Args:
        amount: Amount to pay (in VND)
        content: Payment content/description
    
    Returns:
        QR code image URL
    """
    # VietQR API format
    # https://img.vietqr.io/image/{bank_code}-{account_number}-{template}.png?amount={amount}&addInfo={content}&accountName={name}
    
    template = "compact2"  # compact, compact2, qr_only, print
    
    # URL encode the content
    encoded_content = urllib.parse.quote(content)
    encoded_name = urllib.parse.quote(ACCOUNT_NAME)
    
    qr_url = (
        f"https://img.vietqr.io/image/{BANK_CODE}-{ACCOUNT_NUMBER}-{template}.png"
        f"?amount={int(amount)}&addInfo={encoded_content}&accountName={encoded_name}"
    )
    
    return qr_url

def generate_deposit_content(telegram_id, amount):
    """
    Generate unique deposit content for tracking
    
    Args:
        telegram_id: User's Telegram ID
        amount: Deposit amount
    
    Returns:
        Unique content string for bank transfer
    """
    # Format: NAP {telegram_id}
    # Keep it simple for easy matching
    return f"NAP {telegram_id}"

def get_payment_info(amount, telegram_id):
    """
    Get full payment information
    
    Returns:
        dict with bank info, amount, content, and QR URL
    """
    content = generate_deposit_content(telegram_id, amount)
    qr_url = generate_vietqr_url(amount, content)
    
    return {
        'bank_name': 'Techcombank',
        'bank_code': BANK_CODE,
        'account_number': ACCOUNT_NUMBER,
        'account_name': ACCOUNT_NAME,
        'amount': amount,
        'content': content,
        'qr_url': qr_url
    }
