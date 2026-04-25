# ============================================================
# GRACE Skin & Spa — WhatsApp Bot
# ============================================================
import os, json, requests
from flask import Flask, request, jsonify
from supabase import create_client

app = Flask(__name__)

# ── CONFIGURACIÓN ──
WA_TOKEN      = os.environ.get("WA_TOKEN")
WA_PHONE_ID   = os.environ.get("WA_PHONE_ID")
VERIFY_TOKEN  = os.environ.get("VERIFY_TOKEN", "gracebot123")
SUPABASE_URL  = os.environ.get("SUPABASE_URL")
SUPABASE_KEY  = os.environ.get("SUPABASE_KEY")

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# ── SERVICIOS DEL SPA ──
SERVICIOS = {
    "1": {"nombre": "Media pierna",       "precio": "$25.000"},
    "2": {"nombre": "Pierna completa",    "precio": "$35.000"},
    "3": {"nombre": "Axilas",             "precio": "$20.000"},
    "4": {"nombre": "Facial",             "precio": "$25.000"},
    "5": {"nombre": "Bikini superior",    "precio": "$30.000"},
    "6": {"nombre": "Bikini completo",    "precio": "$45.000"},
}

# ── ESTADO DE CONVERSACIONES ──
conversaciones = {}

def enviar_mensaje(telefono, texto):
    url = f"https://graph.facebook.com/v19.0/{WA_PHONE_ID}/messages"
    headers = {"Authorization": f"Bearer {WA_TOKEN}", "Content-Type": "application/json"}
    data = {
        "messaging_product": "whatsapp",
        "to": telefono,
        "type": "text",
        "text": {"body": texto}
    }
    requests.post(url, headers=headers, json=data)

def menu_principal():
    return (
        "✨ *Hola! Bienvenida a GRACE Skin & Spa* ✨\n\n"
        "¿En qué te puedo ayudar?\n\n"
        "1️⃣ Ver servicios y precios\n"
        "2️⃣ Agendar una cita\n"
        "3️⃣ Horarios de atención\n"
        "4️⃣ Ubicación\n\n"
        "_Escribe el número de la opción_ 👇"
    )

def menu_servicios():
    texto = "💅 *Nuestros Servicios:*\n\n"
    for k, v in SERVICIOS.items():
        texto += f"{k}. {v['nombre']} — *{v['precio']}*\n"
    texto += "\n_Escribe el número para agendar ese servicio, o *0* para volver al menú._"
    return texto

