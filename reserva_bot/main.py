from fastapi import FastAPI, Form
from fastapi.responses import PlainTextResponse
import db, ia, whatsapp, google_calendar, scheduler
from dotenv import load_dotenv
import os, json
from datetime import datetime, timedelta

load_dotenv()
app = FastAPI()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_DIR = os.path.join(BASE_DIR, "config")

# Función para cargar negocio
def cargar_negocio(nombre):
    ruta = os.path.join(CONFIG_DIR, f"{nombre}.json")
    with open(ruta, "r", encoding="utf-8") as f:
        return json.load(f)

# Función para detectar tipo de mensaje general
def tipo_mensaje(text):
    text_lower = text.lower().strip()
    saludos = ["hola", "buenos días", "buenas tardes", "buenas noches", "hi", "hey"]
    despedidas = ["adiós", "hasta luego", "nos vemos", "chau"]
    
    if any(s in text_lower for s in saludos):
        return "saludo"
    if any(d in text_lower for d in despedidas):
        return "despedida"
    if "reservar" in text_lower or "cita" in text_lower:
        return "reservar"
    return "otro"

@app.on_event("startup")
def startup():
    db.init_db()
    scheduler.start_scheduler()
    # Programar recordatorios pendientes
    pending = db.get_pending_reminders()
    for r in pending:
        reservation_id, client_id, business_id, datetime_iso, reminder_sent = r
        client_phone = db.get_client_phone(client_id)
        business = db.get_business(business_id)
        dt_obj = datetime.fromisoformat(datetime_iso)
        run_at = dt_obj - timedelta(hours=1)
        if run_at > datetime.now():
            scheduler.schedule_reminder_job(
                reservation_id,
                run_at,
                client_phone,
                business["name"],
                "servicio",
                datetime_iso,
            )

@app.post("/webhook")
async def whatsapp_webhook(From: str = Form(...), Body: str = Form(...)):
    phone = From.replace("whatsapp:", "")
    text = Body.strip()

    # Cambiar negocio dinámicamente
    if text.lower().startswith("negocio:"):
        negocio_nombre = text.split(":", 1)[1].strip().lower()
        try:
            negocio_data = cargar_negocio(negocio_nombre)
            db.set_negocio_usuario(phone, negocio_nombre)
            whatsapp.send_whatsapp(phone, f"🤖 Cambié al negocio: {negocio_data['nombre']}")
        except Exception:
            whatsapp.send_whatsapp(phone, f"No encontré un negocio llamado '{negocio_nombre}'")
        return PlainTextResponse("ok")

    # Cargar negocio actual del usuario o por defecto
    negocio_usuario = db.get_negocio_usuario(phone) or os.getenv("NEGOCIO", "peluqueria")
    try:
        negocio_data = cargar_negocio(negocio_usuario)
    except Exception:
        whatsapp.send_whatsapp(phone, f"Error cargando configuración del negocio: {negocio_usuario}")
        return PlainTextResponse("ok")

    # Determinar tipo de mensaje
    mensaje_tipo = tipo_mensaje(text)

    # Saludos
    if mensaje_tipo == "saludo":
        db.clear_convo(phone)
        whatsapp.send_whatsapp(phone, "Hola 👋, ¿quieres reservar un servicio o solo preguntar algo?")
        return PlainTextResponse("ok")

    # Despedidas
    if mensaje_tipo == "despedida":
        db.clear_convo(phone)
        whatsapp.send_whatsapp(phone, "¡Hasta luego! Que tengas un buen día 😊")
        return PlainTextResponse("ok")

    convo = db.get_convo(phone)

    # Conversación de reserva
    if convo and convo["step"]:
        step = convo["step"]
        data = convo["data"] or {}

        if step == "ask_service":
            data["service_name"] = text
            db.set_convo(phone, "ask_name", data)
            whatsapp.send_whatsapp(phone, "Perfecto. ¿Cuál es tu nombre?")
            return PlainTextResponse("ok")

        if step == "ask_name":
            data["client_name"] = text
            db.set_convo(phone, "ask_date", data)
            whatsapp.send_whatsapp(phone, f"Gracias. ¿Qué fecha quieres? (ej: {datetime.now().strftime('%Y-%m-%d')})")
            return PlainTextResponse("ok")

        if step == "ask_date":
            try:
                text_clean = text.replace("/", "-").strip()
                if len(text_clean.split("-")[0]) == 4:
                    fecha = datetime.strptime(text_clean, "%Y-%m-%d")
                else:
                    fecha = datetime.strptime(text_clean, "%d-%m-%Y")
                    text_clean = fecha.strftime("%Y-%m-%d")
                if fecha.date() < datetime.now().date():
                    whatsapp.send_whatsapp(phone, "La fecha no puede ser en el pasado. Inténtalo de nuevo.")
                    return PlainTextResponse("ok")
                data["date"] = text_clean
                db.set_convo(phone, "ask_time", data)
                whatsapp.send_whatsapp(phone, "Perfecto. ¿A qué hora? (ej: 15:30)")
            except Exception:
                whatsapp.send_whatsapp(phone, "Formato inválido. Usa YYYY-MM-DD o DD/MM/YYYY.")
            return PlainTextResponse("ok")

        if step == "ask_time":
            try:
                datetime_str = f"{data['date']}T{text}:00"
                dt_iso = datetime.fromisoformat(datetime_str).isoformat()
            except Exception:
                whatsapp.send_whatsapp(phone, "Hora inválida. Usa HH:MM en formato 24h.")
                return PlainTextResponse("ok")

            client_name = data.get("client_name")
            service_name = data.get("service_name")
            client_id = db.get_or_create_client(client_name, phone)

            # Buscar id de servicio según negocio actual
            servicio = next((s for s in negocio_data["servicios"] if s["nombre"].lower() == service_name.lower()), None)
            servicio_id = db.get_or_create_service(servicio, negocio_usuario) if servicio else 1

            reservation_id = db.save_reservation(client_id, servicio_id, None, dt_iso, google_event_id=None)

            try:
                google_calendar.crear_evento(
                    negocio_data["nombre"], service_name, dt_iso, 60, client_name
                )
            except Exception as e:
                print("No se creó evento en Google Calendar:", e)

            whatsapp.send_whatsapp(
                phone,
                f"✅ Reservado. Tu cita para *{service_name}* está agendada el {data['date']} a las {text}. "
                f"Te enviaré un recordatorio 1 hora antes.",
            )

            db.clear_convo(phone)

            run_at = datetime.fromisoformat(dt_iso) - timedelta(hours=1)
            if run_at > datetime.now():
                scheduler.schedule_reminder_job(
                    reservation_id, run_at, phone, negocio_data["nombre"], service_name, dt_iso
                )
            return PlainTextResponse("ok")

    # Iniciar reserva
    if mensaje_tipo == "reservar":
        db.set_convo(phone, "ask_service", {})
        whatsapp.send_whatsapp(phone, f"Claro 👍. ¿Qué servicio te interesa? (ej: {', '.join(s['nombre'] for s in negocio_data['servicios'])})")
        return PlainTextResponse("ok")

    # Mensaje genérico o pregunta
    intent = ia.detect_intent(text)
    answer = ia.generate_answer(intent, text, negocio_data)
    whatsapp.send_whatsapp(phone, answer)
    return PlainTextResponse("ok")
