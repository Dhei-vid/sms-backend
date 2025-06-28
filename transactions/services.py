import requests
from django.conf import settings


class PaymentService:
    paystack_base_url = settings.PAYSTACK_BASE_URL

    def __init__(self):
        self.secret_key = settings.PAYSTACK_SECRET_KEY
        self.paystack_headers = {
            "Authorization": f'Bearer {self.secret_key}',  # Ensure correct format
            "Content-Type": "application/json",
        }

    def initialize_paystack(self, payload):
        url = f"{self.paystack_base_url}/transaction/initialize"
        response = requests.post(url, json=payload, headers=self.paystack_headers)
        if response.status_code == 200:
            return response.json()
        else:
            raise Exception(f"Paystack error: {response.json().get('message')}")

    def initialize_transaction(self, payload):
        # Initialize Paystack transaction
        transaction_response = None
        if payload['payment_gateway'] == 'paystack':
            transaction_response = self.initialize_paystack(payload)
        return transaction_response

    def verify_paystack_transaction(self, reference):
        url = f"{self.paystack_base_url}/transaction/verify/{reference}"
        response = requests.get(url, headers=self.paystack_headers)
        if response.status_code == 200:
            return response.json()
        else:
            raise Exception(f"Paystack error: {response.json().get('message')}")
