#!/usr/bin/env python3
"""
Configuration Manager for PoCL Blockchain Settings
Manages blockchain configuration settings that can be updated via web interface
"""

import os
import json
from datetime import datetime
from typing import Dict, Any, Optional

class ConfigManager:
    """Manages PoCL blockchain configuration settings"""
    
    def __init__(self, config_file: str = "blockchain_config.json"):
        self.config_file = config_file
        self.default_config = self._get_default_config()
        self.config = self._load_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration values"""
        return {
            "blockchain": {
                "network": "sepolia",
                "web3_providers": [
                    "https://sepolia.infura.io/v3/68b2fb49dbda4903b00ba76025d91cd7",
                    "https://rpc.sepolia.org",
                    "https://sepolia.gateway.tenderly.co"
                ],
                "contract_address": "0xE3699602114a022D61F93DAFC556896aAca9B732",
                "contract_abi_path": "contract_abi.json",
                "erc20_address": "0xA8B6CD0D111CaC94962efE574429C3FF0d6aDaeb",
                "erc20_abi_path": "erc20_abi.json",
                "validator_address": "0xf9a263037eCBD4D52A41afe149d163ea9EF9E027",
                "validator_private_key": "0x7238ccb430a3dba535a4ce0f78821c7445171138465eb07d3510cb54b33cd501",
                "token_reward_amount": "10000000000000000000",  # 10 tokens with 18 decimals
                "gas_limit": 900000,
                "gas_price_multiplier": 1.2
            },
            "aggregation": {
                "node_dirs": ["../nodeA", "../nodeB", "../nodeC", "../nodeD"],
                "model_filename": "model_best.h5",
                "metadata_filename": "metadata.json",
                "accuracy_threshold": 0.5,
                "submit_without_rewards": True
            },
            "system": {
                "last_updated": None,
                "version": "1.0.0",
                "auto_save": True
            }
        }
    
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from file or create default"""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
                    # Merge with defaults to ensure all keys exist
                    return self._merge_configs(self.default_config, config)
            except Exception as e:
                print(f"⚠️ Error loading config: {e}")
                return self.default_config.copy()
        else:
            # Create default config file
            self._save_config(self.default_config)
            return self.default_config.copy()
    
    def _merge_configs(self, default: Dict, user: Dict) -> Dict:
        """Merge user config with defaults"""
        result = default.copy()
        for key, value in user.items():
            if isinstance(value, dict) and key in result and isinstance(result[key], dict):
                result[key] = self._merge_configs(result[key], value)
            else:
                result[key] = value
        return result
    
    def _save_config(self, config: Dict[str, Any]) -> bool:
        """Save configuration to file"""
        try:
            config["system"]["last_updated"] = datetime.now().isoformat()
            with open(self.config_file, 'w') as f:
                json.dump(config, f, indent=2)
            return True
        except Exception as e:
            print(f"❌ Error saving config: {e}")
            return False
    
    def get_config(self) -> Dict[str, Any]:
        """Get current configuration"""
        return self.config.copy()
    
    def get_blockchain_config(self) -> Dict[str, Any]:
        """Get blockchain-specific configuration"""
        return self.config.get("blockchain", {})
    
    def get_aggregation_config(self) -> Dict[str, Any]:
        """Get aggregation-specific configuration"""
        return self.config.get("aggregation", {})
    
    def update_config(self, section: str, key: str, value: Any) -> bool:
        """Update a specific configuration value"""
        try:
            if section not in self.config:
                self.config[section] = {}
            
            self.config[section][key] = value
            self.config["system"]["last_updated"] = datetime.now().isoformat()
            
            return self._save_config(self.config)
        except Exception as e:
            print(f"❌ Error updating config: {e}")
            return False
    
    def update_blockchain_config(self, updates: Dict[str, Any]) -> bool:
        """Update blockchain configuration"""
        try:
            for key, value in updates.items():
                self.config["blockchain"][key] = value
            
            self.config["system"]["last_updated"] = datetime.now().isoformat()
            return self._save_config(self.config)
        except Exception as e:
            print(f"❌ Error updating blockchain config: {e}")
            return False
    
    def update_aggregation_config(self, updates: Dict[str, Any]) -> bool:
        """Update aggregation configuration"""
        try:
            for key, value in updates.items():
                self.config["aggregation"][key] = value
            
            self.config["system"]["last_updated"] = datetime.now().isoformat()
            return self._save_config(self.config)
        except Exception as e:
            print(f"❌ Error updating aggregation config: {e}")
            return False
    
    def reset_to_defaults(self) -> bool:
        """Reset configuration to defaults"""
        try:
            self.config = self.default_config.copy()
            return self._save_config(self.config)
        except Exception as e:
            print(f"❌ Error resetting config: {e}")
            return False
    
    def validate_config(self) -> Dict[str, Any]:
        """Validate current configuration"""
        errors = []
        warnings = []
        
        # Validate blockchain config
        blockchain = self.config.get("blockchain", {})
        
        # Check required fields
        required_fields = [
            "contract_address", "validator_address", "validator_private_key"
        ]
        
        for field in required_fields:
            if not blockchain.get(field):
                errors.append(f"Missing required field: {field}")
        
        # Validate Ethereum addresses
        if blockchain.get("contract_address") and not self._is_valid_ethereum_address(blockchain["contract_address"]):
            errors.append("Invalid contract address format")
        
        if blockchain.get("validator_address") and not self._is_valid_ethereum_address(blockchain["validator_address"]):
            errors.append("Invalid validator address format")
        
        if blockchain.get("erc20_address") and not self._is_valid_ethereum_address(blockchain["erc20_address"]):
            errors.append("Invalid ERC20 address format")
        
        # Validate private key
        if blockchain.get("validator_private_key") and not self._is_valid_private_key(blockchain["validator_private_key"]):
            errors.append("Invalid private key format")
        
        # Check file paths
        if blockchain.get("contract_abi_path") and not os.path.exists(blockchain["contract_abi_path"]):
            warnings.append(f"Contract ABI file not found: {blockchain['contract_abi_path']}")
        
        if blockchain.get("erc20_abi_path") and not os.path.exists(blockchain["erc20_abi_path"]):
            warnings.append(f"ERC20 ABI file not found: {blockchain['erc20_abi_path']}")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings
        }
    
    def _is_valid_ethereum_address(self, address: str) -> bool:
        """Validate Ethereum address format"""
        if not address or not isinstance(address, str):
            return False
        
        # Basic format check
        if not address.startswith("0x") or len(address) != 42:
            return False
        
        try:
            # Check if it's a valid hex string
            int(address[2:], 16)
            return True
        except ValueError:
            return False
    
    def _is_valid_private_key(self, private_key: str) -> bool:
        """Validate private key format"""
        if not private_key or not isinstance(private_key, str):
            return False
        
        # Basic format check
        if not private_key.startswith("0x") or len(private_key) != 66:
            return False
        
        try:
            # Check if it's a valid hex string
            int(private_key[2:], 16)
            return True
        except ValueError:
            return False
    
    def export_config(self) -> str:
        """Export configuration as JSON string"""
        return json.dumps(self.config, indent=2)
    
    def import_config(self, config_json: str) -> bool:
        """Import configuration from JSON string"""
        try:
            imported_config = json.loads(config_json)
            # Validate the imported config structure
            if not isinstance(imported_config, dict):
                return False
            
            # Merge with defaults to ensure structure
            self.config = self._merge_configs(self.default_config, imported_config)
            return self._save_config(self.config)
        except Exception as e:
            print(f"❌ Error importing config: {e}")
            return False

# Global config manager instance
config_manager = ConfigManager()
