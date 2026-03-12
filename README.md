# 🔧 EtherCAT Diagnostic Tool

<div align="center">

![Version](https://img.shields.io/badge/version-1.0.0-blue.svg)
![Python](https://img.shields.io/badge/python-3.7+-green.svg)
![License](https://img.shields.io/badge/license-MIT-orange.svg)
![Platform](https://img.shields.io/badge/platform-Raspberry%20Pi-red.svg)

**Strumento completo di diagnostica per reti EtherCAT su Raspberry Pi con CODESYS**

[Funzionalità](#-funzionalità) • [Installazione](#-installazione) • [Uso](#-uso) • [API](#-api-rest) • [Contribuire](#-contribuire)

</div>

---

## 📋 Descrizione

**EtherCAT Diagnostic Tool** è un'applicazione Python che permette di diagnosticare, monitorare e testare reti EtherCAT direttamente da Raspberry Pi. Progettato per lavorare in ambiente industriale con PLC CODESYS, offre sia un'interfaccia web moderna che una CLI interattiva.

### Perché questo tool?

- 🔍 **Diagnostica rapida** - Identifica problemi di cablaggio e configurazione in secondi
- 🌐 **Interfaccia Web** - Accedi da qualsiasi dispositivo sulla rete
- 🔄 **Rilevamento automatico** - Trova automaticamente l'interfaccia EtherCAT
- 🛡️ **Controllo CODESYS** - Start/Stop del runtime direttamente dall'interfaccia
- 📊 **Report dettagliati** - Esporta diagnostiche in formato JSON

---

## ✨ Funzionalità

### 🖥️ Interfaccia Web

| Funzionalità | Descrizione |
|--------------|-------------|
| **Dashboard Real-time** | Visualizza stato dispositivi, interfacce e anello in tempo reale |
| **Scansione EtherCAT** | Rileva tutti gli slave sulla rete con stato, produttore e product code |
| **Test Anello** | Verifica l'integrità dell'anello di ridondanza |
| **Test Link** | Controlla lo stato fisico dei collegamenti |
| **Rilevamento Automatico** | Identifica automaticamente quale interfaccia ha dispositivi EtherCAT |
| **Controllo CODESYS** | Avvia/Ferma il runtime CODESYS senza accedere al terminale |
| **Diagnostica Completa** | Esegue tutti i test in sequenza con report dettagliato |

### 💻 CLI Interattiva

```
╔══════════════════════════════════════════════════════╗
║     🔧 EtherCAT Diagnostic Tool                      ║
║     Raspberry Pi + CODESYS                           ║
╚══════════════════════════════════════════════════════╝

? Seleziona un'opzione:
  📋 Mostra info sistema
  🔌 Mostra interfacce di rete
  📡 Scansiona dispositivi EtherCAT
  🔗 Test anello ridondanza
  🔍 Trova punto di rottura
  🔬 Diagnostica completa
  ⚙️  Configura interfacce
  ❌ Esci
```

### 🔬 Diagnostica Avanzata

- **Rilevamento Slave** - Nome, stato, manufacturer ID, product code, revision
- **Analisi Anello** - Stato link primario/ridondanza, punto di rottura
- **Persistenza Allarmi** - Identificazione dispositivi offline
- **State Machine** - Verifica transizioni INIT → PREOP → SAFEOP → OP

---

## 🏗️ Architettura

```
┌─────────────────────────────────────────────────────────────────┐
│                      RASPBERRY PI                                │
│                                                                  │
│  ┌──────────────┐     ┌──────────────┐     ┌──────────────┐    │
│  │   Web UI     │     │   Flask      │     │   pysoem     │    │
│  │  (Browser)   │◄───►│   Server     │◄───►│   Master     │    │
│  └──────────────┘     └──────────────┘     └──────────────┘    │
│                              │                     │            │
│                              ▼                     ▼            │
│                       ┌──────────────┐     ┌──────────────┐    │
│                       │    Core      │     │  EtherCAT    │    │
│                       │   Module     │     │   Network    │    │
│                       └──────────────┘     └──────────────┘    │
│                                                    │            │
└────────────────────────────────────────────────────┼────────────┘
                                                     │
                    ┌────────────────────────────────┼────────────┐
                    │              EtherCAT Bus                   │
                    │                                             │
                    │  ┌────────┐  ┌────────┐  ┌────────┐        │
                    │  │ EK1100 │──│ EL2008 │──│ EL1809 │── ...  │
                    │  │Coupler │  │  DO    │  │  DI    │        │
                    │  └────────┘  └────────┘  └────────┘        │
                    │                                             │
                    └─────────────────────────────────────────────┘
```

---

## 📦 Requisiti

### Hardware

- **Raspberry Pi** 3B+, 4, o 5 (consigliato 4 con 4GB RAM)
- **Scheda di rete EtherCAT** - Adattatore USB-Ethernet o HAT dedicato
- **Rete EtherCAT** - Almeno un dispositivo slave (EK1100, EL*, EB80, etc.)

### Software

- **Sistema Operativo**: Raspberry Pi OS (Bullseye o superiore)
- **Python**: 3.7 o superiore
- **CODESYS Runtime** (opzionale) - Per integrazione PLC

### Dispositivi Testati

| Produttore | Dispositivi |
|------------|-------------|
| **Beckhoff** | EK1100, EL1809, EL2809, EL2008, EL3054, EL4012, EL5152 |
| **SMC/Metal Work** | EB80 (isole pneumatiche) |
| **Balluff** | BTL7 (sensori magnetostrittivi) |
| **LINAK** | LA25 (attuatori lineari) |

---

## 🚀 Installazione

### Installazione Rapida

```bash
# 1. Clona la repository
git clone https://github.com/tuousername/ethercat-diagnostic-tool.git
cd ethercat-diagnostic-tool

# 2. Esegui lo script di setup
chmod +x setup.sh
./setup.sh

# 3. Avvia l'interfaccia web
./start-web.sh
```

### Installazione Manuale

```bash
# 1. Installa dipendenze di sistema
sudo apt update
sudo apt install -y python3-venv python3-pip python3-dev ethtool net-tools

# 2. Crea virtual environment
python3 -m venv venv
source venv/bin/activate

# 3. Installa dipendenze Python
pip install --upgrade pip
pip install -r requirements.txt

# 4. Avvia
sudo python run.py --web
```

---

## 💻 Uso

### Interfaccia Web

```bash
# Avvia il server web
./start-web.sh

# Oppure con opzioni personalizzate
sudo python run.py --web --host 0.0.0.0 --port 8080
```

Apri il browser e vai a:
```
http://<IP-RASPBERRY>:5000
```

### CLI Interattiva

```bash
# Menu interattivo
./start.sh

# Oppure
sudo python run.py
```

### Comandi Diretti

```bash
# Scansiona dispositivi EtherCAT
sudo python run.py --scan

# Scansiona con output JSON
sudo python run.py --scan --json

# Specifica interfaccia
sudo python run.py --scan -p eth0

# Test anello ridondanza
sudo python run.py --test-ring

# Diagnostica completa salvata su file
sudo python run.py --full -o diagnostica.json

# Lista interfacce di rete
sudo python run.py --list-interfaces

# Aiuto
sudo python run.py --help
```

---

## 🌐 API REST

L'interfaccia web espone API REST per integrazioni esterne.

### Endpoint Disponibili

| Metodo | Endpoint | Descrizione |
|--------|----------|-------------|
| `GET` | `/api/system/info` | Informazioni di sistema |
| `GET` | `/api/system/interfaces` | Lista interfacce di rete |
| `POST` | `/api/system/codesys/<action>` | Controllo CODESYS (start/stop/restart) |
| `GET` | `/api/system/detect-ethercat` | Rileva interfaccia EtherCAT |
| `GET` | `/api/ethercat/scan/<interface>` | Scansiona slave EtherCAT |
| `GET` | `/api/ethercat/last-scan` | Ultimo risultato scansione |
| `GET` | `/api/test/links` | Test stato link |
| `GET` | `/api/test/ring` | Test anello ridondanza |
| `GET` | `/api/test/full-diagnostic` | Diagnostica completa |

### Esempio Risposta Scansione

```json
{
  "success": true,
  "data": {
    "interface": "eth0",
    "slave_count": 7,
    "slaves": [
      {
        "index": 1,
        "name": "EK1100",
        "state": "OP",
        "manufacturer": "0x00000002",
        "product_code": "0x044C2C52",
        "has_error": false
      },
      {
        "index": 2,
        "name": "EL2008",
        "state": "OP",
        "manufacturer": "0x00000002",
        "product_code": "0x07D83052",
        "has_error": false
      }
    ],
    "ring_status": {
      "is_closed": true,
      "primary_link": "up",
      "redundancy_link": "up",
      "break_location": null
    }
  }
}
```

### Esempio con cURL

```bash
# Info sistema
curl http://localhost:5000/api/system/info

# Scansione
curl http://localhost:5000/api/ethercat/scan/eth0

# Stop CODESYS
curl -X POST http://localhost:5000/api/system/codesys/stop

# Diagnostica completa
curl http://localhost:5000/api/test/full-diagnostic | jq
```

### Integrazione Python

```python
import requests

# Scansione EtherCAT
response = requests.get('http://raspberry:5000/api/ethercat/scan/eth0')
data = response.json()

if data['success']:
    for slave in data['data']['slaves']:
        print(f"{slave['index']}: {slave['name']} - {slave['state']}")
```

---

## 📁 Struttura Progetto

```
ethercat-diagnostic-tool/
│
├── 📄 setup.sh              # Script installazione automatica
├── 📄 start.sh              # Avvia CLI (generato da setup)
├── 📄 start-web.sh          # Avvia Web Server (generato da setup)
├── 📄 run.py                # Entry point principale
├── 📄 requirements.txt      # Dipendenze Python
├── 📄 .gitignore
├── 📄 README.md
│
├── 📁 src/
│   ├── 📄 __init__.py
│   ├── 📄 core.py           # Logica core EtherCAT
│   ├── 📄 cli.py            # Interfaccia CLI
│   ├── 📄 models.py         # Modelli dati
│   │
│   └── 📁 web/
│       ├── 📄 __init__.py
│       ├── 📄 app.py        # Flask server + API
│       │
│       └── 📁 static/
│           └── 📄 index.html  # Interfaccia web
│
├── 📁 venv/                 # Virtual environment (generato)
└── 📁 logs/                 # Log applicazione
```

---

## ⚙️ Configurazione

### Variabili d'Ambiente

| Variabile | Default | Descrizione |
|-----------|---------|-------------|
| `WEB_HOST` | `0.0.0.0` | Host server web |
| `WEB_PORT` | `5000` | Porta server web |
| `WEB_DEBUG` | `false` | Modalità debug |
| `SECRET_KEY` | auto | Chiave segreta Flask |

### Opzioni Linea di Comando

| Opzione | Descrizione |
|---------|-------------|
| `-p, --primary` | Interfaccia EtherCAT primaria (default: eth1) |
| `-r, --redundancy` | Interfaccia ridondanza (default: eth2) |
| `--web` | Avvia server web |
| `--host` | Host server web |
| `--port` | Porta server web |
| `--debug` | Abilita debug |
| `--json` | Output in formato JSON |
| `-o, --output` | File output per diagnostica |

---

## 🔧 Troubleshooting

### Problemi Comuni

<details>
<summary><b>❌ "Nessuno slave trovato"</b></summary>

1. **Verifica CODESYS**: Fermalo prima della scansione
   ```bash
   sudo systemctl stop codesyscontrol
   ```

2. **Verifica interfaccia corretta**: Usa il rilevamento automatico
   ```bash
   sudo python run.py --list-interfaces
   ```

3. **Verifica alimentazione**: Gli slave devono essere alimentati

4. **Verifica cavi**: Controlla connessioni Ethernet
</details>

<details>
<summary><b>❌ "pysoem non installato"</b></summary>

```bash
source venv/bin/activate
pip install pysoem
```
</details>

<details>
<summary><b>❌ "Permission denied"</b></summary>

Lo script richiede permessi root:
```bash
sudo python run.py
# oppure usa gli script forniti
./start.sh
./start-web.sh
```
</details>

<details>
<summary><b>❌ "Connection refused" (web)</b></summary>

1. Verifica che il server sia in esecuzione
2. Verifica firewall:
   ```bash
   sudo ufw allow 5000/tcp
   ```
3. Verifica che stai usando l'IP corretto:
   ```bash
   hostname -I
   ```
</details>

<details>
<summary><b>❌ Interfaccia EtherCAT non rilevata correttamente</b></summary>

Usa il pulsante "🔮" nell'interfaccia web per il rilevamento automatico, oppure specifica manualmente:
```bash
sudo python run.py --scan -p eth0
```
</details>

---

## 🛣️ Roadmap

- [x] Scansione dispositivi EtherCAT
- [x] Test anello ridondanza
- [x] Interfaccia web
- [x] Controllo CODESYS
- [x] Rilevamento automatico interfaccia
- [ ] Lettura/scrittura SDO
- [ ] Monitoraggio real-time PDO
- [ ] Configurazione slave da web
- [ ] Grafici storici
- [ ] Export report PDF
- [ ] Notifiche email/Telegram

---

## 🤝 Contribuire

I contributi sono benvenuti! Ecco come puoi aiutare:

1. **Fork** la repository
2. **Crea** un branch per la tua feature (`git checkout -b feature/nuova-funzionalita`)
3. **Commit** le modifiche (`git commit -m 'Aggiunge nuova funzionalità'`)
4. **Push** al branch (`git push origin feature/nuova-funzionalita`)
5. **Apri** una Pull Request

### Segnalazione Bug

Apri una [Issue](https://github.com/tuousername/ethercat-diagnostic-tool/issues) con:
- Descrizione del problema
- Passi per riprodurlo
- Output del terminale
- Versione Python e OS

---

## 📄 Licenza

Questo progetto è rilasciato sotto licenza **MIT**. Vedi il file [LICENSE](LICENSE) per i dettagli.

---

## 👨‍💻 Autore

**Davide**

- Progetto: Rincalzatrice Ferroviaria
- PLC: CODESYS + Beckhoff EtherCAT
- Raspberry Pi come gateway diagnostico

---

## 🙏 Ringraziamenti

- [pysoem](https://github.com/bnjmnp/pysoem) - Python Simple Open EtherCAT Master
- [Flask](https://flask.palletsprojects.com/) - Web framework
- [Tailwind CSS](https://tailwindcss.com/) - Styling
- [Font Awesome](https://fontawesome.com/) - Icone

---

<div align="center">

**⭐ Se questo progetto ti è utile, lascia una stella! ⭐**

Made with ❤️ for Industrial Automation

</div>
