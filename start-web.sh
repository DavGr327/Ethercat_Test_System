#!/bin/bash
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/venv/bin/activate"
echo ""
echo "🌐 Avvio EtherCAT Diagnostic Web Server..."
echo "   Accedi da: http://$(hostname -I | awk '{print $1}'):5000"
echo "   Premi Ctrl+C per fermare"
echo ""
sudo -E "${SCRIPT_DIR}/venv/bin/python" "${SCRIPT_DIR}/run.py" --web "$@"
