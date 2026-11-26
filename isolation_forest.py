import requests
import os
from dotenv import load_dotenv
load_dotenv("/home/agsr/projet-ansible/.env")
import numpy as np
import smtplib
from email.mime.text import MIMEText
from sklearn.ensemble import IsolationForest
import subprocess
import glob
from datetime import datetime
import sys

ZABBIX_URL     = "http://192.168.117.135/zabbix/api_jsonrpc.php"
ZABBIX_USER    = os.getenv("ZABBIX_USER", "Admin")
ZABBIX_PASS    = os.getenv("ZABBIX_PASSWORD")
TRIGGER_SCRIPT = "/home/agsr/projet-ansible/trigger_ansible.sh"
LOG_FILE       = "/home/agsr/projet-ansible/anomalies.log"
EMAIL_FROM     = "mayasramdani2@gmail.com"
EMAIL_TO       = "mayasramdani2@gmail.com"
EMAIL_PASS     = os.getenv("EMAIL_PASSWORD")

METRICS = [
    "system.cpu.util[,user]",
    "vm.memory.utilization",
    "vfs.fs.dependent.size[/,pused]",
]

HOTES = {
    "LXC1":    "LXC1",
    "LXC2":    "LXC2",
    "Proxmox": "PROXMOX",
}

HISTORY_LIMIT = 500
CONTAMINATION = 0.02


def log(message):
    date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ligne = "[{}] {}".format(date, message)
    print(ligne)
    with open(LOG_FILE, "a") as f:
        f.write(ligne + "\n")


def zabbix_login():
    payload = {
        "jsonrpc": "2.0", "method": "user.login",
        "params": {"username": ZABBIX_USER, "password": ZABBIX_PASS}, "id": 1
    }
    r = requests.post(ZABBIX_URL, json=payload, timeout=10)
    return r.json().get("result")


def zabbix_request(token, method, params):
    payload = {"jsonrpc": "2.0", "method": method, "params": params, "auth": token, "id": 1}
    r = requests.post(ZABBIX_URL, json=payload, timeout=10)
    return r.json().get("result", [])


def get_host_id(token, hostname):
    result = zabbix_request(token, "host.get", {
        "filter": {"host": [hostname]}, "output": ["hostid"]
    })
    return result[0]["hostid"] if result else None


def get_item(token, host_id, key):
    result = zabbix_request(token, "item.get", {
        "hostids": host_id, "search": {"key_": key},
        "output": ["itemid", "lastvalue"], "filter": {"status": 0}
    })
    if result and result[0]["lastvalue"] != "":
        try:
            return result[0]["itemid"], float(result[0]["lastvalue"])
        except Exception:
            pass
    return None, None


def get_history(token, item_id, limit=500):
    result = zabbix_request(token, "history.get", {
        "itemids": item_id, "history": 0,
        "sortfield": "clock", "sortorder": "DESC",
        "limit": limit, "output": "extend"
    })
    values = []
    for r in result:
        try:
            values.append(float(r["value"]))
        except Exception:
            pass
    return values


def send_email(host_name, score, metrics_info):
    body = "ANOMALIE DETECTEE - {}\nHeure : {}\nScore : {:.4f}\n\n{}\n".format(
        host_name, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), score, metrics_info
    )
    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"] = "[ZABBIX ML] Anomalie sur {}".format(host_name)
    msg["From"] = EMAIL_FROM
    msg["To"]   = EMAIL_TO
    try:
        with smtplib.SMTP("smtp.gmail.com", 587) as s:
            s.starttls()
            s.login(EMAIL_FROM, EMAIL_PASS)
            s.sendmail(EMAIL_FROM, EMAIL_TO, msg.as_string())
        log("  Email envoye a {}".format(EMAIL_TO))
    except Exception as e:
        log("  Erreur email : {}".format(e))


