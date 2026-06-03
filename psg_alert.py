import os
import time
import hashlib
import requests
import logging

BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_ID   = os.environ["TELEGRAM_CHAT_ID"]
PSG_URL   = "https://billetterie.psg.fr/fr/offres/abonnement"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/124.0.0.0 Safari/537.36",
    "Accept-Language": "fr-FR,fr;q=0.9",
    "Cache-Control": "no-cache",
}

OPEN_KEYWORDS = [
    "ajouter au panier",
    "add to cart",
    "acheter",
    "choisir mon siège",
    "select my seat",
]

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger(__name__)

def send_telegram(message: str):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {"chat_id": CHAT_ID, "text": message, "parse_mode": "HTML"}
    try:
        r = requests.post(url, json=payload, timeout=10)
        r.raise_for_status()
        log.info("✅ Message Telegram envoyé")
    except Exception as e:
        log.error(f"Erreur Telegram : {e}")

def fetch_page():
    try:
        r = requests.get(PSG_URL, headers=HEADERS, timeout=15)
        r.raise_for_status()
        return r.text.lower()
    except Exception as e:
        log.warning(f"Erreur fetch : {e}")
        return None

def fingerprint(html: str) -> str:
    relevant = ""
    for kw in ["abonnement", "offres", "achat", "panier", "disponible", "saison"]:
        idx = html.find(kw)
        if idx != -1:
            relevant += html[max(0, idx-50):idx+300]
    return hashlib.md5(relevant[:3000].encode()).hexdigest()

def main():
    html = fetch_page()
    if html is None:
        log.error("Impossible de charger la page")
        return

    fp = fingerprint(html)
    is_open = any(kw in html for kw in OPEN_KEYWORDS)

    # Charger le dernier fingerprint sauvegardé
    last_fp = None
    if os.path.exists("last_fingerprint.txt"):
        with open("last_fingerprint.txt", "r") as f:
            last_fp = f.read().strip()

    has_changed = last_fp is not None and fp != last_fp

    log.info(f"Fingerprint: {fp[:8]}... | isOpen: {is_open} | hasChanged: {has_changed}")

    if is_open or has_changed:
        if is_open:
            msg = (
                "🚨🚨 <b>ABONNEMENTS PSG OUVERTS !</b> 🚨🚨\n\n"
                "Un mot-clé d'achat a été détecté sur la page !\n\n"
                f"👉 <a href=\"{PSG_URL}\">FONCE ICI</a>"
            )
        else:
            msg = (
                "⚠️ <b>PAGE PSG MODIFIÉE !</b>\n\n"
                "Le contenu de la page a changé — vérifie maintenant !\n\n"
                f"👉 <a href=\"{PSG_URL}\">Ouvrir la page</a>"
            )
        send_telegram(msg)

    # Sauvegarder le fingerprint actuel
    with open("last_fingerprint.txt", "w") as f:
        f.write(fp)

if __name__ == "__main__":
    main()
