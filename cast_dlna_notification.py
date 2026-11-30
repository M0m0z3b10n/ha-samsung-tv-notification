#!/usr/bin/env python3
"""
Affichage d'une notification sur TV Samsung via UPnP / DLNA MediaRenderer.
Génère une image 1080p soignée avec le texte et l'envoie sur l'écran du téléviseur.
"""

import os
import sys
import time
import socket
import threading
import http.client
from http.server import HTTPServer, BaseHTTPRequestHandler
from PIL import Image, ImageDraw, ImageFont

TV_IP = "192.168.0.116"
TV_DMR_PORT = 9197
HTTP_PORT = 8088
BIND_INTERFACE = "wlp9s0"
IMAGE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "notification.jpg")


def get_local_ip():
    """Trouve l'IP locale sur l'interface wlp9s0."""
    try:
        import netifaces
        addrs = netifaces.ifaddresses(BIND_INTERFACE).get(netifaces.AF_INET, [])
        if addrs:
            return addrs[0].get("addr", "192.168.0.49")
    except Exception:
        pass
    return "192.168.0.49"


def create_notification_image(message, output_path):
    """Génère une image 1080p haute qualité avec la notification."""
    width, height = 1920, 1080
    image = Image.new("RGB", (width, height), color=(15, 23, 42))
    draw = ImageDraw.Draw(image)

    # Fond avec dégradé subtil
    for y in range(height):
        ratio = y / height
        r = int(15 * (1 - ratio) + 20 * ratio)
        g = int(23 * (1 - ratio) + 20 * ratio)
        b = int(42 * (1 - ratio) + 60 * ratio)
        draw.line([(0, y), (width, y)], fill=(r, g, b))

    # Boîte centrale (Card)
    card_w, card_h = 1350, 520
    card_x = (width - card_w) // 2
    card_y = (height - card_h) // 2

    # Ombre de la boîte
    draw.rounded_rectangle(
        [(card_x + 10, card_y + 15), (card_x + card_w + 10, card_y + card_h + 15)],
        radius=30,
        fill=(5, 10, 20),
    )

    # Boîte principale avec bordure bleutée
    draw.rounded_rectangle(
        [(card_x, card_y), (card_x + card_w, card_y + card_h)],
        radius=30,
        fill=(30, 41, 59),
        outline=(99, 102, 241),
        width=4,
    )

    # Polices TrueType
    font_bold_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    font_regular_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

    font_badge = ImageFont.truetype(font_bold_path, 28)
    font_sub = ImageFont.truetype(font_regular_path, 24)

    # Taille adaptative pour le texte du message
    font_size = 76
    font_msg = ImageFont.truetype(font_bold_path, font_size)
    bbox = font_msg.getbbox(message)
    while (bbox[2] - bbox[0]) > (card_w - 120) and font_size > 36:
        font_size -= 4
        font_msg = ImageFont.truetype(font_bold_path, font_size)
        bbox = font_msg.getbbox(message)

    # Badge 'NOTIFICATION'
    badge_text = "NOTIFICATION"
    b_bbox = font_badge.getbbox(badge_text)
    b_w = b_bbox[2] - b_bbox[0]
    b_h = b_bbox[3] - b_bbox[1]
    bx0 = (width - (b_w + 50)) // 2
    by0 = card_y + 55
    draw.rounded_rectangle(
        [(bx0, by0), (bx0 + b_w + 50, by0 + b_h + 20)],
        radius=14,
        fill=(99, 102, 241),
    )
    draw.text((bx0 + 25, by0 + 7), badge_text, font=font_badge, fill=(255, 255, 255))

    # Message principal
    msg_w = bbox[2] - bbox[0]
    msg_h = bbox[3] - bbox[1]
    msg_x = (width - msg_w) // 2
    msg_y = card_y + 165
    draw.text((msg_x, msg_y), message, font=font_msg, fill=(255, 255, 255))

    # Séparateur
    draw.line(
        [(card_x + 100, card_y + 360), (card_x + card_w - 100, card_y + 360)],
        fill=(51, 65, 85),
        width=2,
    )

    # Sous-titre
    sub_text = "Message envoyé depuis votre réseau local • Appuyez sur Retour pour fermer"
    sub_bbox = font_sub.getbbox(sub_text)
    sub_w = sub_bbox[2] - sub_bbox[0]
    sub_x = (width - sub_w) // 2
    sub_y = card_y + 405
    draw.text((sub_x, sub_y), sub_text, font=font_sub, fill=(148, 163, 184))

    image.save(output_path, "JPEG", quality=95)
    print(f"[+] Image générée : {output_path}")


class BoundHTTPServer(HTTPServer):
    """Serveur HTTP lié directement à l'interface réseau locale pour contourner le routage VPN/Tailscale."""
    def server_bind(self):
        self.socket.setsockopt(socket.SOL_SOCKET, 25, (BIND_INTERFACE + "\0").encode())
        super().server_bind()