def send_telegram(message: str):
    token = os.getenv("TELEGRAM_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        log("[WARN] Telegram non configure dans .env")
        return
    url = "https://api.telegram.org/bot{}/sendMessage".format(token)
    payload = {
        "chat_id": chat_id,
        "text": message,
        "parse_mode": "Markdown"
    }
    try:
        r = requests.post(url, json=payload, timeout=10)
        r.raise_for_status()
        log("  Telegram envoye")
    except Exception as e:
        log("  Erreur Telegram : {}".format(e))


def declencher_ansible(anomalie, hote_ansible, host_name, score, metrics_info):
    flag = "/home/agsr/projet-ansible/flags/{}_{}.flag".format(hote_ansible, anomalie)
    if os.path.exists(flag):
        log("CRITIQUE : remediation deja tentee pour {} sur {} - intervention humaine requise".format(anomalie, hote_ansible))
        msg_critique = "CRITICAL - Remediation echouee\nIntervention humaine requise\n\n" + metrics_info
        send_email(host_name, score, msg_critique)
        send_telegram("*CRITICAL* — Flapping sur `{}`\nAnomalie : `{}`\nScore : `{:.4f}`\nIntervention humaine requise".format(host_name, anomalie, score))
        return
    open(flag, "w").close()
    log("ANOMALIE -> {} sur {} -> Ansible".format(anomalie, hote_ansible))
    send_email(host_name, score, metrics_info)
    send_telegram("*ANOMALIE détectée* sur `{}`\nType : `{}`\nScore : `{:.4f}`\n{}".format(host_name, anomalie, score, metrics_info))
    result = subprocess.run([TRIGGER_SCRIPT, anomalie, hote_ansible])
    if result.returncode != 0:
        send_telegram("*ERREUR* — Playbook échoué sur `{}` pour `{}`".format(hote_ansible, anomalie))


def nettoyer_flags(ansible_hostname, anomalies_actives=None):
    anomalies_actives = anomalies_actives or []
    flags_supprimes = []
    for flag in glob.glob("/home/agsr/projet-ansible/flags/{}_*.flag".format(ansible_hostname)):
        anomalie_flag = os.path.basename(flag).replace("{}_".format(ansible_hostname), "").replace(".flag", "")
        if anomalie_flag in anomalies_actives:
            log("  Flag conserve (anomalie active) : {}".format(flag))
            continue
        os.remove(flag)
        log("  Flag supprime : {}".format(flag))
        flags_supprimes.append(anomalie_flag)
    if flags_supprimes:
        send_telegram("*Retour à la normale* sur `{}`".format(ansible_hostname))

def analyze_host(token, display_name, zabbix_hostname, ansible_hostname):
    log("Analyse de {}".format(display_name))
    host_id = get_host_id(token, zabbix_hostname)
    if not host_id:
        log("  Hote introuvable : {}".format(zabbix_hostname))
        return

    data_matrix, current_values, valid_metrics = [], [], []

    for key in METRICS:
        item_id, last_val = get_item(token, host_id, key)
        if item_id is None:
            log("  Absente : {}".format(key))
            continue
        history = get_history(token, item_id, HISTORY_LIMIT)
        if len(history) < 30:
            log("  Historique insuffisant : {} ({} pts)".format(key, len(history)))
            continue
        data_matrix.append(history)
        current_values.append(last_val)
        valid_metrics.append(key)
        log("  OK {} = {:.2f} ({} pts)".format(key, last_val, len(history)))

    if not data_matrix:
        log("  Aucune donnee disponible.")
        return

    min_len = min(len(h) for h in data_matrix)
    matrix  = np.array([h[:min_len] for h in data_matrix]).T

    clf = IsolationForest(n_estimators=100, contamination=CONTAMINATION, random_state=42)
    clf.fit(matrix)

    current_point = np.array(current_values).reshape(1, -1)
    prediction    = clf.predict(current_point)
    score         = clf.decision_function(current_point)[0]

    status = "ANOMALIE" if prediction[0] == -1 else "Normal"
    log("  Score : {:.4f} | {}".format(score, status))
    metrics_info = "\n".join("  {} = {:.2f}".format(m, v) for m, v in zip(valid_metrics, current_values))
    cpu_val = current_values[valid_metrics.index("system.cpu.util[,user]")] if "system.cpu.util[,user]" in valid_metrics else 0
    ram_val = current_values[valid_metrics.index("vm.memory.utilization")] if "vm.memory.utilization" in valid_metrics else 0
    disk_val = current_values[valid_metrics.index("vfs.fs.dependent.size[/,pused]")] if "vfs.fs.dependent.size[/,pused]" in valid_metrics else 0

    anomalies_actives = []

    if ansible_hostname != "PROXMOX":
        try:
            check = subprocess.run(
                ["ansible", ansible_hostname,
                 "-i", "/home/agsr/projet-ansible/inventory/hosts.ini",
                 "-m", "shell", "-a", "systemctl is-active zabbix-agent2"],
                capture_output=True, text=True, timeout=15
            )
            if "inactive" in check.stdout or "failed" in check.stdout:
                log("  ANOMALIE : service zabbix-agent2 inactif sur {}".format(display_name))
                anomalies_actives.append("service_down")
                declencher_ansible("service_down", ansible_hostname, display_name, score, metrics_info)
        except Exception as e:
            log("  Erreur verification service : {}".format(e))

    if prediction[0] == -1 and (cpu_val > 80 or ram_val > 80 or disk_val > 85):
        if cpu_val > 80:
            anomalies_actives.append("high_cpu")
            declencher_ansible("high_cpu", ansible_hostname, display_name, score, metrics_info)
        elif ram_val > 80:
            anomalies_actives.append("low_memory")
            declencher_ansible("low_memory", ansible_hostname, display_name, score, metrics_info)
        elif disk_val > 85:
            anomalies_actives.append("disk_full")
            declencher_ansible("disk_full", ansible_hostname, display_name, score, metrics_info)

    if prediction[0] != -1:
        nettoyer_flags(ansible_hostname, anomalies_actives)

if __name__ == "__main__":
    log("=== Isolation Forest — Demarrage ===")
    token = zabbix_login()
    if not token:
        log("ERREUR : Connexion Zabbix impossible")
        sys.exit(1)
    log("Connexion Zabbix OK")

    target = sys.argv[1] if len(sys.argv) > 1 else "ALL"
    for zabbix_name, ansible_name in HOTES.items():
        if target in (zabbix_name, "ALL"):
            try:
                analyze_host(token, zabbix_name, zabbix_name, ansible_name)
            except Exception as e:
                log("ERREUR sur {} : {}".format(zabbix_name, e))

    log("=== Analyse terminee ===")
    open("/tmp/isolation_forest_last_run", "w").write(str(__import__("time").time()))
