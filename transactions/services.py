import requests
from django.conf import settings
import datetime

app_env = settings.APP_ENVIRONMENT


class PaymentService:
    app_url = settings.APP_URL
    paystack_base_url = settings.PAYSTACK_BASE_URL
    flutterwave_base_url = settings.FLUTTERWAVE_BASE_URL

    def __init__(self):
        self.paystack_secret_key = settings.PAYSTACK_SECRET_KEY
        self.flutterwave_secret_key = settings.FLUTTERWAVE_SECRET_KEY
        self.paystack_headers = {
            "Authorization": f'Bearer {self.paystack_secret_key}',  # Ensure correct format
            "Content-Type": "application/json",
        }
        self.flutterwave_headers = {
            "Authorization": f'Bearer {self.flutterwave_secret_key}',  # Ensure correct format
        }

    def initialize_paystack(self, payload):
        url = f"{self.paystack_base_url}/transaction/initialize"
        response = requests.post(url, json=payload, headers=self.paystack_headers)
        if response.status_code == 200:
            return response.json()
        else:
            raise Exception(f"Paystack error: {response.json().get('message')}")

    def initialize_flutterwave(self, payload):
        url = f"{self.flutterwave_base_url}/payments"
        access_code = datetime.datetime.now().strftime('%Y%m%d%H%M%S')
        reference = f'TXN-{access_code}'
        custom_payload = {
            'tx_ref': reference,
            'amount': payload['amount'],
            'redirect_url': f'{self.app_url}/api/transactions/service/payment-callback',
            'customer': {
                'email': payload['email']
            }
        }
        response = requests.post(url, json=custom_payload, headers=self.flutterwave_headers)
        if response.status_code == 200:
            copy_response = response.json().copy()
            copy_response['data']['reference'] = reference
            copy_response['data']['access_code'] = access_code
            copy_response['data']['authorization_url'] = copy_response['data']['link']
            return copy_response
        else:
            raise Exception(f"Paystack error: {response.json().get('message')}")

    def initialize_transaction(self, payload):
        # Initialize Paystack transaction
        transaction_response = None
        if payload['payment_gateway'] == 'paystack':
            transaction_response = self.initialize_paystack(payload)
        elif payload['payment_gateway'] == 'flutterwave':
            transaction_response = self.initialize_flutterwave(payload)
        return transaction_response

    def verify_paystack_transaction(self, reference):
        url = f"{self.paystack_base_url}/transaction/verify/{reference}"
        response = requests.get(url, headers=self.paystack_headers)
        if response.status_code == 200:
            return response.json()
        else:
            raise Exception(f"Paystack error: {response.json().get('message')}")

    def verify_flutter_transaction(self, transaction_id):
        url = f"{self.flutterwave_base_url}/transactions/{transaction_id}/verify"
        response = requests.get(url, headers=self.flutterwave_headers)
        if response.status_code == 200:
            return response.json()
        else:
            raise Exception(f"Flutter error: {response.json().get('message')}")

    def initiate_paystack_transfer(self, amount, recipient_code, reason="Payment"):
        url = f"{self.paystack_base_url}/transfer"
        headers = self.paystack_headers
        payload = {
            "source": "balance",  # Deduct from Paystack balance
            "amount": amount * 100,  # Paystack uses kobo (multiply by 100)
            "recipient": recipient_code,
            "reason": reason
        }
        print('Paystack Transfer Payload:', payload)

        try:
            response = requests.post(url, headers=headers, json=payload)
            response_data = response.json()
            if app_env == 'development':
                print(f"Transfer initiated: {response_data}")
            response.raise_for_status()  # Raise HTTP errors
            return response_data
        except requests.exceptions.RequestException as e:
            if app_env == 'development':
                print(f"Error initiating transfer: {str(e)}")
            return {"status": False, "error": str(e)}

    def create_paystack_transfer_recipient(self, name, account_number, bank_code, currency="NGN"):
        url = f"{self.paystack_base_url}/transferrecipient"
        headers = self.paystack_headers
        payload = {
            "type": "nuban",  # Nigerian bank account
            "name": name,
            "account_number": account_number,
            "bank_code": bank_code,  # Get bank codes from Paystack API
            "currency": currency,
        }

        try:
            response = requests.post(url, headers=headers, json=payload)
            response_data = response.json()
            if app_env == 'development':
                print(f"Transfer recipient created: {response_data}")
            response.raise_for_status()
            return response_data
        except requests.exceptions.RequestException as e:
            return {"status": False, "error": str(e)}

    def finalize_transfer(self, transfer_code, otp):
        url = "https://api.paystack.co/transfer/finalize_transfer"
        headers = self.paystack_headers
        payload = {
            "transfer_code": transfer_code,
            "otp": otp,
        }

        try:
            response = requests.post(url, headers=headers, json=payload)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            return {"status": False, "error": str(e)}
