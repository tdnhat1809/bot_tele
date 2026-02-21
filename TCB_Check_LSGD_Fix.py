import requests
import re
import hashlib
import base64
import random
import string
import json
import time
import os
from datetime import datetime, timedelta
from urllib.parse import urlencode, urlparse, parse_qs
import html

USERNAME = '0328717396'   # Tên đăng nhập
PASSWORD = 'Mnhat18092007!'    # Mật khẩu
ACCOUNT_NUMBER = '9328717396'  # Số tài khoản 

SESSION_FILE = 'techcombank_session.json'

class TechcombankAPI:
    def __init__(self):
        self.session = requests.Session()
        self.access_token = None
        self.refresh_token = None
        self.token_expiry = None
        self.arrangement_id = None
        self.xsrf_token = None
        
        self.base_headers = {
            'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36',
            'accept': 'application/json',
            'accept-encoding': 'gzip, deflate, br, zstd',
            'accept-language': 'vi,fr-FR;q=0.9,fr;q=0.8,en-US;q=0.7,en;q=0.6',
            'sec-ch-ua': '"Chromium";v="142", "Google Chrome";v="142", "Not_A Brand";v="99"',
            'sec-ch-ua-mobile': '?0',
            'sec-ch-ua-platform': '"Windows"',
            'sec-fetch-dest': 'empty',
            'sec-fetch-mode': 'cors',
            'sec-fetch-site': 'same-origin',
            'referer': 'https://onlinebanking.techcombank.com.vn/',
            'priority': 'u=1, i'
        }
        
        self.load_session()
    
    def get_xsrf_token(self):
        """Lấy XSRF token từ cookies"""
        xsrf = self.session.cookies.get('XSRF-TOKEN')
        if xsrf:
            self.xsrf_token = xsrf
        return xsrf
    
    def get_headers(self, header_type='api'):
        headers = self.base_headers.copy()
        
        if header_type == 'html':
            headers['accept'] = 'text/html,application/xhtml+xml,application/xml;q=0.9,image/*,*/*;q=0.8'
            headers['content-type'] = 'application/x-www-form-urlencoded'
        elif header_type == 'auth':
            headers['content-type'] = 'application/x-www-form-urlencoded'
            headers['origin'] = 'https://identity-tcb.techcombank.com.vn'
        elif header_type == 'refresh':
            headers['content-type'] = 'application/x-www-form-urlencoded'
            headers['origin'] = 'https://onlinebanking.techcombank.com.vn'
            headers['sec-fetch-site'] = 'same-site'
        elif header_type == 'sync':
            headers['content-type'] = 'application/json'
            headers['origin'] = 'https://onlinebanking.techcombank.com.vn'
        
        if self.access_token and header_type in ['api', 'sync']:
            headers['authorization'] = f'Bearer {self.access_token}'
        
        if self.xsrf_token and header_type in ['api', 'sync']:
            headers['x-xsrf-token'] = self.xsrf_token
        
        return headers
    
    def save_session(self):
        session_data = {
            'access_token': self.access_token,
            'refresh_token': self.refresh_token,
            'token_expiry': self.token_expiry,
            'arrangement_id': self.arrangement_id,
            'xsrf_token': self.xsrf_token,
            'cookies': self.session.cookies.get_dict(),
            'timestamp': time.time()
        }
        with open(SESSION_FILE, 'w') as f:
            json.dump(session_data, f)
        print("✓ Đã lưu phiên đăng nhập")
    
    def load_session(self):
        if os.path.exists(SESSION_FILE):
            try:
                with open(SESSION_FILE, 'r') as f:
                    session_data = json.load(f)
                
                if time.time() - session_data['timestamp'] < 600:
                    self.access_token = session_data.get('access_token')
                    self.refresh_token = session_data.get('refresh_token')
                    self.token_expiry = session_data.get('token_expiry')
                    self.arrangement_id = session_data.get('arrangement_id')
                    self.xsrf_token = session_data.get('xsrf_token')
                    self.session.cookies.update(session_data['cookies'])
                    print("✓ Đã tải phiên đăng nhập cũ")
                    return True
                else:
                    print("✗ Phiên đăng nhập đã hết hạn")
                    self.refresh_token = session_data.get('refresh_token')
                    if self.refresh_token and self.do_refresh_token():
                        return True
                    if os.path.exists(SESSION_FILE):
                        os.remove(SESSION_FILE)
            except:
                pass
        return False
    
    def do_refresh_token(self):
        """Làm mới access token"""
        if not self.refresh_token:
            return False
        
        try:
            print("⟳ Đang làm mới access token...")
            
            headers = {
                'Accept': '*/*',
                'Accept-Encoding': 'gzip, deflate, br',
                'Accept-Language': 'en-US,en;q=0.9,vi;q=0.8',
                'Connection': 'keep-alive',
                'Content-type': 'application/x-www-form-urlencoded',
                'Host': 'identity-tcb.techcombank.com.vn',
                'Origin': 'https://onlinebanking.techcombank.com.vn',
                'Referer': 'https://onlinebanking.techcombank.com.vn/',
                'Sec-Fetch-Dest': 'empty',
                'Sec-Fetch-Mode': 'cors',
                'Sec-Fetch-Site': 'same-site',
                'User-Agent': self.base_headers['user-agent'],
                'sec-ch-ua': self.base_headers['sec-ch-ua'],
                'sec-ch-ua-mobile': '?0',
                'sec-ch-ua-platform': '"Windows"',
            }
            
            data = {
                'grant_type': 'refresh_token',
                'client_id': 'tcb-web-client',
                'refresh_token': self.refresh_token,
            }
            
            response = self.session.post(
                'https://identity-tcb.techcombank.com.vn/auth/realms/backbase/protocol/openid-connect/token',
                data=data,
                headers=headers,
                timeout=15
            )
            
            if response.status_code != 200:
                return False
            
            result = response.json()
            
            if 'access_token' in result:
                self.access_token = result['access_token']
                self.refresh_token = result.get('refresh_token', self.refresh_token)
                self.token_expiry = time.time() + result.get('expires_in', 300)
                self.get_xsrf_token()
                self.save_session()
                print("✓ Làm mới access token thành công!")
                return True
            
            return False
            
        except Exception as e:
            return False
    
    def ensure_token_valid(self):
        """Đảm bảo token còn hạn - tự động refresh nếu cần"""
        if not self.access_token:
            return False
        
        # Refresh token nếu còn dưới 60 giây
        if self.token_expiry and time.time() > self.token_expiry - 60:
            return self.do_refresh_token()
        
        return True
    
    def sync_arrangements(self):
        """Đồng bộ arrangements để lấy arrangement_id"""
        try:
            headers = {
                'Accept': '*/*',
                'Accept-Encoding': 'gzip, deflate, br',
                'Accept-Language': 'en-US,en;q=0.9,vi;q=0.8',
                'Connection': 'keep-alive',
                'Host': 'onlinebanking.techcombank.com.vn',
                'Referer': 'https://onlinebanking.techcombank.com.vn/',
                'Sec-Fetch-Dest': 'empty',
                'Sec-Fetch-Mode': 'cors',
                'Sec-Fetch-Site': 'same-site',
                'User-Agent': self.base_headers['user-agent'],
                'Authorization': f'Bearer {self.access_token}',
                'sec-ch-ua': self.base_headers['sec-ch-ua'],
                'sec-ch-ua-mobile': '?0',
                'sec-ch-ua-platform': '"Windows"'
            }
            
            url = 'https://onlinebanking.techcombank.com.vn/api/arrangement-manager/client-api/v2/productsummary/context/arrangements?businessFunction=Product%20Summary&resourceName=Product%20Summary&privilege=view'
            
            response = self.session.get(url, headers=headers, timeout=15)
            
            if response.status_code == 200:
                result = response.json()
                if result and len(result) > 0:
                    self.arrangement_id = result[0].get('id')
                    return True
            return False
        except Exception as e:
            return False
    
    def refresh_transactions_cache(self):
        """Làm mới cache giao dịch - BẮT BUỘC gọi trước khi lấy transactions"""
        try:
            headers = self.get_headers('sync')
            
            payload = {
                "externalArrangementIds": [ACCOUNT_NUMBER]
            }
            
            url = "https://onlinebanking.techcombank.com.vn/api/sync-dis/client-api/v1/transactions/refresh/arrangements"
            
            response = self.session.post(url, json=payload, headers=headers, timeout=15)
            
            return True
        except Exception as e:
            return True
    
    def check_login_error(self, html_text):
        error_patterns = [
            r'<span class="d-block message-title">([^<]+)</span>',
            r'<span class="kc-feedback-text">([^<]+)</span>'
        ]
        
        for pattern in error_patterns:
            error_match = re.search(pattern, html_text)
            if error_match:
                error_text = error_match.group(1).strip()
                if 'Yêu cầu bị từ chối' in error_text or 'denied' in error_text.lower():
                    return None
                return error_text
        
        return None
    
    def login(self):
        print("=" * 60)
        print("BẮT ĐẦU ĐĂNG NHẬP")
        print("=" * 60)
        
        try:
            verifier = ''.join(random.choices(string.ascii_letters + string.digits, k=60))
            challenge = base64.urlsafe_b64encode(
                hashlib.sha256(verifier.encode()).digest()
            ).decode().rstrip('=')
            
            auth_url = (
                f"https://identity-tcb.techcombank.com.vn/auth/realms/backbase/protocol/openid-connect/auth"
                f"?response_type=code&client_id=tcb-web-client"
                f"&state=RnIyRWxKVk1md1FnUm5uYUJSdFRrQmNQbjBnMzlxZEZ2allwZHV6OGQ0anhS"
                f"&redirect_uri=https%3A%2F%2Fonlinebanking.techcombank.com.vn%2Fredirect"
                f"&scope=openid&code_challenge={challenge}&code_challenge_method=S256"
                f"&nonce=RnIyRWxKVk1md1FnUm5uYUJSdFRrQmNQbjBnMzlxZEZ2allwZHV6OGQ0anhS"
                f"&ui_locales=vi"
            )
            
            print("\n[1/7] Khởi tạo phiên đăng nhập...")
            response = self.session.get(auth_url, headers=self.get_headers())
            
            print("[2/7] Lấy form đăng nhập...")
            match = re.search(r'<form[^>]*id="kc-form-login"[^>]*action="([^"]+)"', response.text)
            if not match:
                raise Exception("Không tìm thấy form đăng nhập")
            
            action_url = html.unescape(match.group(1))
            query_params = parse_qs(urlparse(action_url).query)
            
            print("[3/7] Gửi thông tin đăng nhập...")
            login_data = {
                'session_code': query_params.get('session_code', [''])[0],
                'execution': query_params.get('execution', [''])[0],
                'client_id': query_params.get('client_id', [''])[0],
                'tab_id': query_params.get('tab_id', [''])[0],
                'kc_locale': query_params.get('kc_locale', [''])[0],
                'username': USERNAME,
                'password': PASSWORD,
                'threatMetrixBrowserType': 'DESKTOP_BROWSER'
            }
            
            response = self.session.post(action_url, data=login_data, headers=self.get_headers('html'))
            
            error_msg = self.check_login_error(response.text)
            if error_msg:
                raise Exception(f"Lỗi đăng nhập: {error_msg}")
            
            print("[4/7] Đợi xác nhận OTP...")
            match = re.search(r'<form[^>]*action="([^"]+)"', response.text)
            if not match:
                raise Exception("Không tìm thấy form xác nhận OTP")
            
            otp_url = html.unescape(match.group(1))
            
            start_time = time.time()
            confirmed_url = None
            
            while time.time() - start_time < 30:
                response = self.session.post(
                    otp_url,
                    data="oob-authn-action=confirmation-poll",
                    headers=self.get_headers('auth')
                )
                
                if response.status_code == 200:
                    try:
                        data = response.json()
                        
                        if data.get('status') == 'CONFIRMED':
                            confirmed_url = data['actionUrl']
                            break
                        
                        if data.get('status') == 'PENDING' and data.get('actionUrl'):
                            otp_url = data['actionUrl']
                    except:
                        pass
                
                time.sleep(2)
            
            if not confirmed_url:
                raise Exception("Hết thời gian chờ xác nhận OTP")
            
            print("[5/7] Hoàn tất xác nhận...")
            response = self.session.post(
                confirmed_url,
                data="oob-authn-action=confirmation-continue",
                headers=self.get_headers('auth'),
                allow_redirects=False
            )
            
            redirect_url = response.headers.get('location')
            if not redirect_url:
                raise Exception("Không nhận được redirect URL")
            
            print("[6/7] Theo dõi redirect...")
            self.session.get(redirect_url, headers=self.get_headers('html'))
            
            print("[7/7] Lấy access token...")
            code = parse_qs(urlparse(redirect_url).query).get('code', [None])[0]
            if not code:
                raise Exception("Không nhận được authorization code")
            
            token_data = {
                'grant_type': 'authorization_code',
                'code': code,
                'redirect_uri': 'https://onlinebanking.techcombank.com.vn/redirect',
                'code_verifier': verifier,
                'client_id': 'tcb-web-client',
                'ui_locales': 'vi'
            }
            
            response = self.session.post(
                "https://identity-tcb.techcombank.com.vn/auth/realms/backbase/protocol/openid-connect/token",
                data=token_data,
                headers=self.get_headers('auth')
            )
            
            if response.status_code != 200:
                raise Exception(f"Lỗi lấy token: {response.status_code}")
            
            token_response = response.json()
            self.access_token = token_response['access_token']
            self.refresh_token = token_response['refresh_token']
            self.token_expiry = time.time() + token_response.get('expires_in', 300)
            
            self.get_xsrf_token()
            self.sync_arrangements()
            
            self.save_session()
            print("✓ Đăng nhập thành công!\n")
            return True
            
        except Exception as e:
            print(f"\n✗ Đăng nhập thất bại: {str(e)}\n")
            return False
    
    def is_logged_in(self):
        if not self.access_token:
            return False
        
        if not self.ensure_token_valid():
            return False
        
        url = (
            "https://onlinebanking.techcombank.com.vn/api/arrangement-manager/client-api/v2/"
            "productsummary/context/arrangements"
            "?businessFunction=Product%20Summary&resourceName=Product%20Summary&privilege=view"
        )
        
        response = self.session.get(url, headers=self.get_headers('api'))
        
        if response.status_code == 401:
            if self.do_refresh_token():
                return True
            return False
        
        return response.status_code == 200
    
    def get_arrangements(self):
        url = (
            "https://onlinebanking.techcombank.com.vn/api/arrangement-manager/client-api/v2/"
            "productsummary/context/arrangements"
            "?businessFunction=Product%20Summary&resourceName=Product%20Summary&privilege=view"
        )
        
        response = self.session.get(url, headers=self.get_headers('api'))
        
        if response.status_code != 200:
            return None
        
        data = response.json()
        
        if isinstance(data, list):
            accounts = data
        else:
            accounts = data.get('productSummaryItems', [])
        
        return accounts
    
    def print_transactions(self, arrangement_id=None, account_name='Tất cả tài khoản', size=50):
        # Đảm bảo token còn hạn
        self.ensure_token_valid()
        
        # Làm mới cache giao dịch
        print("  → Refresh cache giao dịch...")
        self.refresh_transactions_cache()
        
        # Đồng bộ arrangements
        print("  → Đồng bộ arrangements...")
        self.sync_arrangements()
        
        params = {
            'from': 0,
            'size': size,
            'orderBy': 'bookingDate',
            'direction': 'DESC'
        }
        
        if arrangement_id:
            params['arrangementId'] = arrangement_id
        
        url = f"https://onlinebanking.techcombank.com.vn/api/transaction-manager/client-api/v2/transactions?{urlencode(params)}"
        
        response = self.session.get(url, headers=self.get_headers('api'))
        
        if response.status_code != 200:
            print(f"✗ Lỗi lấy giao dịch: {response.status_code}")
            return
        
        transactions = response.json()
        
        if isinstance(transactions, list):
            trans_list = transactions
        else:
            trans_list = transactions.get('content', [])
        
        print(f"\n{'='*80}")
        print(f"TÀI KHOẢN: {account_name}")
        print(f"{'='*80}")
        
        if not trans_list:
            print("Không có giao dịch nào")
            return
        
        print(f"Tổng số: {len(trans_list)} giao dịch\n")
        
        for idx, trans in enumerate(trans_list, 1):
            date = trans.get('bookingDate', 'N/A')
            description = trans.get('description', 'N/A')
            
            amount_data = trans.get('transactionAmountCurrency', {})
            amount = amount_data.get('amount', 0)
            
            try:
                amount = float(amount)
            except (ValueError, TypeError):
                amount = 0
            
            currency = amount_data.get('currencyCode', 'VND')
            credit_debit = trans.get('creditDebitIndicator', 'N/A')
            
            sign = '+' if credit_debit == 'CRDT' else '-'
            
            print(f"{idx}. [{date}] {description}")
            print(f"   {sign}{amount:,.0f} {currency}")
            print()
    
    def show_all_transactions(self, size=50):
        print("\n" + "=" * 80)
        print("LẤY DANH SÁCH TÀI KHOẢN")
        print("=" * 80)
        
        accounts = self.get_arrangements()
        
        if not accounts:
            print("✗ Không tìm thấy tài khoản")
            return
        
        print(f"\n✓ Tìm thấy {len(accounts)} tài khoản\n")
        
        for idx, account in enumerate(accounts, 1):
            print(f"{idx}. {account.get('name', 'N/A')} ({account.get('productKindName', 'N/A')})")
            print(f"   Số dư: {account.get('bookedBalance', 'N/A'):,.0f} VND")
        
        print("\n" + "=" * 80)
        print("LỊCH SỬ GIAO DỊCH")
        print("=" * 80)
        
        for account in accounts:
            arrangement_id = account.get('id')
            account_name = account.get('name', 'Unknown')
            
            if arrangement_id:
                self.print_transactions(arrangement_id, account_name, size)

