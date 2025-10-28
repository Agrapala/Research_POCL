#!/usr/bin/env python3
"""
PoCL Server Startup Script
Starts the file transfer server and runs aggregation when models are received
"""

import os
import sys
import time
import threading
import subprocess
from datetime import datetime

class PoCLServerManager:
    def __init__(self):
        self.server_running = False
        self.aggregation_running = False
        self.received_models_dir = "received_models"
        self.last_aggregation_time = 0
        self.aggregation_interval = 300  # 5 minutes
        
    def start_file_transfer_server(self):
        """Start the file transfer server in a separate thread"""
        def run_server():
            try:
                from file_transfer_server import FileTransferServer
                server = FileTransferServer()
                self.server_running = True
                server.start_server()
            except Exception as e:
                print(f"❌ Error starting file transfer server: {e}")
                self.server_running = False
        
        server_thread = threading.Thread(target=run_server)
        server_thread.daemon = True
        server_thread.start()
        
        # Wait a moment to ensure server starts
        time.sleep(2)
        return self.server_running
    
    def check_for_new_models(self):
        """Check if new models have been received"""
        if not os.path.exists(self.received_models_dir):
            return False
        
        # Check each node directory for new models
        for node_dir in os.listdir(self.received_models_dir):
            node_path = os.path.join(self.received_models_dir, node_dir)
            if os.path.isdir(node_path):
                model_path = os.path.join(node_path, "model_best.h5")
                metadata_path = os.path.join(node_path, "metadata.json")
                
                if os.path.exists(model_path) and os.path.exists(metadata_path):
                    # Check if model is newer than last aggregation
                    model_mtime = os.path.getmtime(model_path)
                    if model_mtime > self.last_aggregation_time:
                        return True
        
        return False
    
    def run_aggregation(self):
        """Run the aggregation process"""
        if self.aggregation_running:
            print("⚠️ Aggregation already running, skipping...")
            return
        
        self.aggregation_running = True
        print("🔄 Starting aggregation process...")
        
        try:
            # Run aggregate.py
            result = subprocess.run([sys.executable, "aggregate.py"], 
                                 capture_output=True, text=True, timeout=600)
            
            if result.returncode == 0:
                print("✅ Aggregation completed successfully")
                self.last_aggregation_time = time.time()
                
                # Check if global model was created and distribute it
                if os.path.exists("global_latest.h5"):
                    print("🔄 Global model found, distribution will be handled by aggregate.py")
                else:
                    print("⚠️ Global model not found after aggregation")
            else:
                print(f"❌ Aggregation failed: {result.stderr}")
                
        except subprocess.TimeoutExpired:
            print("❌ Aggregation timed out")
        except Exception as e:
            print(f"❌ Error running aggregation: {e}")
        finally:
            self.aggregation_running = False
    
    def monitor_and_aggregate(self):
        """Monitor for new models and run aggregation when needed"""
        print("👀 Monitoring for new models...")
        
        while self.server_running:
            try:
                if self.check_for_new_models():
                    print("🆕 New models detected, starting aggregation...")
                    self.run_aggregation()
                
                # Wait before next check
                time.sleep(30)  # Check every 30 seconds
                
            except KeyboardInterrupt:
                print("\n🛑 Monitoring stopped by user")
                break
            except Exception as e:
                print(f"❌ Error in monitoring loop: {e}")
                time.sleep(10)
    
    def start(self):
        """Start the PoCL server manager"""
        print("🚀 Starting PoCL Server Manager")
        print("=" * 50)
        
        # Start file transfer server
        if not self.start_file_transfer_server():
            print("❌ Failed to start file transfer server")
            return False
        
        print("✅ File transfer server started")
        print("👀 Starting model monitoring...")
        
        try:
            # Start monitoring in main thread
            self.monitor_and_aggregate()
        except KeyboardInterrupt:
            print("\n🛑 Shutting down PoCL Server Manager...")
        finally:
            self.server_running = False
            print("🔚 PoCL Server Manager stopped")
        
        return True

def main():
    """Main function"""
    print("🔧 PoCL Server Manager")
    print("=" * 50)
    print("This script will:")
    print("1. Start the file transfer server")
    print("2. Monitor for new model files")
    print("3. Automatically run aggregation when models are received")
    print("4. Handle multiple nodes sending models")
    print("=" * 50)
    
    manager = PoCLServerManager()
    manager.start()

if __name__ == "__main__":
    main()
