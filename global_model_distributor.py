#!/usr/bin/env python3
"""
Global Model Distribution System for PoCL
Sends the aggregated global model back to all nodes over Tailscale network
"""

import os
import json
import socket
import time
import hashlib
import threading
from datetime import datetime
import requests

class GlobalModelDistributor:
    def __init__(self, config_file="../tailscale_config.py"):
        """
        Initialize the global model distributor
        
        Args:
            config_file: Path to configuration file
        """
        self.config = self.load_config(config_file)
        self.chunk_size = 8192  # 8KB chunks for reliable transfer
        self.timeout = 30
        self.retry_attempts = 3
        self.retry_delay = 5
        
        # Get node configurations
        self.nodes = self.config.get("NODES", {})
        
    def load_config(self, config_file):
        """Load configuration from file"""
        config = {}
        try:
            if os.path.exists(config_file):
                # Simple config loader - in production, use proper config parser
                with open(config_file, 'r') as f:
                    content = f.read()
                    # Extract basic config values
                    config = {
                        "NODES": {
                            "nodeA": {"host": "100.64.0.2", "port": 8889},
                            "nodeB": {"host": "100.64.0.3", "port": 8889},
                            "nodeC": {"host": "100.64.0.4", "port": 8889},
                            "nodeD": {"host": "100.64.0.5", "port": 8889}
                        }
                    }
        except Exception as e:
            print(f"⚠️ Could not load config file: {e}")
            config = {
                "NODES": {
                    "nodeA": {"host": "100.64.0.2", "port": 8889},
                    "nodeB": {"host": "100.64.0.3", "port": 8889},
                    "nodeC": {"host": "100.64.0.4", "port": 8889},
                    "nodeD": {"host": "100.64.0.5", "port": 8889}
                }
            }
        return config
    
    def calculate_file_hash(self, file_path):
        """Calculate SHA256 hash of a file"""
        sha256_hash = hashlib.sha256()
        try:
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    sha256_hash.update(chunk)
            return sha256_hash.hexdigest()
        except Exception as e:
            print(f"❌ Error calculating hash for {file_path}: {e}")
            return None
    
    def send_global_model_to_node(self, node_id, node_config, global_model_path):
        """
        Send global model to a specific node
        
        Args:
            node_id: ID of the target node (nodeA, nodeB, etc.)
            node_config: Configuration for the target node
            global_model_path: Path to the global model file
        """
        if not os.path.exists(global_model_path):
            print(f"❌ Global model file not found: {global_model_path}")
            return False
            
        file_size = os.path.getsize(global_model_path)
        file_hash = self.calculate_file_hash(global_model_path)
        
        if not file_hash:
            return False
            
        host = node_config["host"]
        port = node_config["port"]
        
        print(f"📤 Sending global model to {node_id} at {host}:{port}")
        print(f"📊 File size: {file_size} bytes")
        print(f"🔐 File hash: {file_hash}")
        
        for attempt in range(1, self.retry_attempts + 1):
            print(f"🔄 Attempt {attempt}/{self.retry_attempts} for {node_id}")
            
            try:
                success = self._send_file_single_attempt(
                    global_model_path, host, port, file_size, file_hash, node_id
                )
                if success:
                    print(f"✅ Global model sent successfully to {node_id} on attempt {attempt}")
                    return True
                else:
                    print(f"❌ Attempt {attempt} failed for {node_id}")
                    
            except Exception as e:
                print(f"❌ Attempt {attempt} failed for {node_id} with error: {e}")
            
            # Wait before retry (except on last attempt)
            if attempt < self.retry_attempts:
                print(f"⏳ Waiting {self.retry_delay} seconds before retry...")
                time.sleep(self.retry_delay)
        
        print(f"❌ All {self.retry_attempts} attempts failed for {node_id}")
        return False
    
    def _send_file_single_attempt(self, file_path, host, port, file_size, file_hash, node_id):
        """Single attempt to send a file to a node"""
        sock = None
        try:
            # Create socket connection
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(self.timeout)
            
            print(f"🔗 Connecting to {node_id} at {host}:{port}")
            sock.connect((host, port))
            
            # Send file metadata first
            metadata = {
                "file_type": "global_model",
                "file_name": "global_latest.h5",
                "file_size": file_size,
                "file_hash": file_hash,
                "timestamp": datetime.now().isoformat(),
                "sender": "PoCL"
            }
            
            metadata_json = json.dumps(metadata).encode('utf-8')
            metadata_length = len(metadata_json)
            
            # Send metadata length and metadata
            sock.send(metadata_length.to_bytes(4, byteorder='big'))
            sock.send(metadata_json)
            
            # Wait for server acknowledgment
            ack = sock.recv(1024).decode('utf-8')
            if ack != "READY":
                print(f"❌ {node_id} not ready: {ack}")
                return False
            
            # Send file data in chunks
            bytes_sent = 0
            with open(file_path, 'rb') as f:
                while True:
                    chunk = f.read(self.chunk_size)
                    if not chunk:
                        break
                    sock.send(chunk)
                    bytes_sent += len(chunk)
                    
                    # Progress indicator
                    progress = (bytes_sent / file_size) * 100
                    print(f"\r📈 {node_id} Progress: {progress:.1f}% ({bytes_sent}/{file_size} bytes)", end='', flush=True)
            
            print()  # New line after progress
            
            # Wait for final acknowledgment
            final_ack = sock.recv(1024).decode('utf-8')
            
            if final_ack == "SUCCESS":
                return True
            else:
                print(f"❌ Transfer failed to {node_id}: {final_ack}")
                return False
                
        except socket.timeout:
            print(f"❌ Connection timeout to {node_id} at {host}:{port}")
            return False
        except ConnectionRefusedError:
            print(f"❌ Connection refused by {node_id} at {host}:{port}")
            print(f"💡 Make sure {node_id} global model receiver is running")
            return False
        except Exception as e:
            print(f"❌ Error sending file to {node_id}: {e}")
            return False
        finally:
            if sock:
                sock.close()
    
    def distribute_global_model(self, global_model_path="global_latest.h5"):
        """
        Distribute global model to all nodes
        
        Args:
            global_model_path: Path to the global model file
        """
        if not os.path.exists(global_model_path):
            print(f"❌ Global model file not found: {global_model_path}")
            return False
        
        print("🚀 Starting global model distribution to all nodes...")
        print(f"📁 Global model: {global_model_path}")
        
        success_count = 0
        total_nodes = len(self.nodes)
        
        for node_id, node_config in self.nodes.items():
            print(f"\n📡 Distributing to {node_id}...")
            
            if self.send_global_model_to_node(node_id, node_config, global_model_path):
                success_count += 1
                print(f"✅ Successfully sent global model to {node_id}")
            else:
                print(f"❌ Failed to send global model to {node_id}")
        
        print(f"\n📊 Distribution Summary:")
        print(f"✅ Successful: {success_count}/{total_nodes} nodes")
        print(f"❌ Failed: {total_nodes - success_count}/{total_nodes} nodes")
        
        if success_count == total_nodes:
            print("🎉 Global model distributed to all nodes successfully!")
            return True
        elif success_count > 0:
            print("⚠️ Global model distributed to some nodes")
            return False
        else:
            print("❌ Failed to distribute global model to any node")
            return False
    
    def check_node_status(self, node_id, node_config):
        """Check if a node is reachable"""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(5)
            result = sock.connect_ex((node_config["host"], node_config["port"]))
            sock.close()
            return result == 0
        except Exception:
            return False
    
    def check_all_nodes_status(self):
        """Check status of all nodes"""
        print("🔍 Checking status of all nodes...")
        
        for node_id, node_config in self.nodes.items():
            if self.check_node_status(node_id, node_config):
                print(f"✅ {node_id} is reachable at {node_config['host']}:{node_config['port']}")
            else:
                print(f"❌ {node_id} is not reachable at {node_config['host']}:{node_config['port']}")

def main():
    """Main function for standalone execution"""
    print("🔧 PoCL Global Model Distributor")
    print("=" * 50)
    
    distributor = GlobalModelDistributor()
    
    # Check all nodes status
    distributor.check_all_nodes_status()
    
    # Distribute global model
    global_model_path = "global_latest.h5"
    if os.path.exists(global_model_path):
        return distributor.distribute_global_model(global_model_path)
    else:
        print(f"❌ Global model file not found: {global_model_path}")
        print("💡 Please run aggregation first to create the global model")
        return False

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)
