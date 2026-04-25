import os, requests
from flask import Flask, request, jsonify

app = Flask(__name__)

WA_TOKEN     = os.environ.get("WA_TOKEN", "")
WA_PHONE_ID  = os.environ.get("WA_PHONE_ID", "")
VERIFY_TOKEN = os.environ.get("VERIFY_TOKEN", "gracebot123")
SUPABASE_URL = os.environ.get("SUPABASE_URL", "")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "")

supabase = None
if SUPABASE_URL and SUPABASE_KEY:
    try:
        from supabase import create_client
        supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
        print("Supabase OK")
    except Exception as e:
        print(f"Supabase error: {e}")

SERVICIOS = {
    "1": {"nombre": "Media pierna",    "precio": "$25.000"},
    "2": {"nombre": "Pierna completa", "precio": "$35.000"},
    "3": {"nombre": "Axilas",          "precio": "$20.000"},
    "4": {"nombre": "Facial",          "precio": "$25.000"},
    "5": {"nombre": "Bikini superior", "precio": "$30.000"},
    "6": {"nombre": "Bikini completo", "precio": "$45.000"},
}

conversaciones = {}

def enviar(telefono, texto):
    try:
        requests.post(
            f"https://graph.facebook.com/v19.0/{WA_PHONE_ID}/messages",
            headers={"Authorization": f"Bearer {WA_TOKEN}", "Content-Type": "application/json"},
            json={"messaging_product": "whatsapp", "to": telefono, "type": "text", "text": {"body": texto}}
        )
    except Exception as e:
        print(f"Error enviando: {e}")

def menu():
    return "✨ *Hola! Bienvenida a GRACE Skin & Spa* ✨\n\n1️⃣ Ver servicios\n2️⃣ Agendar cita\n3️⃣ Horarios\n4️⃣ Ubicación\n\n_Escribe el número_ 👇"

def servicios():
    t = "💅 *Nuestros Servicios:*\n\n"
    for k, v in SERVICIOS.items():
        t += f"{k}. {v['nombre']} — *{v['precio']}*\n"
    return t + "\n_Escribe el número para agendar o *0* para el menú._"

def procesar(telefono, mensaje):
    msg = mensaje.strip().lower()
    e = conversaciones.get(telefono, {"paso": "inicio"})

    if msg in ["hola","hi","buenas","inicio","menu","menú","0"]:
        conversaciones[telefono] = {"paso": "menu"}
        return menu()

    if e["paso"] in ["menu","inicio"]:
        if msg == "1": conversaciones[telefono] = {"paso": "servicios"}; return servicios()
        if msg == "2": conversaciones[telefono] = {"paso": "elegir"}; return servicios()
        if msg == "3": conversaciones[telefono] = {"paso": "menu"}; return "🕐 Lunes a Sábado 8AM–6PM\n\n_Escribe *0* para el menú._"
        if msg == "4": conversaciones[telefono] = {"paso": "menu"}; return "📍 Cúcuta, Norte de Santander\n\n_Escribe *0* para el menú._"
        return menu()

    if e["paso"] in ["servicios","elegir"]:
        if msg in SERVICIOS:
            conversaciones[telefono] = {"paso": "nombre", "servicio": SERVICIOS[msg]["nombre"], "precio": SERVICIOS[msg]["precio"]}
            return f"✅ *{SERVICIOS[msg]['nombre']}* — {SERVICIOS[msg]['precio']}\n\n¿Cuál es tu nombre?"
        return servicios()

    if e["paso"] == "nombre":
        conversaciones[telefono] = {**e, "paso": "fecha", "nombre": mensaje}
        return f"Perfecto *{mensaje}*! 🌸\n\n¿Para qué fecha? _(Ej: 28/04)_"

    if e["paso"] == "fecha":
        conversaciones[telefono] = {**e, "paso": "hora", "fecha": mensaje}
        return f"📅 Fecha: *{mensaje}*\n\n¿A qué hora? _(Ej: 10:00 AM)_"

    if e["paso"] == "hora":
        conversaciones[telefono] = {**e, "paso": "confirmar", "hora": mensaje}
        return (f"📋 *Resumen:*\n\n👤 {e['nombre']}\n💅 {e['servicio']} — {e['precio']}\n"
                f"📅 {e['fecha']}\n🕐 {mensaje}\n\n¿Confirmas? Escribe *SI* o *NO*")

    if e["paso"] == "confirmar":
        if msg in ["si","sí"]:
            if supabase:
                try:
                    supabase.table("Citas").insert({"Nombre": e["nombre"], "Telefono": telefono,
                        "Servicio": e["servicio"], "Fecha": e["fecha"], "Hora": e["hora"], "Estado": "Pendiente"}).execute()
                except Exception as ex:
                    print(f"Error cita: {ex}")
            conversaciones[telefono] = {"paso": "menu"}
            return f"🎉 *¡Cita confirmada!*\n\nTe esperamos el *{e['fecha']}* a las *{e['hora']}*.\n¡Hasta pronto! 🌸"
        conversaciones[telefono] = {"paso": "menu"}
        return "❌ Cancelado. Escribe *hola* para empezar de nuevo."

    return menu()

@app.route("/webhook", methods=["GET"])
def verificar():
    if request.args.get("hub.verify_token") == VERIFY_TOKEN:
        return request.args.get("hub.challenge")
    return "Token inválido", 403

@app.route("/webhook", methods=["POST"])
def recibir():
    try:
        for entry in request.json.get("entry", []):
            for change in entry.get("changes", []):
                for msg in change.get("value", {}).get("messages", []):
                    texto = msg.get("text", {}).get("body", "")
                    if texto:
                        enviar(msg["from"], procesar(msg["from"], texto))
    except Exception as e:
        print(f"Error: {e}")
    return jsonify({"status": "ok"})

@app.route("/")
def home():
    return "GRACE Bot activo ✅"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
