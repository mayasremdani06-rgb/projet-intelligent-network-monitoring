import time, os, requests
from dotenv import load_dotenv

load_dotenv("/home/agsr/projet-ansible/.env")
TOKEN = os.getenv("TELEGRAM_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
LAST_RUN = "/tmp/isolation_forest_last_run"

if not os.path.exists(LAST_RUN):
    age = 999
else:
    age = time.time() - float(open(LAST_RUN).read())

if age > 300:
    minutes = int(age // 60)
    requests.post(
        f"https://api.telegram.org/bot{TOKEN}/sendMessage",
        json={
            "chat_id": CHAT_ID,
            "text": f"*CRITIQUE* — Pipeline arrêté depuis *{minutes} min*"
        }
    )
