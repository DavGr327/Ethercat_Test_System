"""
EtherCAT Diagnostic Tool - Web Module
"""

from .app import app, socketio, run_server

__all__ = ['app', 'socketio', 'run_server']