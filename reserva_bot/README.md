# ReservaBot - Bot de reservas por WhatsApp (Twilio Sandbox) con IA ligera y recordatorios

Estructura del proyecto:
- main.py            -> FastAPI app y webhook de Twilio
- db.py              -> Inicialización y funciones básicas de SQLite
- ia.py              -> Módulo IA ligero: intención y respuestas
- google_calendar.py -> Integración con Google Calendar (OAuth)
- whatsapp.py        -> Envío de mensajes usando Twilio
- scheduler.py       -> Manejo de recordatorios (APScheduler)
- requirements.txt   -> Dependencias
- .env.example       -> Variables de entorno de ejemplo
- start.sh           -> Script para ejecutar en desarrollo

INSTRUCCIONES RÁPIDAS:
1. Clona/descarga este proyecto y coloca tu `credentials.json` (Google OAuth) en la raíz del proyecto si vas a usar Google Calendar.
2. Copia `.env.example` a `.env` y rellena las variables (TWILIO_SID, TWILIO_AUTH, TWILIO_WHATSAPP).
3. Instala dependencias:
   pip install -r requirements.txt
4. Ejecuta:
   uvicorn main:app --reload
5. En Twilio Sandbox, configura el webhook **WHEN A MESSAGE COMES IN** con:
   http://<tu-host>:8000/whatsapp
6. Envía un mensaje a tu sandbox desde WhatsApp y prueba el flujo.

NOTA: Este proyecto está pensado para pruebas en Twilio Sandbox. Para producción usa WhatsApp Business API.
