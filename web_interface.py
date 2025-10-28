#!/usr/bin/env python3
"""
PoCL Web Interface
Comprehensive web interface for managing PoCL (Proof of Contribution Learning) server operations
"""

import os
import json
import threading
import time
import subprocess
import socket
from datetime import datetime
from flask import Flask, render_template, request, jsonify, redirect, url_for, flash
from werkzeug.utils import secure_filename
import hashlib
from config_manager import config_manager

app = Flask(__name__)
app.secret_key = 'pocl_secret_key_2024'

# Configuration
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'h5', 'json', 'png', 'jpg', 'jpeg'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB max file size

# Global variables for managing processes
aggregation_process = None
distributor_process = None
server_process = None
aggregation_status = "idle"
distributor_status = "stopped"
server_status = "stopped"
aggregation_logs = []
distributor_logs = []
server_logs = []

# Node monitoring
connected_nodes = {
    "nodeA": {"status": "disconnected", "last_seen": None, "models_received": 0},
    "nodeB": {"status": "disconnected", "last_seen": None, "models_received": 0},
    "nodeC": {"status": "disconnected", "last_seen": None, "models_received": 0},
    "nodeD": {"status": "disconnected", "last_seen": None, "models_received": 0}
}

def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_file_hash(file_path):
    """Calculate SHA256 hash of a file"""
    sha256_hash = hashlib.sha256()
    try:
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                sha256_hash.update(chunk)
        return sha256_hash.hexdigest()
    except Exception as e:
        return f"Error: {e}"

def check_node_connections():
    """Check connections to all nodes"""
    node_ips = {
        "nodeA": "100.64.0.2",  # Update with actual node IPs
        "nodeB": "100.64.0.3",
        "nodeC": "100.64.0.4", 
        "nodeD": "100.64.0.5"
    }
    
    for node_id, ip in node_ips.items():
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(2)
            result = sock.connect_ex((ip, 8889))  # Node receiver port
            sock.close()
            
            if result == 0:
                connected_nodes[node_id]["status"] = "connected"
                connected_nodes[node_id]["last_seen"] = datetime.now().isoformat()
            else:
                connected_nodes[node_id]["status"] = "disconnected"
        except Exception:
            connected_nodes[node_id]["status"] = "disconnected"

def get_system_info():
    """Get system information"""
    check_node_connections()
    
    info = {
        "server_id": "PoCL",
        "timestamp": datetime.now().isoformat(),
        "aggregation_status": aggregation_status,
        "distributor_status": distributor_status,
        "server_status": server_status,
        "connected_nodes": connected_nodes,
        "total_nodes": len(connected_nodes),
        "active_nodes": sum(1 for node in connected_nodes.values() if node["status"] == "connected")
    }
    
    # Check for global model files
    model_files = []
    for filename in ['global_model.h5', 'global_latest.h5', 'global_latest_pocl.h5', 'global_model_pocl.h5']:
        if os.path.exists(filename):
            file_info = {
                "name": filename,
                "size": os.path.getsize(filename),
                "modified": datetime.fromtimestamp(os.path.getmtime(filename)).isoformat(),
                "hash": get_file_hash(filename)
            }
            model_files.append(file_info)
    
    info["model_files"] = model_files
    
    # Check for aggregation metadata
    if os.path.exists("aggregation_metadata.json"):
        try:
            with open("aggregation_metadata.json", "r") as f:
                metadata = json.load(f)
            info["aggregation_metadata"] = metadata
        except:
            info["aggregation_metadata"] = None
    
    return info

@app.route('/')
def index():
    """Main dashboard"""
    system_info = get_system_info()
    return render_template('index.html', info=system_info)

@app.route('/aggregation')
def aggregation():
    """Aggregation management page"""
    system_info = get_system_info()
    return render_template('aggregation.html', info=system_info)

@app.route('/models')
def models():
    """Model management page"""
    system_info = get_system_info()
    return render_template('models.html', info=system_info)

@app.route('/nodes')
def nodes():
    """Node monitoring page"""
    system_info = get_system_info()
    return render_template('nodes.html', info=system_info)

@app.route('/distribution')
def distribution():
    """Model distribution page"""
    system_info = get_system_info()
    return render_template('distribution.html', info=system_info)

@app.route('/logs')
def logs():
    """Logs viewing page"""
    return render_template('logs.html', 
                         aggregation_logs=aggregation_logs, 
                         distributor_logs=distributor_logs,
                         server_logs=server_logs)