class ImageHttpHandler(BaseHTTPRequestHandler):
    def send_image_headers(self, length):
        self.send_response(200)
        self.send_header("Content-Type", "image/jpeg")
        self.send_header("Content-Length", str(length))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Connection", "close")
        self.end_headers()

    def do_HEAD(self):
        if not os.path.exists(IMAGE_FILE):
            self.send_error(404, "File Not Found")
            return
        size = os.path.getsize(IMAGE_FILE)
        self.send_image_headers(size)

    def do_GET(self):
        if not os.path.exists(IMAGE_FILE):
            self.send_error(404, "File Not Found")
            return

        with open(IMAGE_FILE, "rb") as f:
            content = f.read()

        print(f"[+] Image transmise à la TV ({self.client_address[0]}) [{len(content)} octets]")
        self.send_image_headers(len(content))
        self.wfile.write(content)

    def log_message(self, format, *args):
        pass


class BoundHTTPConnection(http.client.HTTPConnection):
    """Connexion HTTP UPnP liée directement à l'interface physique."""
    def connect(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.setsockopt(socket.SOL_SOCKET, 25, (BIND_INTERFACE + "\0").encode())
        if self.timeout is not None:
            self.sock.settimeout(self.timeout)
        self.sock.connect((self.host, self.port))


def send_upnp_soap(action, body_inner):
    soap = f"""<?xml version="1.0" encoding="utf-8"?>
<s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/" s:encodingStyle="http://schemas.xmlsoap.org/soap/encoding/">
  <s:Body>
    <u:{action} xmlns:u="urn:schemas-upnp-org:service:AVTransport:1">
      <InstanceID>0</InstanceID>
      {body_inner}
    </u:{action}>
  </s:Body>
</s:Envelope>"""
    headers = {
        "SOAPAction": f'"urn:schemas-upnp-org:service:AVTransport:1#{action}"',
        "Content-Type": 'text/xml; charset="utf-8"',
    }
    conn = BoundHTTPConnection(TV_IP, TV_DMR_PORT, timeout=12)
    conn.request("POST", "/upnp/control/AVTransport1", body=soap, headers=headers)
    res = conn.getresponse()
    body = res.read().decode("utf-8", errors="ignore")
    conn.close()
    if res.status != 200:
        raise RuntimeError(f"Erreur UPnP {res.status}: {body}")
    return body


def cast_notification(image_url):
    didl = f"""&lt;DIDL-Lite xmlns=&quot;urn:schemas-upnp-org:metadata-1-0/DIDL-Lite/&quot; xmlns:upnp=&quot;urn:schemas-upnp-org:metadata-1-0/upnp/&quot; xmlns:dc=&quot;http://purl.org/dc/elements/1.1/&quot; xmlns:sec=&quot;http://www.sec.co.kr/&quot;&gt;&lt;item id=&quot;0&quot; parentID=&quot;-1&quot; restricted=&quot;1&quot;&gt;&lt;upnp:class&gt;object.item.imageItem.photo&lt;/upnp:class&gt;&lt;dc:title&gt;Notification&lt;/dc:title&gt;&lt;res protocolInfo=&quot;http-get:*:image/jpeg:DLNA.ORG_PN=JPEG_LRG;DLNA.ORG_OP=01;DLNA.ORG_FLAGS=01700000000000000000000000000000&quot;&gt;{image_url}&lt;/res&gt;&lt;/item&gt;&lt;/DIDL-Lite&gt;"""

    print("[*] Configuration de la ressource DLNA sur la TV...")
    send_upnp_soap(
        "SetAVTransportURI",
        f"<CurrentURI>{image_url}</CurrentURI><CurrentURIMetaData>{didl}</CurrentURIMetaData>",
    )

    print("[*] Lancement de l'affichage (Play)...")
    send_upnp_soap("Play", "<Speed>1</Speed>")
    print("[+] Commande envoyée avec succès !")


def main():
    message = "Hello world!"
    if len(sys.argv) > 1:
        message = " ".join(sys.argv[1:])

    local_ip = get_local_ip()
    image_url = f"http://{local_ip}:{HTTP_PORT}/notification.jpg"
    print(f"[*] Message : '{message}'")
    print(f"[*] Diffusion depuis : {image_url}")

    # Génération du visuel
    create_notification_image(message, IMAGE_FILE)

    # Démarrage du serveur HTTP local
    server = BoundHTTPServer((local_ip, HTTP_PORT), ImageHttpHandler)
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    print(f"[+] Serveur local actif sur {image_url}")

    try:
        cast_notification(image_url)
        print("[*] Maintien du serveur pendant 20 secondes pour le chargement par la TV...")
        time.sleep(20)
    except Exception as e:
        print(f"[-] Erreur : {e}")
    finally:
        server.shutdown()
        print("[*] Fin de la diffusion.")


if __name__ == "__main__":
    main()
