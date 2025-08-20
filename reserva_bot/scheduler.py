# Scheduler para recordatorios: APScheduler BackgroundScheduler
from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime, timedelta
import db, whatsapp
import threading

scheduler = BackgroundScheduler()
_started = False

def start_scheduler():
    global _started
    if _started:
        return
    scheduler.start()
    _started = True

def schedule_reminder_job(reservation_id, run_at_dt, client_phone, business_name, service_name, dt_str):
    # run_at_dt: datetime object (UTC or local consistent with stored)
    def job():
        try:
            text = f'Recordatorio: tienes una cita en {business_name} para {service_name} el {dt_str}.'
            whatsapp.send_whatsapp(client_phone, text)
            db.mark_reminder_sent(reservation_id)
        except Exception as e:
            print('Error enviando recordatorio:', e)
    scheduler.add_job(job, 'date', run_date=run_at_dt, id=f'rem-{reservation_id}-{int(run_at_dt.timestamp())}', replace_existing=True)
