# IA ligera: intención básica y respuestas por defecto.
# Puedes sustituirlo por un modelo local (Mistral, GPT-OSS) más adelante.
import re

def detect_intent(text):
    t = text.lower()
    if any(w in t for w in ['reservar', 'cita', 'quiero reservar', 'agendar']):
        return 'reservar'
    if any(w in t for w in ['precio', 'cuesta', 'coste']):
        return 'precio'
    if any(w in t for w in ['horario', 'horarios', 'abre', 'abrimos']):
        return 'horario'
    if any(w in t for w in ['gracias', 'ok', 'vale']):
        return 'smalltalk'
    return 'pregunta'

def generate_answer(intent, text, business=None):
    if intent == 'reservar':
        return 'Perfecto — puedo ayudarte a reservar. ¿Para qué servicio te interesa?'
    if intent == 'precio':
        return 'Los precios dependen del servicio. ¿Qué servicio te interesa?'
    if intent == 'horario':
        return 'Nuestros horarios suelen ser de 9:00 a 20:00, pero depende del negocio. ¿De qué negocio hablas?'
    if intent == 'smalltalk':
        return '¡De nada! ¿Necesitas algo más?'
    return 'Hola — dime en qué puedo ayudarte o escribe "reservar" para agendar una cita.'
