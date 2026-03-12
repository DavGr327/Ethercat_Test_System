"""
EtherCAT Diagnostic Tool - Web Server
Flask application con API REST e WebSocket.
"""

import os
import json
import threading
from datetime import datetime
from flask import Flask, render_template, jsonify, request, send_from_directory
from flask_cors import CORS
from flask_socketio import SocketIO, emit

# Import del core
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from src.core import EtherCATCore
from src.models import ECState, LinkStatus

# Configurazione
WEB_HOST = os.getenv("WEB_HOST", "0.0.0.0")
WEB_PORT = int(os.getenv("WEB_PORT", "5000"))
WEB_DEBUG = os.getenv("WEB_DEBUG", "false").lower() == "true"

# Directory static
STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")
TEMPLATE_DIR = STATIC_DIR

# Flask app
app = Flask(__name__, 
            static_folder=STATIC_DIR,
            template_folder=TEMPLATE_DIR)
app.config['SECRET_KEY'] = os.getenv("SECRET_KEY", "ethercat-diag-secret-key")

CORS(app)
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='gevent')

# Core instance (globale, thread-safe per le letture)
core = EtherCATCore()
core_lock = threading.Lock()

# Cache ultimo scan
last_scan_result = None
last_scan_time = None


# =============================================================================
# ROUTES - Pagine HTML
# =============================================================================

@app.route('/')
def index():
    """Pagina principale."""
    return send_from_directory(STATIC_DIR, 'index.html')


@app.route('/favicon.ico')
def favicon():
    """Favicon."""
    return send_from_directory(STATIC_DIR, 'favicon.ico', mimetype='image/x-icon')


# =============================================================================
# API - Sistema
# =============================================================================

