# Integración básica con Google Calendar usando OAuth (credentials.json requerido)
import os
import pickle
from googleapiclient.discovery import build
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request

SCOPES = ['https://www.googleapis.com/auth/calendar']

def get_service():
    creds = None
    if os.path.exists('token.pickle'):
        with open('token.pickle', 'rb') as token:
            creds = pickle.load(token)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists('credentials.json'):
                raise FileNotFoundError('credentials.json no encontrado en la raíz del proyecto.')
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        with open('token.pickle', 'wb') as token:
            pickle.dump(creds, token)
    service = build('calendar', 'v3', credentials=creds)
    return service

def crear_evento(business_name, service_name, fecha_iso, duration_minutes, cliente_nombre):
    service = get_service()
    # fecha_iso: 'YYYY-MM-DDTHH:MM:SS'
    start_time = fecha_iso
    # compute end
    from datetime import datetime, timedelta
    dt = datetime.fromisoformat(fecha_iso)
    end = dt + timedelta(minutes=duration_minutes or 60)
    end_iso = end.isoformat()
    evento = {
        'summary': f'Cita: {business_name} - {service_name} ({cliente_nombre})',
        'start': {'dateTime': start_time, 'timeZone': 'Europe/Madrid'},
        'end': {'dateTime': end_iso, 'timeZone': 'Europe/Madrid'},
        'reminders': {'useDefault': True}
    }
    event = service.events().insert(calendarId='primary', body=evento).execute()
    return event.get('id')