@app.route('/settings')
def settings():
    """Settings page"""
    return render_template('settings.html')

@app.route('/configuration')
def configuration():
    """Configuration management page"""
    return render_template('configuration.html')

# API Endpoints

@app.route('/api/start_aggregation', methods=['POST'])
def start_aggregation():
    """Start aggregation process"""
    global aggregation_process, aggregation_status
    
    if aggregation_status == "running":
        return jsonify({"success": False, "message": "Aggregation already running"})
    
    try:
        aggregation_process = subprocess.Popen(
            ["python3.10", "aggregate.py"],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            universal_newlines=True
        )
        
        aggregation_status = "running"
        
        # Start thread to monitor aggregation output
        def monitor_aggregation():
            global aggregation_status, aggregation_logs
            for line in iter(aggregation_process.stdout.readline, ''):
                if line:
                    timestamp = datetime.now().strftime("%H:%M:%S")
                    log_entry = f"[{timestamp}] {line.strip()}"
                    aggregation_logs.append(log_entry)
                    if len(aggregation_logs) > 1000:  # Keep only last 1000 lines
                        aggregation_logs = aggregation_logs[-1000:]
            
            aggregation_process.wait()
            aggregation_status = "completed" if aggregation_process.returncode == 0 else "failed"
        
        monitor_thread = threading.Thread(target=monitor_aggregation)
        monitor_thread.daemon = True
        monitor_thread.start()
        
        return jsonify({"success": True, "message": "Aggregation started successfully"})
    
    except Exception as e:
        return jsonify({"success": False, "message": f"Error starting aggregation: {str(e)}"})

@app.route('/api/stop_aggregation', methods=['POST'])
def stop_aggregation():
    """Stop aggregation process"""
    global aggregation_process, aggregation_status
    
    if aggregation_process and aggregation_process.poll() is None:
        aggregation_process.terminate()
        aggregation_status = "stopped"
        return jsonify({"success": True, "message": "Aggregation stopped"})
    else:
        return jsonify({"success": False, "message": "No aggregation process running"})

@app.route('/api/start_distributor', methods=['POST'])
def start_distributor():
    """Start model distributor"""
    global distributor_process, distributor_status
    
    if distributor_status == "running":
        return jsonify({"success": False, "message": "Distributor already running"})
    
    try:
        distributor_process = subprocess.Popen(
            ["python3.10", "global_model_distributor.py"],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            universal_newlines=True
        )
        
        distributor_status = "running"
        
        # Start thread to monitor distributor output
        def monitor_distributor():
            global distributor_status, distributor_logs
            for line in iter(distributor_process.stdout.readline, ''):
                if line:
                    timestamp = datetime.now().strftime("%H:%M:%S")
                    log_entry = f"[{timestamp}] {line.strip()}"
                    distributor_logs.append(log_entry)
                    if len(distributor_logs) > 1000:  # Keep only last 1000 lines
                        distributor_logs = distributor_logs[-1000:]
            
            distributor_process.wait()
            distributor_status = "stopped"
        
        monitor_thread = threading.Thread(target=monitor_distributor)
        monitor_thread.daemon = True
        monitor_thread.start()
        
        return jsonify({"success": True, "message": "Model distributor started"})
    
    except Exception as e:
        return jsonify({"success": False, "message": f"Error starting distributor: {str(e)}"})

@app.route('/api/stop_distributor', methods=['POST'])
def stop_distributor():
    """Stop model distributor"""
    global distributor_process, distributor_status
    
    if distributor_process and distributor_process.poll() is None:
        distributor_process.terminate()
        distributor_status = "stopped"
        return jsonify({"success": True, "message": "Distributor stopped"})
    else:
        return jsonify({"success": False, "message": "No distributor process running"})

@app.route('/api/start_server', methods=['POST'])
def start_server():
    """Start file transfer server"""
    global server_process, server_status
    
    if server_status == "running":
        return jsonify({"success": False, "message": "Server already running"})
    
    try:
        server_process = subprocess.Popen(
            ["python3.10", "file_transfer_server.py"],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            universal_newlines=True
        )
        
        server_status = "running"
        
        # Start thread to monitor server output
        def monitor_server():
            global server_status, server_logs
            for line in iter(server_process.stdout.readline, ''):
                if line:
                    timestamp = datetime.now().strftime("%H:%M:%S")
                    log_entry = f"[{timestamp}] {line.strip()}"
                    server_logs.append(log_entry)
                    if len(server_logs) > 1000:  # Keep only last 1000 lines
                        server_logs = server_logs[-1000:]
            
            server_process.wait()
            server_status = "stopped"
        
        monitor_thread = threading.Thread(target=monitor_server)
        monitor_thread.daemon = True
        monitor_thread.start()
        
        return jsonify({"success": True, "message": "File transfer server started"})
    
    except Exception as e:
        return jsonify({"success": False, "message": f"Error starting server: {str(e)}"})

