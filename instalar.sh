#!/bin/bash
# Rode como root dentro do container Debian/Ubuntu, na pasta do projeto.
set -e
cd "$(dirname "$0")"
apt-get update
apt-get install -y python3-venv fonts-dejavu-core
mkdir -p /opt/agente-do-dia /var/lib/agente-do-dia
cp agente.py requirements.txt /opt/agente-do-dia/
[ -f /opt/agente-do-dia/config.env ] || cp config.env.example /opt/agente-do-dia/config.env
# em atualização, acrescenta só as opções novas; o que já foi preenchido fica igual
echo >> /opt/agente-do-dia/config.env
grep -E '^[A-Z_]+=' config.env.example | while IFS= read -r l; do
  grep -q "^${l%%=*}=" /opt/agente-do-dia/config.env || echo "$l" >> /opt/agente-do-dia/config.env
done
chmod 600 /opt/agente-do-dia/config.env
python3 -m venv /opt/agente-do-dia/venv
/opt/agente-do-dia/venv/bin/pip install -r /opt/agente-do-dia/requirements.txt
cp agente-do-dia.service /etc/systemd/system/
cat > /usr/local/bin/agente <<'FIM'
#!/bin/bash
set -a; . /opt/agente-do-dia/config.env; set +a
exec /opt/agente-do-dia/venv/bin/python /opt/agente-do-dia/agente.py "$@"
FIM
chmod +x /usr/local/bin/agente
systemctl daemon-reload
systemctl enable agente-do-dia
systemctl try-restart agente-do-dia
/usr/local/bin/agente versao
echo "Pronto. Edite /opt/agente-do-dia/config.env e rode: systemctl restart agente-do-dia"
