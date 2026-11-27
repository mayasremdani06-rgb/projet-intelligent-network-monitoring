# Supervision & Détection d'Anomalies dans un Réseau d'Entreprise

> Supervision Zabbix + détection d'anomalies par Isolation Forest + remédiation automatique via Ansible, avec alertes Email et Telegram.



## Vue d'ensemble

| Couche | Outil |
|---|---|
| Collecte | Zabbix | 
| Détection | `isolation_forest.py` | 
| Remédiation | Ansible | 
| Alertes | Gmail + Telegram | 
| Fiabilité | `watchdog.py` | 
| Visualisation | Grafana | 

## Architecture

| Machine |  Rôle |
|---|---|
| Ubuntu 24.04 (Serveur central) | Zabbix Server, Ansible |
| Proxmox VE  |  Hyperviseur, hôte des conteneurs LXC |
| LXC1 (Debian 11) |  Docker, Portainer, Zabbix Agent |
| LXC2 (Debian 11) |  Services Linux, Zabbix Agent |