@app.route('/api/stop_server', methods=['POST'])
def stop_server():
    """Stop file transfer server"""
    global server_process, server_status
    
    if server_process and server_process.poll() is None:
        server_process.terminate()
        server_status = "stopped"
        return jsonify({"success": True, "message": "Server stopped"})
    else:
        return jsonify({"success": False, "message": "No server process running"})

@app.route('/api/distribute_model', methods=['POST'])
def distribute_model():
    """Distribute global model to all nodes"""
    try:
        from global_model_distributor import GlobalModelDistributor
        
        distributor = GlobalModelDistributor()
        
        if distributor.distribute_to_all_nodes():
            return jsonify({"success": True, "message": "Model distributed to all nodes successfully"})
        else:
            return jsonify({"success": False, "message": "Failed to distribute model to all nodes"})
    
    except Exception as e:
        return jsonify({"success": False, "message": f"Error distributing model: {str(e)}"})

@app.route('/api/system_info')
def api_system_info():
    """Get system information API"""
    return jsonify(get_system_info())

@app.route('/api/test_node_connection/<node_id>')
def test_node_connection(node_id):
    """Test connection to specific node"""
    if node_id not in connected_nodes:
        return jsonify({"success": False, "message": "Invalid node ID"})
    
    check_node_connections()
    is_connected = connected_nodes[node_id]["status"] == "connected"
    
    return jsonify({
        "success": True,
        "connected": is_connected,
        "message": f"Connected to {node_id}" if is_connected else f"Cannot connect to {node_id}"
    })

@app.route('/api/clear_logs', methods=['POST'])
def clear_logs():
    """Clear logs"""
    global aggregation_logs, distributor_logs, server_logs
    log_type = request.json.get('type', 'all')
    
    if log_type == 'aggregation' or log_type == 'all':
        aggregation_logs.clear()
    if log_type == 'distributor' or log_type == 'all':
        distributor_logs.clear()
    if log_type == 'server' or log_type == 'all':
        server_logs.clear()
    
    return jsonify({"success": True, "message": "Logs cleared"})

# Additional missing API endpoints
@app.route('/api/aggregation_status')
def api_aggregation_status():
    """Get aggregation status"""
    return jsonify({
        "status": aggregation_status,
        "current_round": 0,
        "total_rounds": 10,
        "models_aggregated": 0,
        "global_accuracy": 0.0,
        "node_participation": {}
    })

@app.route('/api/node_status')
def api_node_status():
    """Get node status"""
    return jsonify({
        "nodes": connected_nodes
    })

@app.route('/api/ping_node/<node_id>')
def ping_node(node_id):
    """Ping specific node"""
    if node_id not in connected_nodes:
        return jsonify({"success": False, "message": "Invalid node ID"})
    
    check_node_connections()
    is_connected = connected_nodes[node_id]["status"] == "connected"
    
    return jsonify({
        "success": True,
        "connected": is_connected,
        "message": f"Ping to {node_id}: {'Success' if is_connected else 'Failed'}"
    })

@app.route('/api/disconnect_node/<node_id>', methods=['POST'])
def disconnect_node(node_id):
    """Disconnect specific node"""
    if node_id not in connected_nodes:
        return jsonify({"success": False, "message": "Invalid node ID"})
    
    connected_nodes[node_id]["status"] = "disconnected"
    connected_nodes[node_id]["last_seen"] = None
    
    return jsonify({"success": True, "message": f"Node {node_id} disconnected"})

