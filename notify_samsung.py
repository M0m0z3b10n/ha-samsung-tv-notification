#!/usr/bin/env python3
"""
Script d'envoi de notification vers Smart TV Samsung via le navigateur Tizen.
"""

import sys
import os
import json
import ssl
import base64
import socket
import asyncio
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
import websockets

TV_IP = "192.168.0.116"
TV_PORT = 8002
HTTP_PORT = 8088
TOKEN_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tv_token.txt")
APP_NAME = "Antigravity Assistant"


def get_local_ip(target_ip):
    """Trouve l'IP locale sur le même sous-réseau que la TV."""
    try:
        import netifaces
        prefix = ".".join(target_ip.split(".")[:3]) + "."
        for iface in netifaces.interfaces():
            addrs = netifaces.ifaddresses(iface).get(netifaces.AF_INET, [])
            for a in addrs:
                ip = a.get("addr", "")
                if ip.startswith(prefix):
                    return ip
    except Exception:
        pass

    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect((target_ip, 80))
        ip = s.getsockname()[0]
    except Exception:
        ip = "127.0.0.1"
    finally:
        s.close()
    return ip


def generate_html(message):
    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Notification Samsung TV</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        body {{
            background: linear-gradient(135deg, #0f172a 0%, #1e1b4b 100%);
            color: #f8fafc;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            overflow: hidden;
        }}
        .card {{
            background: rgba(30, 41, 59, 0.85);
            border: 2px solid rgba(99, 102, 241, 0.4);
            border-radius: 28px;
            padding: 60px 80px;
            text-align: center;
            max-width: 80%;
            box-shadow: 0 25px 60px -15px rgba(0, 0, 0, 0.7),
                        0 0 40px rgba(99, 102, 241, 0.25);
            animation: popIn 0.6s cubic-bezier(0.16, 1, 0.3, 1) forwards;
        }}
        .icon {{
            font-size: 72px;
            margin-bottom: 24px;
            display: inline-block;
            filter: drop-shadow(0 0 20px #6366f1);
            animation: pulse 2s infinite ease-in-out;
        }}
        .title {{
            font-size: 32px;
            font-weight: 500;
            color: #94a3b8;
            margin-bottom: 16px;
            letter-spacing: 1px;
            text-transform: uppercase;
        }}
        .message {{
            font-size: 72px;
            font-weight: 800;
            color: #ffffff;
            margin-bottom: 24px;
            line-height: 1.2;
            text-shadow: 0 4px 20px rgba(0,0,0,0.5);
            background: linear-gradient(135deg, #ffffff 0%, #a5b4fc 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }}
        .footer {{
            font-size: 20px;
            color: #64748b;
            margin-top: 30px;
        }}
        @keyframes popIn {{
            0% {{
                opacity: 0;
                transform: scale(0.85) translateY(20px);
            }}
            100% {{
                opacity: 1;
                transform: scale(1) translateY(0);
            }}
        }}
        @keyframes pulse {{
            0%, 100% {{ transform: scale(1); }}
            50% {{ transform: scale(1.1); }}
        }}
    </style>
</head>
<body>
    <div class="card">
        <div class="icon">🔔</div>
        <div class="title">Notification</div>
        <div class="message">{message}</div>
        <div class="footer">Appuyez sur la touche Retour ou Quitter de votre télécommande pour fermer</div>
    </div>
</body>
</html>
"""


class NotificationHandler(BaseHTTPRequestHandler):
    message_content = "Hello world!"

    def do_GET(self):
        html = generate_html(self.message_content).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(html)))
        self.end_headers()
        self.wfile.write(html)

    def log_message(self, format, *args):
        print(f"[+] Requête reçue depuis {self.client_address[0]} : {format % args}")


def start_http_server(message):
    NotificationHandler.message_content = message
    server = HTTPServer(("0.0.0.0", HTTP_PORT), NotificationHandler)
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    return server


async def send_to_tv(url_to_open):
    b64_name = base64.b64encode(APP_NAME.encode("utf-8")).decode("utf-8")
    token = None
    if os.path.exists(TOKEN_FILE):
        try:
            with open(TOKEN_FILE, "r") as f:
                token = f.read().strip()
                if token:
                    print(f"[*] Utilisation du token existant : {token}")
        except Exception:
            token = None

    if token:
        ws_url = f"wss://{TV_IP}:{TV_PORT}/api/v2/channels/samsung.remote.control?name={b64_name}&token={token}"
    else:
        ws_url = f"wss://{TV_IP}:{TV_PORT}/api/v2/channels/samsung.remote.control?name={b64_name}"
        print("[!] ATTENTION : Première connexion.")
        print("[!] Regardez l'écran de la télévision : une invite va apparaître.")
        print("[!] Veuillez cliquer sur 'AUTORISER' avec votre télécommande !")

    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE

    print(f"[*] Connexion WebSocket vers la TV ({TV_IP}:{TV_PORT})...")

    # Connexion avec timeout
    async with websockets.connect(ws_url, ssl=ctx, open_timeout=15) as ws:
        print("[*] Connexion WebSocket établie.")
        
        # Attente du message de handshake / token
        while True:
            try:
                raw_msg = await asyncio.wait_for(ws.recv(), timeout=45)
                data = json.loads(raw_msg)
                event = data.get("event")
                print(f"[*] Événement reçu : {event}")

                if event == "ms.channel.connect":
                    token_received = data.get("data", {}).get("token")
                    if token_received:
                        print(f"[+] Token d'autorisation obtenu : {token_received}")
                        with open(TOKEN_FILE, "w") as f:
                            f.write(token_received)
                    break
                elif event == "ms.channel.clientConnect":
                    break
            except asyncio.TimeoutError:
                print("[-] Délai d'attente dépassé (aucune confirmation reçue sur la TV).")
                return False

        # Envoi de la commande pour ouvrir le navigateur Tizen
        print(f"[*] Envoi de l'ordre d'ouverture du navigateur avec l'URL : {url_to_open}")
        launch_payload = {
            "method": "ms.channel.emit",
            "params": {
                "event": "ed.apps.launch",
                "to": "host",
                "data": {
                    "action_type": "NATIVE_LAUNCH",
                    "appId": "org.tizen.browser",
                    "metaTag": url_to_open,
                },
            },
        }
        await ws.send(json.dumps(launch_payload))
        print("[+] Ordre envoyé avec succès !")
        await asyncio.sleep(2)
        return True


def main():
    message = "Hello world!"
    if len(sys.argv) > 1:
        message = " ".join(sys.argv[1:])

    local_ip = get_local_ip(TV_IP)
    url_to_open = f"http://{local_ip}:{HTTP_PORT}/"
    print(f"[*] Message à afficher : '{message}'")
    print(f"[*] IP locale : {local_ip}")
    print(f"[*] URL servie : {url_to_open}")

    http_server = start_http_server(message)
    print(f"[+] Serveur HTTP local démarré sur {url_to_open}")

    try:
        success = asyncio.run(send_to_tv(url_to_open))
        if success:
            print("[+] La TV a reçu l'ordre. Le navigateur doit être en train de s'ouvrir.")
            print("[*] Maintien du serveur web actif pendant 30 secondes pour le chargement...")
            import time
            time.sleep(30)
    except KeyboardInterrupt:
        print("\nArrêt.")
    finally:
        http_server.shutdown()
        print("[*] Serveur arrêté.")


if __name__ == "__main__":
    main()
