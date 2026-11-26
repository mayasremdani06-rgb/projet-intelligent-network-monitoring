# Supervision & Détection d'Anomalies dans un Réseau d'Entreprise

> Supervision Zabbix + détection d'anomalies par Isolation Forest + remédiation automatique via Ansible, avec alertes Email et Telegram.

**Réalisé par :** Mayas Ramdani, Kelthoum Oucherif, Zineddine Souttou, Aghiles Sidi Ahmed — Université Mouloud Mammeri de Tizi-Ouzou (2025/2026)  
**Encadrante :** Mme Sabrina Mokrani — Stage ERSTC, Algérie Télécom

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

| Machine | IP | Rôle |
|---|---|---|
| Ubuntu 24.04 (Serveur central) | `192.168.117.135` | Zabbix Server, Ansible, script ML |
| Proxmox VE (Debian 12) | `192.168.117.4` | Hyperviseur, hôte des conteneurs LXC |
| LXC1 (Debian 11) | `192.168.117.130` | Docker, Portainer, Zabbix Agent |
| LXC2 (Debian 11) | `192.168.117.131` | Services Linux, Zabbix Agent |

## Métriques et seuils

| Métrique | Seuil | Action corrective |
|---|---|---|
| CPU élevé | > 80 % | `high_cpu` : alerte dédiée + escalade humaine |
| RAM élevée | > 80 % | `free_memory.yml` |
| Disque plein | > 85 % | `clean_disk.yml` |
| Service arrêté | Isolation Forest | `restart_service.yml` |