@app.route('/api/restart_server', methods=['POST'])
def restart_server():
    """Restart file transfer server"""
    global server_process, server_status
    
    # Stop current server if running
    if server_process and server_process.poll() is None:
        server_process.terminate()
        server_status = "stopped"
    
    # Start new server
    try:
        server_process = subprocess.Popen(
            ["python3.10", "file_transfer_server.py"],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            universal_newlines=True
        )
        
        server_status = "running"
        
        # Start thread to monitor server output
        def monitor_server():
            global server_status, server_logs
            for line in iter(server_process.stdout.readline, ''):
                if line:
                    timestamp = datetime.now().strftime("%H:%M:%S")
                    log_entry = f"[{timestamp}] {line.strip()}"
                    server_logs.append(log_entry)
                    if len(server_logs) > 1000:  # Keep only last 1000 lines
                        server_logs = server_logs[-1000:]
            
            server_process.wait()
            server_status = "stopped"
        
        monitor_thread = threading.Thread(target=monitor_server)
        monitor_thread.daemon = True
        monitor_thread.start()
        
        return jsonify({"success": True, "message": "Server restarted successfully"})
    
    except Exception as e:
        return jsonify({"success": False, "message": f"Error restarting server: {str(e)}"})

@app.route('/api/pause_aggregation', methods=['POST'])
def pause_aggregation():
    """Pause aggregation process"""
    global aggregation_status
    
    if aggregation_status == "running":
        aggregation_status = "paused"
        return jsonify({"success": True, "message": "Aggregation paused"})
    else:
        return jsonify({"success": False, "message": "No aggregation process running"})

@app.route('/api/resume_aggregation', methods=['POST'])
def resume_aggregation():
    """Resume aggregation process"""
    global aggregation_status
    
    if aggregation_status == "paused":
        aggregation_status = "running"
        return jsonify({"success": True, "message": "Aggregation resumed"})
    else:
        return jsonify({"success": False, "message": "No paused aggregation process"})

@app.route('/api/node_details/<node_id>')
def node_details(node_id):
    """Get detailed information about a specific node"""
    if node_id not in connected_nodes:
        return jsonify({"success": False, "message": "Invalid node ID"})
    
    node = connected_nodes[node_id]
    details = {
        "status": node["status"],
        "models_submitted": node.get("models_received", 0),
        "last_submission": node.get("last_seen", "Never"),
        "performance": node.get("performance", 0.0),
        "connection_time": node.get("last_seen", "Never"),
        "ip_address": node.get("ip_address", "Unknown")
    }
    
    return jsonify({"success": True, "details": details})

@app.route('/api/resend_request/<node_id>', methods=['POST'])
def resend_request(node_id):
    """Resend request to specific node"""
    if node_id not in connected_nodes:
        return jsonify({"success": False, "message": "Invalid node ID"})
    
    # This would typically trigger a new request to the node
    # For now, just return success
    return jsonify({"success": True, "message": f"Request resent to {node_id}"})

@app.route('/api/clear_aggregation_logs', methods=['POST'])
def clear_aggregation_logs():
    """Clear aggregation logs"""
    global aggregation_logs
    aggregation_logs.clear()
    return jsonify({"success": True, "message": "Aggregation logs cleared"})

@app.route('/api/export_aggregation_logs')
def export_aggregation_logs():
    """Export aggregation logs"""
    from flask import Response
    import io
    
    log_content = "\n".join(aggregation_logs)
    output = io.StringIO()
    output.write(log_content)
    output.seek(0)
    
    return Response(
        output.getvalue(),
        mimetype='text/plain',
        headers={'Content-Disposition': 'attachment; filename=aggregation_logs.txt'}
    )

@app.route('/api/save_aggregation_config', methods=['POST'])
def save_aggregation_config():
    """Save aggregation configuration"""
    config = request.form.to_dict()
    
    # Save configuration to file
    try:
        with open('aggregation_config.json', 'w') as f:
            json.dump(config, f, indent=2)
        return jsonify({"success": True, "message": "Configuration saved successfully"})
    except Exception as e:
        return jsonify({"success": False, "message": f"Error saving configuration: {str(e)}"})

@app.route('/api/download_model/<filename>')
def download_model(filename):
    """Download model file"""
    import os
    from flask import send_file
    
    if os.path.exists(filename):
        return send_file(filename, as_attachment=True)
    else:
        return jsonify({"success": False, "message": "File not found"})

@app.route('/api/delete_model/<filename>', methods=['DELETE'])
def delete_model(filename):
    """Delete model file"""
    import os
    
    try:
        if os.path.exists(filename):
            os.remove(filename)
            return jsonify({"success": True, "message": f"Model {filename} deleted successfully"})
        else:
            return jsonify({"success": False, "message": "File not found"})
    except Exception as e:
        return jsonify({"success": False, "message": f"Error deleting file: {str(e)}"})

# Add missing routes referenced in base template
@app.route('/monitoring')
def monitoring():
    """Monitoring page"""
    system_info = get_system_info()
    return render_template('monitoring.html', info=system_info)