@app.route('/api/system/info')
def api_system_info():
    """Ritorna informazioni di sistema."""
    try:
        info = core.get_system_info()
        return jsonify({
            "success": True,
            "data": info.to_dict()
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/system/codesys/<action>', methods=['POST'])
def api_codesys_control(action):
    """Controlla il servizio CODESYS (start/stop/restart)."""
    try:
        if not core.is_root:
            return jsonify({
                "success": False,
                "error": "Richiesti permessi root"
            }), 403
        
        if action not in ['start', 'stop', 'restart']:
            return jsonify({
                "success": False,
                "error": "Azione non valida. Usa: start, stop, restart"
            }), 400
        
        import subprocess
        result = subprocess.run(
            ["systemctl", action, "codesyscontrol"],
            capture_output=True,
            text=True,
            timeout=30
        )
        
        success = result.returncode == 0
        
        # Attendi un momento e verifica lo stato
        import time
        time.sleep(1)
        is_running = core._is_codesys_running()
        
        return jsonify({
            "success": success,
            "data": {
                "action": action,
                "is_running": is_running,
                "message": f"CODESYS {action} {'completato' if success else 'fallito'}",
                "stderr": result.stderr if not success else None
            }
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/system/detect-ethercat')
def api_detect_ethercat():
    """Rileva automaticamente l'interfaccia EtherCAT."""
    try:
        detected = core.detect_ethercat_interface()
        return jsonify({
            "success": True,
            "data": detected
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/system/interfaces')
def api_interfaces():
    """Ritorna lista interfacce di rete."""
    try:
        interfaces = core.list_network_interfaces()
        adapters = core.list_ethercat_adapters()
        return jsonify({
            "success": True,
            "data": {
                "interfaces": [i.to_dict() for i in interfaces],
                "ethercat_adapters": adapters,
                "current_primary": core.primary_interface,
                "current_redundancy": core.redundancy_interface
            }
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/system/config', methods=['GET', 'POST'])
def api_config():
    """Get/Set configurazione interfacce."""
    global core
    
    if request.method == 'GET':
        return jsonify({
            "success": True,
            "data": {
                "primary_interface": core.primary_interface,
                "redundancy_interface": core.redundancy_interface
            }
        })
    
    # POST - Aggiorna configurazione
    try:
        data = request.get_json()
        primary = data.get('primary_interface')
        redundancy = data.get('redundancy_interface')
        
        with core_lock:
            if primary:
                core.primary_interface = primary
            if redundancy:
                core.redundancy_interface = redundancy
        
        return jsonify({
            "success": True,
            "data": {
                "primary_interface": core.primary_interface,
                "redundancy_interface": core.redundancy_interface
            }
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


# =============================================================================
# API - EtherCAT
# =============================================================================

@app.route('/api/ethercat/scan')
@app.route('/api/ethercat/scan/<interface>')
def api_scan(interface=None):
    """Scansiona la rete EtherCAT."""
    global last_scan_result, last_scan_time
    
    try:
        if not core.is_root:
            return jsonify({
                "success": False, 
                "error": "Richiesti permessi root. Avvia il server con sudo."
            }), 403
        
        if not core.is_pysoem_available:
            return jsonify({
                "success": False,
                "error": "pysoem non installato"
            }), 500
        
        iface = interface or request.args.get('interface') or core.primary_interface
        
        with core_lock:
            result = core.scan_network(interface=iface)
        
        last_scan_result = result
        last_scan_time = datetime.now()
        
        return jsonify({
            "success": True,
            "data": result.to_dict()
        })
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/ethercat/last-scan')
def api_last_scan():
    """Ritorna l'ultimo risultato di scansione."""
    if last_scan_result is None:
        return jsonify({
            "success": False,
            "error": "Nessuna scansione eseguita"
        }), 404
    
    return jsonify({
        "success": True,
        "data": last_scan_result.to_dict(),
        "scan_time": last_scan_time.isoformat() if last_scan_time else None
    })


# =============================================================================
# API - Test
# =============================================================================

@app.route('/api/test/links')
def api_test_links():
    """Test stato link fisici."""
    try:
        result = core.test_links()
        return jsonify({
            "success": True,
            "data": result.to_dict()
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/test/ring')
def api_test_ring():
    """Test anello ridondanza."""
    try:
        link_result = core.test_links()
        cable_result = core.test_return_cable()
        
        return jsonify({
            "success": True,
            "data": {
                "link_test": link_result.to_dict(),
                "cable_test": cable_result.to_dict(),
                "ring_closed": link_result.success
            }
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/test/state-transition')
def api_test_state():
    """Test transizione di stato."""
    try:
        if not core.is_root:
            return jsonify({
                "success": False,
                "error": "Richiesti permessi root"
            }), 403
        
        target = request.args.get('target', 'PREOP').upper()
        interface = request.args.get('interface', core.primary_interface)
        
        state_map = {
            'INIT': ECState.INIT,
            'PREOP': ECState.PREOP,
            'SAFEOP': ECState.SAFEOP,
            'OP': ECState.OP
        }
        
        target_state = state_map.get(target, ECState.PREOP)
        
        with core_lock:
            result = core.test_state_transition(target_state, interface)
        
        return jsonify({
            "success": True,
            "data": result.to_dict()
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/test/full-diagnostic')
def api_full_diagnostic():
    """Esegue diagnostica completa."""
    try:
        if not core.is_root:
            return jsonify({
                "success": False,
                "error": "Richiesti permessi root"
            }), 403
        
        with core_lock:
            results = core.run_full_diagnostic()
        
        return jsonify({
            "success": True,
            "data": results
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


# =============================================================================
# WebSocket Events
# =============================================================================

@socketio.on('connect')
def handle_connect():
    """Client connesso."""
    emit('connected', {'status': 'ok'})


@socketio.on('request_scan')
def handle_scan_request(data):
    """Richiesta scansione via WebSocket."""
    interface = data.get('interface', core.primary_interface)
    
    try:
        if not core.is_root:
            emit('scan_error', {'error': 'Richiesti permessi root'})
            return
        
        emit('scan_started', {'interface': interface})
        
        with core_lock:
            result = core.scan_network(interface=interface)
        
        global last_scan_result, last_scan_time
        last_scan_result = result
        last_scan_time = datetime.now()
        
        emit('scan_complete', {'data': result.to_dict()})
        
    except Exception as e:
        emit('scan_error', {'error': str(e)})


@socketio.on('request_ring_test')
def handle_ring_test():
    """Test anello via WebSocket."""
    try:
        emit('test_started', {'test': 'ring'})
        
        link_result = core.test_links()
        cable_result = core.test_return_cable()
        
        emit('test_complete', {
            'test': 'ring',
            'data': {
                'link_test': link_result.to_dict(),
                'cable_test': cable_result.to_dict()
            }
        })
    except Exception as e:
        emit('test_error', {'error': str(e)})


# =============================================================================
# Run Server
# =============================================================================

def run_server(host=None, port=None, debug=None):
    """Avvia il server web."""
    h = host or WEB_HOST
    p = port or WEB_PORT
    d = debug if debug is not None else WEB_DEBUG
    
    print(f"\n🌐 EtherCAT Diagnostic Web Server")
    print(f"   URL: http://{h}:{p}")
    print(f"   Debug: {d}")
    print(f"   Root: {'✅ Sì' if core.is_root else '❌ No (alcune funzioni disabilitate)'}")
    print()
    
    socketio.run(app, host=h, port=p, debug=d)


if __name__ == '__main__':
    run_server()
