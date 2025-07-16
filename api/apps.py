import threading
import requests
from django.apps import AppConfig
from django.conf import settings


class ApiConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'api'

    def ready(self):
        if settings.APP_ENVIRONMENT == 'production' and settings.KEEP_SERVER_AWAKE:
            def keep_server_awake():
                def send_request():
                    try:
                        url = settings.APP_URL  # Use the URL from settings
                        response = requests.get(url)
                        print(f"Pinged {url}, Status Code: {response.status_code}")
                    except Exception as e:
                        print(f"Error pinging server: {e}")
                    finally:
                        threading.Timer(45, send_request).start()

                send_request()

            keep_server_awake()
