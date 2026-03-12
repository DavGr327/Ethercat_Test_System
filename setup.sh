#!/bin/bash
#
# EtherCAT Diagnostic Tool - Setup Script
# Crea ambiente virtuale e installa dipendenze
#
# Uso:
#   chmod +x setup.sh
#   ./setup.sh
#

set -e  # Esci in caso di errore

# Colori
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Directory dello script
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="${SCRIPT_DIR}/venv"

echo -e "${BLUE}"
echo "=============================================="
echo "   EtherCAT Diagnostic Tool - Setup"
echo "=============================================="
echo -e "${NC}"

# Verifica Python 3
echo -e "${YELLOW}[1/7] Verifica Python 3...${NC}"
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ Python 3 non trovato!${NC}"
    echo "   Installa con: sudo apt install python3 python3-pip python3-venv"
    exit 1
fi

PYTHON_VERSION=$(python3 --version 2>&1 | cut -d' ' -f2)
echo -e "${GREEN}   ✅ Python ${PYTHON_VERSION} trovato${NC}"

# Installa dipendenze di sistema
echo -e "${YELLOW}[2/7] Installa dipendenze di sistema...${NC}"
if command -v apt &> /dev/null; then
    sudo apt update
    sudo apt install -y python3-venv python3-pip python3-dev ethtool net-tools
    echo -e "${GREEN}   ✅ Dipendenze di sistema installate${NC}"
else
    echo -e "${YELLOW}   ⚠️  apt non trovato, salta installazione sistema${NC}"
fi

# Crea virtual environment
echo -e "${YELLOW}[3/7] Crea virtual environment...${NC}"
if [ -d "$VENV_DIR" ]; then
    echo -e "${YELLOW}   ⚠️  venv esiste già, ricreo...${NC}"
    rm -rf "$VENV_DIR"
fi

python3 -m venv "$VENV_DIR"
echo -e "${GREEN}   ✅ venv creato in ${VENV_DIR}${NC}"

# Attiva venv
echo -e "${YELLOW}[4/7] Attiva virtual environment...${NC}"
source "${VENV_DIR}/bin/activate"
echo -e "${GREEN}   ✅ venv attivato${NC}"

# Aggiorna pip
echo -e "${YELLOW}[5/7] Aggiorna pip...${NC}"
pip install --upgrade pip wheel setuptools
echo -e "${GREEN}   ✅ pip aggiornato${NC}"

# Installa dipendenze Python
echo -e "${YELLOW}[6/7] Installa dipendenze Python...${NC}"
if [ -f "${SCRIPT_DIR}/requirements.txt" ]; then
    pip install -r "${SCRIPT_DIR}/requirements.txt"
    echo -e "${GREEN}   ✅ Dipendenze Python installate${NC}"
else
    echo -e "${RED}   ❌ requirements.txt non trovato!${NC}"
    exit 1
fi

# Crea struttura directory web
echo -e "${YELLOW}[7/7] Crea struttura directory...${NC}"
mkdir -p "${SCRIPT_DIR}/src/web/static"
mkdir -p "${SCRIPT_DIR}/logs"
echo -e "${GREEN}   ✅ Directory create${NC}"

# Crea script di avvio CLI
cat > "${SCRIPT_DIR}/start.sh" << 'EOF'
#!/bin/bash
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/venv/bin/activate"
sudo -E "${SCRIPT_DIR}/venv/bin/python" "${SCRIPT_DIR}/run.py" "$@"
EOF
chmod +x "${SCRIPT_DIR}/start.sh"

# Crea script di avvio WEB
cat > "${SCRIPT_DIR}/start-web.sh" << 'EOF'
#!/bin/bash
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/venv/bin/activate"
echo ""
echo "🌐 Avvio EtherCAT Diagnostic Web Server..."
echo "   Accedi da: http://$(hostname -I | awk '{print $1}'):5000"
echo "   Premi Ctrl+C per fermare"
echo ""
sudo -E "${SCRIPT_DIR}/venv/bin/python" "${SCRIPT_DIR}/run.py" --web "$@"
EOF
chmod +x "${SCRIPT_DIR}/start-web.sh"

# Riepilogo
echo ""
echo -e "${GREEN}=============================================="
echo "   ✅ SETUP COMPLETATO!"
echo "==============================================${NC}"
echo ""
echo -e "Per avviare la CLI interattiva:"
echo -e "   ${BLUE}./start.sh${NC}"
echo ""
echo -e "Per avviare l'interfaccia WEB:"
echo -e "   ${BLUE}./start-web.sh${NC}"
echo ""
echo -e "Oppure manualmente:"
echo -e "   ${BLUE}source venv/bin/activate${NC}"
echo -e "   ${BLUE}sudo python run.py${NC}          # CLI"
echo -e "   ${BLUE}sudo python run.py --web${NC}    # Web"
echo ""
echo -e "${YELLOW}NOTA: Lo script richiede permessi root (sudo)${NC}"
echo ""