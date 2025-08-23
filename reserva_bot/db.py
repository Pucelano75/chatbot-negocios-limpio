import sqlite3
import json
from datetime import datetime

DB_PATH = 'reservas.db'
conn = sqlite3.connect(DB_PATH, check_same_thread=False)
cursor = conn.cursor()

def init_db():
    cursor.execute("""CREATE TABLE IF NOT EXISTS businesses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        owner_phone TEXT
    )""")
    cursor.execute("""CREATE TABLE IF NOT EXISTS services (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        business_id INTEGER,
        name TEXT,
        duration_minutes INTEGER DEFAULT 60,
        price TEXT,
        FOREIGN KEY(business_id) REFERENCES businesses(id)
    )""")
    cursor.execute("""CREATE TABLE IF NOT EXISTS clients (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        phone TEXT UNIQUE
    )""")
    cursor.execute("""CREATE TABLE IF NOT EXISTS reservations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        client_id INTEGER,
        business_id INTEGER,
        service_id INTEGER,
        datetime_iso TEXT,
        google_event_id TEXT,
        reminder_sent INTEGER DEFAULT 0,
        created_at TEXT,
        FOREIGN KEY(client_id) REFERENCES clients(id)
    )""")
    cursor.execute("""CREATE TABLE IF NOT EXISTS convo_state (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        phone TEXT UNIQUE,
        step TEXT,
        data_json TEXT
    )""")
    cursor.execute("""CREATE TABLE IF NOT EXISTS user_business (
        phone TEXT PRIMARY KEY,
        negocio TEXT
    )""")

    # Insertar negocio por defecto si no existe
    cursor.execute("SELECT id FROM businesses WHERE name=?", ("Peluquería Elegancia",))
    if not cursor.fetchone():
        cursor.execute("INSERT INTO businesses (name, owner_phone) VALUES (?, ?)", ("Peluquería Elegancia", "+34 600 111 222"))
    conn.commit()

# Clientes y reservas
def get_or_create_client(name, phone):
    cursor.execute("SELECT id FROM clients WHERE phone=?", (phone,))
    r = cursor.fetchone()
    if r:
        return r[0]
    cursor.execute("INSERT INTO clients (name, phone) VALUES (?, ?)", (name, phone))
    conn.commit()
    return cursor.lastrowid

def save_reservation(client_id, business_id, service_id, datetime_iso, google_event_id=None):
    now = datetime.utcnow().isoformat()
    cursor.execute("INSERT INTO reservations (client_id, business_id, service_id, datetime_iso, google_event_id, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                   (client_id, business_id, service_id, datetime_iso, google_event_id, now))
    conn.commit()
    return cursor.lastrowid

def get_pending_reminders():
    cursor.execute("SELECT id, client_id, business_id, datetime_iso, reminder_sent FROM reservations WHERE reminder_sent=0")
    return cursor.fetchall()

def mark_reminder_sent(reservation_id):
    cursor.execute("UPDATE reservations SET reminder_sent=1 WHERE id=?", (reservation_id,))
    conn.commit()

def get_client_phone(client_id):
    cursor.execute("SELECT phone FROM clients WHERE id=?", (client_id,))
    r = cursor.fetchone()
    return r[0] if r else None

# Negocios y servicios
def get_business(business_id):
    cursor.execute("SELECT id, name, owner_phone FROM businesses WHERE id=?", (business_id,))
    r = cursor.fetchone()
    if not r:
        return None
    return {'id': r[0], 'name': r[1], 'owner_phone': r[2]}

def get_service(service_id):
    cursor.execute("SELECT id, name, duration_minutes FROM services WHERE id=?", (service_id,))
    r = cursor.fetchone()
    if not r:
        return None
    return {'id': r[0], 'name': r[1], 'duration_minutes': r[2]}

# Conversaciones
def get_convo(phone):
    cursor.execute("SELECT id, step, data_json FROM convo_state WHERE phone=?", (phone,))
    r = cursor.fetchone()
    if not r:
        return None
    return {'id': r[0], 'step': r[1], 'data': json.loads(r[2]) if r[2] else {}}

def set_convo(phone, step, data):
    data_json = json.dumps(data)
    if get_convo(phone):
        cursor.execute("UPDATE convo_state SET step=?, data_json=? WHERE phone=?", (step, data_json, phone))
    else:
        cursor.execute("INSERT INTO convo_state (phone, step, data_json) VALUES (?, ?, ?)", (phone, step, data_json))
    conn.commit()

def clear_convo(phone):
    cursor.execute("DELETE FROM convo_state WHERE phone=?", (phone,))
    conn.commit()

# NUEVO: negocio por usuario
def set_negocio_usuario(phone, negocio):
    if get_negocio_usuario(phone):
        cursor.execute("UPDATE user_business SET negocio=? WHERE phone=?", (negocio, phone))
    else:
        cursor.execute("INSERT INTO user_business (phone, negocio) VALUES (?, ?)", (phone, negocio))
    conn.commit()

def get_negocio_usuario(phone):
    cursor.execute("SELECT negocio FROM user_business WHERE phone=?", (phone,))
    r = cursor.fetchone()
    return r[0] if r else None

# Opcional: crear servicio si no existe
def get_or_create_service(servicio, negocio_nombre):
    # Para simplificar, aquí podrías mapear servicios a un ID único o guardarlo en DB si quieres
    return 1
