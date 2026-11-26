#!/bin/bash
source /home/agsr/projet-ansible/.env

ANOMALY=$1
HOST=$2
LOG='/home/agsr/projet-ansible/ansible.log'
DATE=$(date '+%Y-%m-%d %H:%M:%S')
INVENTORY='/home/agsr/projet-ansible/inventory/hosts.ini'

send_telegram() {
    local message="$1"
    curl -s -X POST "https://api.telegram.org/bot${TELEGRAM_TOKEN}/sendMessage" \
        --data-urlencode "chat_id=${TELEGRAM_CHAT_ID}" \
        --data-urlencode "text=${message}" \
        -d "parse_mode=Markdown" > /dev/null
}

echo "[$DATE] Anomalie : $ANOMALY sur $HOST" >> $LOG

case $ANOMALY in
  high_cpu)
    echo "[$DATE] ALERTE CPU eleve sur $HOST" >> $LOG
    send_telegram "*CPU élevé* sur \`$HOST\` — Redémarrage service en cours..."
    ansible-playbook -i $INVENTORY /home/agsr/projet-ansible/playbooks/restart_service.yml -l $HOST >> $LOG 2>&1
    send_telegram "*Remédiation CPU* terminée sur \`$HOST\`"
    ;;
  service_down)
    send_telegram "*Service arrêté* sur \`$HOST\` — Redémarrage en cours..."
    ansible-playbook -i $INVENTORY /home/agsr/projet-ansible/playbooks/restart_service.yml -l $HOST >> $LOG 2>&1
    send_telegram "*Service redémarré* sur \`$HOST\`"
    ;;
  low_memory)
    send_telegram "*RAM > 80%* sur \`$HOST\` — Libération mémoire en cours..."
    ansible-playbook -i $INVENTORY /home/agsr/projet-ansible/playbooks/free_memory.yml -l $HOST >> $LOG 2>&1
    send_telegram "*Mémoire libérée* sur \`$HOST\`"
    ;;
  disk_full)
    send_telegram "*Disque > 85%* sur \`$HOST\` — Nettoyage en cours..."
    ansible-playbook -i $INVENTORY /home/agsr/projet-ansible/playbooks/clean_disk.yml -l $HOST >> $LOG 2>&1
    send_telegram "*Disque nettoyé* sur \`$HOST\`"
    ;;
  *)
    echo "[$DATE] Anomalie inconnue : $ANOMALY" >> $LOG
    send_telegram "*Anomalie inconnue* : \`$ANOMALY\` sur \`$HOST\`"
    ;;
esac