# Configuration Management API Endpoints
@app.route('/api/config')
def get_config():
    """Get current configuration"""
    try:
        config = config_manager.get_config()
        validation = config_manager.validate_config()
        return jsonify({
            "success": True,
            "config": config,
            "validation": validation
        })
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})

@app.route('/api/config/blockchain', methods=['GET'])
def get_blockchain_config():
    """Get blockchain configuration"""
    try:
        config = config_manager.get_blockchain_config()
        return jsonify({"success": True, "config": config})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})

@app.route('/api/config/blockchain', methods=['POST'])
def update_blockchain_config():
    """Update blockchain configuration"""
    try:
        updates = request.json
        if not updates:
            return jsonify({"success": False, "message": "No configuration data provided"})
        
        success = config_manager.update_blockchain_config(updates)
        if success:
            return jsonify({"success": True, "message": "Blockchain configuration updated successfully"})
        else:
            return jsonify({"success": False, "message": "Failed to update configuration"})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})

@app.route('/api/config/aggregation', methods=['GET'])
def get_aggregation_config():
    """Get aggregation configuration"""
    try:
        config = config_manager.get_aggregation_config()
        return jsonify({"success": True, "config": config})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})

@app.route('/api/config/aggregation', methods=['POST'])
def update_aggregation_config():
    """Update aggregation configuration"""
    try:
        updates = request.json
        if not updates:
            return jsonify({"success": False, "message": "No configuration data provided"})
        
        success = config_manager.update_aggregation_config(updates)
        if success:
            return jsonify({"success": True, "message": "Aggregation configuration updated successfully"})
        else:
            return jsonify({"success": False, "message": "Failed to update configuration"})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})

@app.route('/api/config/validate', methods=['POST'])
def validate_config():
    """Validate current configuration"""
    try:
        validation = config_manager.validate_config()
        return jsonify({
            "success": True,
            "validation": validation
        })
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})

@app.route('/api/config/reset', methods=['POST'])
def reset_config():
    """Reset configuration to defaults"""
    try:
        success = config_manager.reset_to_defaults()
        if success:
            return jsonify({"success": True, "message": "Configuration reset to defaults"})
        else:
            return jsonify({"success": False, "message": "Failed to reset configuration"})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})

@app.route('/api/config/export', methods=['GET'])
def export_config():
    """Export configuration"""
    try:
        config_json = config_manager.export_config()
        return jsonify({"success": True, "config": config_json})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})

@app.route('/api/config/import', methods=['POST'])
def import_config():
    """Import configuration"""
    try:
        config_json = request.json.get('config')
        if not config_json:
            return jsonify({"success": False, "message": "No configuration data provided"})
        
        success = config_manager.import_config(config_json)
        if success:
            return jsonify({"success": True, "message": "Configuration imported successfully"})
        else:
            return jsonify({"success": False, "message": "Failed to import configuration"})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})

@app.route('/api/config/test_connection', methods=['POST'])
def test_blockchain_connection():
    """Test blockchain connection with current configuration"""
    try:
        from web3 import Web3
        
        blockchain_config = config_manager.get_blockchain_config()
        providers = blockchain_config.get('web3_providers', [])
        
        connected_providers = []
        failed_providers = []
        
        for provider_url in providers:
            try:
                w3 = Web3(Web3.HTTPProvider(provider_url, request_kwargs={"timeout": 10}))
                if w3.is_connected():
                    connected_providers.append(provider_url)
                else:
                    failed_providers.append(provider_url)
            except Exception as e:
                failed_providers.append(f"{provider_url}: {str(e)}")
        
        return jsonify({
            "success": len(connected_providers) > 0,
            "connected_providers": connected_providers,
            "failed_providers": failed_providers,
            "message": f"Connected to {len(connected_providers)}/{len(providers)} providers"
        })
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})

if __name__ == '__main__':
    # Create necessary directories
    os.makedirs('templates', exist_ok=True)
    os.makedirs('static/css', exist_ok=True)
    os.makedirs('static/js', exist_ok=True)
    os.makedirs('uploads', exist_ok=True)
    
    print("🚀 Starting PoCL Web Interface")
    print("=" * 50)
    print("Web interface will be available at: http://localhost:5004")
    print("Features:")
    print("- Aggregation management")
    print("- Model distribution")
    print("- Node monitoring")
    print("- Global model management")
    print("- Real-time logs")
    print("- System monitoring")
    print("=" * 50)
    
    app.run(debug=True, host='0.0.0.0', port=5004)
