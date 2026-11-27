# Supervision & Détection d'Anomalies dans un Réseau d'Entreprise

> Supervision Zabbix + détection d'anomalies par Isolation Forest + remédiation automatique via Ansible, avec alertes Email et Telegram.



## Vue d'ensemble

| Couche | Outil | Rôle |
|---|---|---|
| Collecte | Zabbix | Métriques toutes les 30 s |
| Détection | `isolation_forest.py` | Analyse ML + seuils réels |
| Remédiation | Ansible | Correction automatique sur la machine cible |
| Alertes | Gmail + Telegram | Diagnostic complet + suivi temps réel |
| Fiabilité | `watchdog.py` | Vérifie que le pipeline tourne |
| Visualisation | Grafana | Dashboard RAM en temps réel |

## Architecture

| Machine |  Rôle |
|---|---|
| Ubuntu 24.04 (Serveur central) | Zabbix Server, Ansible, script ML |
| Proxmox VE (Debian 12) |  Hyperviseur, hôte des conteneurs LXC |
| LXC1 (Debian 11) |  Docker, Portainer, Zabbix Agent |
| LXC2 (Debian 11) |  Services Linux, Zabbix Agent |

## Métriques et seuils

| Métrique | Seuil | Action corrective |
|---|---|---|
| CPU élevé | > 80 % | `high_cpu` : alerte dédiée + escalade humaine |
| RAM élevée | > 80 % | `free_memory.yml` |
| Disque plein | > 85 % | `clean_disk.yml` |
| Service arrêté | Isolation Forest | `restart_service.yml` |
