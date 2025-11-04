import threading
import requests
from django.apps import AppConfig
from django.conf import settings
from datetime import datetime, time
import pytz  # For timezone handling


class ApiConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'api'

    wat_timezone = pytz.timezone('Africa/Lagos')  # WAT (UTC+1)
    current_time = datetime.now(wat_timezone).time()
    # current_time = time(0, 0)

    # Define the silent window (12:00 AM - 2:00 AM WAT)
    silent_start = time(0, 0)  # 12:00 AM
    silent_end = time(2, 0)  # 2:00 AM
    # run_script = silent_start <= current_time <= silent_end
    run_script = current_time > silent_end

    def ready(self):
        loop_time = settings.LOOP_TIME

        if settings.APP_ENVIRONMENT == 'production' and settings.KEEP_SERVER_AWAKE and self.run_script:
            def keep_server_awake():
                def send_request():
                    try:
                        url = settings.APP_URL  # Use the URL from settings
                        response = requests.get(url)
                        print(f"Pinged {url}, Status Code: {response.status_code}")
                    except Exception as e:
                        print(f"Error pinging server: {e}")
                    finally:
                        threading.Timer(loop_time, send_request).start()

                send_request()

            keep_server_awake()