def procesar_mensaje(telefono, mensaje):
    msg = mensaje.strip().lower()
    estado = conversaciones.get(telefono, {"paso": "inicio"})

    # ── MENÚ PRINCIPAL ──
    if msg in ["hola", "hi", "hello", "buenas", "buenos días", "buenas tardes", "buenas noches", "inicio", "menu", "menú", "0"]:
        conversaciones[telefono] = {"paso": "menu"}
        return menu_principal()

    if estado["paso"] == "menu" or estado["paso"] == "inicio":
        if msg == "1":
            conversaciones[telefono] = {"paso": "servicios"}
            return menu_servicios()
        elif msg == "2":
            conversaciones[telefono] = {"paso": "agendar_servicio"}
            return menu_servicios()
        elif msg == "3":
            conversaciones[telefono] = {"paso": "menu"}
            return "🕐 *Horarios de atención:*\n\nLunes a Sábado\n8:00 AM – 6:00 PM\n\n_Escribe *0* para volver al menú._"
        elif msg == "4":
            conversaciones[telefono] = {"paso": "menu"}
            return "📍 *Ubicación:*\n\nCúcuta, Norte de Santander, Colombia\n\n_Te enviamos la dirección exacta al confirmar tu cita._\n\n_Escribe *0* para volver al menú._"
        else:
            return menu_principal()

    # ── FLUJO AGENDAR CITA ──
    if estado["paso"] == "servicios":
        if msg in SERVICIOS:
            conversaciones[telefono] = {"paso": "agendar_servicio"}
            return menu_servicios()
        return menu_servicios()

    if estado["paso"] == "agendar_servicio":
        if msg in SERVICIOS:
            conversaciones[telefono] = {"paso": "agendar_nombre", "servicio": SERVICIOS[msg]["nombre"], "precio": SERVICIOS[msg]["precio"]}
            return f"✅ Seleccionaste: *{SERVICIOS[msg]['nombre']}* — {SERVICIOS[msg]['precio']}\n\n¿Cuál es tu nombre? 😊"
        return menu_servicios()

    if estado["paso"] == "agendar_nombre":
        conversaciones[telefono] = {**estado, "paso": "agendar_fecha", "nombre": mensaje}
        return f"Perfecto *{mensaje}*! 🌸\n\n¿Para qué fecha quieres tu cita?\n_(Ej: Lunes 28 de abril, o 28/04)_"

    if estado["paso"] == "agendar_fecha":
        conversaciones[telefono] = {**estado, "paso": "agendar_hora", "fecha": mensaje}
        return f"📅 Fecha: *{mensaje}*\n\n¿A qué hora prefieres?\n_(Ej: 10:00 AM, 2:00 PM)_"

    if estado["paso"] == "agendar_hora":
        conversaciones[telefono] = {**estado, "paso": "confirmar", "hora": mensaje}
        e = conversaciones[telefono]
        return (
            f"📋 *Resumen de tu cita:*\n\n"
            f"👤 Nombre: {e['nombre']}\n"
            f"💅 Servicio: {e['servicio']} — {e['precio']}\n"
            f"📅 Fecha: {e['fecha']}\n"
            f"🕐 Hora: {e['hora']}\n\n"
            f"¿Confirmas tu cita? Escribe *SI* para confirmar o *NO* para cancelar."
        )

    if estado["paso"] == "confirmar":
        if msg == "si" or msg == "sí":
            e = conversaciones[telefono]
            try:
                supabase.table("Citas").insert({
                    "Nombre":    e["nombre"],
                    "Telefono":  telefono,
                    "Servicio":  e["servicio"],
                    "Fecha":     e["fecha"],
                    "Hora":      e["hora"],
                    "Estado":    "Pendiente"
                }).execute()
            except Exception as ex:
                print("Error Supabase:", ex)
            conversaciones[telefono] = {"paso": "menu"}
            return (
                f"🎉 *¡Cita confirmada!*\n\n"
                f"Te esperamos el *{e['fecha']}* a las *{e['hora']}*.\n"
                f"Servicio: *{e['servicio']}*\n\n"
                f"📍 Te enviamos la dirección exacta el día anterior.\n"
                f"Si necesitas cancelar escríbenos con anticipación.\n\n"
                f"¡Hasta pronto! 🌸"
            )
        else:
            conversaciones[telefono] = {"paso": "menu"}
            return "❌ Cita cancelada. Escribe *hola* cuando quieras agendar de nuevo. 😊"

    return menu_principal()

# ── WEBHOOK ──
@app.route("/webhook", methods=["GET"])
def verificar():
    if request.args.get("hub.verify_token") == VERIFY_TOKEN:
        return request.args.get("hub.challenge")
    return "Token inválido", 403

@app.route("/webhook", methods=["POST"])
def recibir():
    data = request.json
    try:
        for entry in data.get("entry", []):
            for change in entry.get("changes", []):
                messages = change.get("value", {}).get("messages", [])
                for msg in messages:
                    telefono = msg["from"]
                    texto    = msg.get("text", {}).get("body", "")
                    if texto:
                        respuesta = procesar_mensaje(telefono, texto)
                        enviar_mensaje(telefono, respuesta)
    except Exception as e:
        print("Error:", e)
    return jsonify({"status": "ok"})

@app.route("/")
def home():
    return "GRACE Bot activo ✅"

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