def main():
    api = TechcombankAPI()
    
    # Đăng nhập lần đầu
    if not api.is_logged_in():
        print("Cần đăng nhập mới\n")
        if not api.login():
            return
    else:
        print("✓ Đã đăng nhập sẵn\n")
        if not api.arrangement_id:
            api.sync_arrangements()
        if not api.xsrf_token:
            api.get_xsrf_token()
    
    print("\n" + "=" * 80)
    print("BẮT ĐẦU VÒNG LẶP KIỂM TRA GIAO DỊCH")
    print("Kiểm tra mỗi 10 giây - Nhấn Ctrl+C để dừng")
    print("=" * 80 + "\n")
    
    iteration = 0
    while True:
        try:
            iteration += 1
            print(f"\n{'═' * 80}")
            print(f"[Lần kiểm tra #{iteration}] - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"{'═' * 80}")
            
            # Đảm bảo token còn hạn (tự động refresh nếu cần)
            api.ensure_token_valid()
            
            # Kiểm tra đăng nhập
            if not api.is_logged_in():
                print("⚠ Mất phiên đăng nhập, đang đăng nhập lại...")
                if not api.login():
                    print("✗ Không thể đăng nhập lại, chờ 10s...")
                    time.sleep(10)
                    continue
            
            # Hiển thị giao dịch
            api.show_all_transactions(size=20)
            
            print(f"\n⏳ Chờ 10 giây để kiểm tra lại...")
            print("─" * 80)
            time.sleep(10)
            
        except KeyboardInterrupt:
            print("\n\n✓ Đã dừng chương trình")
            break
        except Exception as e:
            print(f"\n✗ Lỗi: {e}")
            import traceback
            traceback.print_exc()
            print("⏳ Chờ 10 giây trước khi thử lại...")
            time.sleep(10)

if __name__ == "__main__":
    main()