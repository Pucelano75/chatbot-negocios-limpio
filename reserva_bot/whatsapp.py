from twilio.rest import Client
import os
from dotenv import load_dotenv
load_dotenv()

account_sid = os.getenv('TWILIO_SID')
auth_token = os.getenv('TWILIO_AUTH')
TWILIO_WHATSAPP = os.getenv('TWILIO_WHATSAPP', 'whatsapp:+14155238886')

client = Client(account_sid, auth_token)

def send_whatsapp(phone_plain, text):
    # phone_plain debe estar sin prefijo 'whatsapp:' y con formato internacional (ej: +34...)
    to = f'whatsapp:{phone_plain}'
    message = client.messages.create(
        body=text,
        from_=TWILIO_WHATSAPP,
        to=to
    )
    return message.sid
