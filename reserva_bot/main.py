from fastapi import FastAPI, Form, Request
from fastapi.responses import PlainTextResponse
import db, ia, whatsapp, google_calendar, scheduler
from dotenv import load_dotenv
import os, json
from datetime import datetime, timedelta

load_dotenv()
app = FastAPI()

@app.on_event('startup')
def startup():
    db.init_db()
    scheduler.start_scheduler()
    # programar recordatorios pendientes
    pending = db.get_pending_reminders()
    for r in pending:
        reservation_id, client_id, business_id, datetime_iso, reminder_sent = r
        # obtener datos
        client_phone = db.get_client_phone(client_id)
        business = db.get_business(business_id)
        # buscaremos service_id y nombre (simplificamos)
        # Para evitar complejidad extra, leer la fila directamente
        # WARNING: Esta carga es básica: adaptar en producción.
        from datetime import datetime as dt
        dt_obj = dt.fromisoformat(datetime_iso)
        run_at = dt_obj - timedelta(hours=1)
        if run_at > dt.now():
            scheduler.schedule_reminder_job(reservation_id, run_at, client_phone, business['name'], 'servicio', datetime_iso)

@app.post('/webhook')
async def whatsapp_webhook(From: str = Form(...), Body: str = Form(...)):
    phone = From.replace('whatsapp:', '')
    text = Body.strip()
    # Detectar intención
    intent = ia.detect_intent(text)
    # revisar estado conversacional
    convo = db.get_convo(phone)
    if convo and convo['step']:
        # flujo de reserva paso a paso
        step = convo['step']
        data = convo['data'] or {}
        if step == 'ask_service':
            # buscar servicio en business simple: asumimos business_id=1 para pruebas
            data['service_name'] = text
            db.set_convo(phone, 'ask_name', data)
            whatsapp.send_whatsapp(phone, 'Perfecto. ¿Cuál es tu nombre, por favor?')
            return PlainTextResponse('ok')
        if step == 'ask_name':
            data['client_name'] = text
            db.set_convo(phone, 'ask_date', data)
            whatsapp.send_whatsapp(phone, 'Gracias. ¿Qué fecha quieres? (formato YYYY-MM-DD)')
            return PlainTextResponse('ok')
        if step == 'ask_date':
            # validar fecha
            try:
                fecha = datetime.fromisoformat(text)
                data['date'] = text
                db.set_convo(phone, 'ask_time', data)
                whatsapp.send_whatsapp(phone, 'Perfecto. ¿A qué hora? (HH:MM, 24h)')
            except Exception:
                whatsapp.send_whatsapp(phone, 'Formato de fecha inválido. Usa YYYY-MM-DD. Inténtalo de nuevo.')
            return PlainTextResponse('ok')
        if step == 'ask_time':
            # compone fecha+hora ISO
            data['time'] = text
            # guardar cliente y reserva
            client_name = data.get('client_name')
            service_name = data.get('service_name')
            date_str = data.get('date')
            time_str = data.get('time')
            try:
                dt_iso = datetime.fromisoformat(date_str + 'T' + time_str + ':00').isoformat()
            except Exception:
                whatsapp.send_whatsapp(phone, 'Hora inválida. Usa HH:MM en formato 24h.')
                return PlainTextResponse('ok')
            # Simplificación: business_id=1, service_id=NULL (en pruebas)
            client_id = db.get_or_create_client(client_name, phone)
            reservation_id = db.save_reservation(client_id, 1, None, dt_iso, google_event_id=None)
            # Crear evento en Google Calendar (si credentials.json existe)
            try:
                event_id = google_calendar.crear_evento('Negocio de prueba', service_name, dt_iso, 60, client_name)
            except Exception as e:
                event_id = None
                print('No se creó evento en Google Calendar:', e)
            # actualizar google_event_id
            # simplificación: not updating DB with event_id in this template
            whatsapp.send_whatsapp(phone, f'Reservado ✅. Tu cita en {service_name} está agendada para {date_str} a las {time_str}. Te enviaré un recordatorio 1 hora antes.')
            db.clear_convo(phone)
            # programar recordatorio 1 hora antes
            run_at = datetime.fromisoformat(dt_iso) - timedelta(hours=1)
            if run_at > datetime.now():
                scheduler.schedule_reminder_job(reservation_id, run_at, phone, 'Negocio de prueba', service_name, dt_iso)
            return PlainTextResponse('ok')

    # si no hay conversación en curso
    if intent == 'reservar':
        # iniciar flujo
        db.set_convo(phone, 'ask_service', {})
        whatsapp.send_whatsapp(phone, '¿Qué servicio te interesa? (ej: corte de pelo, cena, consulta médica)')
        return PlainTextResponse('ok')
    else:
        # respuesta IA normal
        answer = ia.generate_answer(intent, text)
        whatsapp.send_whatsapp(phone, answer)
        return PlainTextResponse('ok')
