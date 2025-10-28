#!/usr/bin/env python3
"""
File Transfer Server for PoCL
Receives model files and metadata from nodes over Tailscale network
"""

import os
import json
import socket
import threading
import hashlib
from datetime import datetime
import time

class FileTransferServer:
    def __init__(self, host="0.0.0.0", port=8888, receive_dir="received_models"):
        """
        Initialize the file transfer server
        
        Args:
            host: Host address to bind to (0.0.0.0 for all interfaces)
            port: Port number to listen on
            receive_dir: Directory to save received files
        """
        self.host = host
        self.port = port
        self.receive_dir = receive_dir
        self.chunk_size = 8192  # 8KB chunks
        self.running = False
        
        # Create receive directory if it doesn't exist
        os.makedirs(self.receive_dir, exist_ok=True)
        
        # Log file for tracking transfers
        self.log_file = os.path.join(self.receive_dir, "transfer_log.txt")
        
    def log_transfer(self, message):
        """Log transfer events to file and console"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_message = f"[{timestamp}] {message}"
        print(log_message)
        
        try:
            with open(self.log_file, "a", encoding="utf-8") as f:
                f.write(log_message + "\n")
        except Exception as e:
            print(f"⚠️ Failed to write to log file: {e}")
    
    def calculate_file_hash(self, file_path):
        """Calculate SHA256 hash of a file"""
        sha256_hash = hashlib.sha256()
        try:
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    sha256_hash.update(chunk)
            return sha256_hash.hexdigest()
        except Exception as e:
            self.log_transfer(f"❌ Error calculating hash for {file_path}: {e}")
            return None
    
    def handle_client(self, client_socket, client_address):
        """Handle a single client connection"""
        try:
            self.log_transfer(f"🔗 New connection from {client_address}")
            
            # Receive metadata length
            metadata_length_bytes = client_socket.recv(4)
            if len(metadata_length_bytes) != 4:
                self.log_transfer("❌ Invalid metadata length received")
                return
            
            metadata_length = int.from_bytes(metadata_length_bytes, byteorder='big')
            
            # Receive metadata
            metadata_bytes = b""
            while len(metadata_bytes) < metadata_length:
                chunk = client_socket.recv(min(metadata_length - len(metadata_bytes), 4096))
                if not chunk:
                    self.log_transfer("❌ Connection lost while receiving metadata")
                    return
                metadata_bytes += chunk
            
            try:
                metadata = json.loads(metadata_bytes.decode('utf-8'))
            except json.JSONDecodeError as e:
                self.log_transfer(f"❌ Invalid JSON metadata: {e}")
                return
            
            self.log_transfer(f"📋 Received metadata: {metadata}")
            
            # Send acknowledgment
            client_socket.send(b"READY")
            
            # Determine file path
            file_type = metadata.get("file_type", "unknown")
            file_name = metadata.get("file_name", "unknown_file")
            node_id = metadata.get("node_id", "unknown_node")
            expected_size = metadata.get("file_size", 0)
            expected_hash = metadata.get("file_hash", "")
            
            # Create node-specific directory
            node_dir = os.path.join(self.receive_dir, node_id)
            os.makedirs(node_dir, exist_ok=True)
            
            # Determine final file path
            if file_type == "model":
                final_path = os.path.join(node_dir, "model_best.h5")
            elif file_type == "metadata":
                final_path = os.path.join(node_dir, "metadata.json")
            else:
                final_path = os.path.join(node_dir, file_name)
            
            # Receive file data
            self.log_transfer(f"📥 Receiving {file_type} file: {file_name}")
            bytes_received = 0
            
            with open(final_path, 'wb') as f:
                while bytes_received < expected_size:
                    chunk = client_socket.recv(min(self.chunk_size, expected_size - bytes_received))
                    if not chunk:
                        self.log_transfer("❌ Connection lost while receiving file data")
                        return
                    
                    f.write(chunk)
                    bytes_received += len(chunk)
                    
                    # Progress indicator
                    progress = (bytes_received / expected_size) * 100
                    print(f"\r📈 Progress: {progress:.1f}% ({bytes_received}/{expected_size} bytes)", end='', flush=True)
            
            print()  # New line after progress
            
            # Verify file
            if bytes_received != expected_size:
                self.log_transfer(f"❌ File size mismatch: expected {expected_size}, received {bytes_received}")
                client_socket.send(b"SIZE_MISMATCH")
                return
            
            # Verify hash
            actual_hash = self.calculate_file_hash(final_path)
            if actual_hash != expected_hash:
                self.log_transfer(f"❌ Hash mismatch: expected {expected_hash}, got {actual_hash}")
                client_socket.send(b"HASH_MISMATCH")
                return
            
            # Success
            self.log_transfer(f"✅ File received successfully: {final_path}")
            self.log_transfer(f"🔐 Hash verified: {actual_hash}")
            
            # Copy to main PoCL directory for aggregation
            if file_type == "model":
                main_model_path = os.path.join("..", "nodeA", "model_best.h5")
                try:
                    import shutil
                    shutil.copy2(final_path, main_model_path)
                    self.log_transfer(f"📋 Model copied to aggregation directory: {main_model_path}")
                except Exception as e:
                    self.log_transfer(f"⚠️ Failed to copy model to aggregation directory: {e}")
            
            elif file_type == "metadata":
                main_metadata_path = os.path.join("..", "nodeA", "metadata.json")
                try:
                    import shutil
                    shutil.copy2(final_path, main_metadata_path)
                    self.log_transfer(f"📋 Metadata copied to aggregation directory: {main_metadata_path}")
                except Exception as e:
                    self.log_transfer(f"⚠️ Failed to copy metadata to aggregation directory: {e}")
            
            client_socket.send(b"SUCCESS")
            
        except Exception as e:
            self.log_transfer(f"❌ Error handling client {client_address}: {e}")
            try:
                client_socket.send(b"ERROR")
            except:
                pass
        finally:
            client_socket.close()
    
    def start_server(self):
        """Start the file transfer server"""
        try:
            server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server_socket.bind((self.host, self.port))
            server_socket.listen(5)
            
            self.running = True
            self.log_transfer(f"🚀 File transfer server started on {self.host}:{self.port}")
            self.log_transfer(f"📁 Receiving files to: {os.path.abspath(self.receive_dir)}")
            self.log_transfer("⏳ Waiting for connections...")
            
            while self.running:
                try:
                    client_socket, client_address = server_socket.accept()
                    
                    # Handle each client in a separate thread
                    client_thread = threading.Thread(
                        target=self.handle_client,
                        args=(client_socket, client_address)
                    )
                    client_thread.daemon = True
                    client_thread.start()
                    
                except KeyboardInterrupt:
                    self.log_transfer("🛑 Server shutdown requested")
                    break
                except Exception as e:
                    self.log_transfer(f"❌ Server error: {e}")
                    time.sleep(1)
            
        except Exception as e:
            self.log_transfer(f"❌ Failed to start server: {e}")
        finally:
            try:
                server_socket.close()
            except:
                pass
            self.log_transfer("🔚 Server stopped")
    
    def stop_server(self):
        """Stop the server gracefully"""
        self.running = False

def main():
    """Main function for standalone execution"""
    print("🔧 PoCL File Transfer Server")
    print("=" * 50)
    
    # Configuration
    HOST = "0.0.0.0"  # Listen on all interfaces
    PORT = 8888
    RECEIVE_DIR = "received_models"
    
    server = FileTransferServer(HOST, PORT, RECEIVE_DIR)
    
    try:
        server.start_server()
    except KeyboardInterrupt:
        print("\n🛑 Shutting down server...")
        server.stop_server()

if __name__ == "__main__":
    main()
