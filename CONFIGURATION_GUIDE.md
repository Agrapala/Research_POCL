# ⚙️ PoCL Configuration Management Guide

## Overview
The PoCL web interface now includes a comprehensive configuration management system that allows you to change blockchain settings, validator addresses, contract addresses, and other parameters directly from the web UI.

## 🚀 Features

### ✅ **Web-Based Configuration**
- **No Code Changes**: Update settings through the web interface
- **Real-time Validation**: Instant validation of configuration changes
- **Import/Export**: Backup and restore configuration settings
- **Connection Testing**: Test blockchain connections before saving

### ✅ **Blockchain Settings**
- **Contract Address**: PoCL smart contract address
- **Validator Address**: Your validator wallet address
- **Private Key**: Validator private key (securely stored)
- **ERC-20 Token**: Reward token contract address
- **Web3 Providers**: Multiple RPC endpoints for failover
- **Gas Settings**: Gas limit and price multipliers

### ✅ **Aggregation Settings**
- **Node Directories**: Paths to node directories
- **Model Files**: Default model and metadata filenames
- **Accuracy Threshold**: Minimum accuracy for model acceptance
- **Reward Settings**: Enable/disable token rewards

## 🎯 How to Use

### 1. **Access Configuration**
1. Start the web interface: `python start_web_interface.py`
2. Open `http://localhost:5004`
3. Click **"AI Configuration"** in the navigation menu

### 2. **Update Blockchain Settings**
1. Go to **"Blockchain Settings"** tab
2. Update the following fields:
   - **Contract Address**: Your PoCL smart contract address
   - **Validator Address**: Your wallet address
   - **Private Key**: Your private key (keep secure!)
   - **ERC-20 Address**: Token contract for rewards
   - **Web3 Providers**: RPC endpoints (one per line)

3. Click **"Save Blockchain Configuration"**
4. Click **"Test Connection"** to verify settings

### 3. **Update Aggregation Settings**
1. Go to **"Neural Aggregation"** tab
2. Configure:
   - **Accuracy Threshold**: Minimum model accuracy
   - **Model Filename**: Default model file name
   - **Node Directories**: Paths to node folders
   - **Submit Without Rewards**: Toggle reward system

3. Click **"Save Aggregation Configuration"**

### 4. **System Management**
1. Go to **"System Settings"** tab
2. Use these features:
   - **Export Configuration**: Download current settings
   - **Import Configuration**: Upload settings file
   - **Reset to Defaults**: Restore original settings

## 🔧 Configuration Structure

### Blockchain Configuration
```json
{
  "blockchain": {
    "network": "sepolia",
    "contract_address": "0xE3699602114a022D61F93DAFC556896aAca9B732",
    "validator_address": "0xf9a263037eCBD4D52A41afe149d163ea9EF9E027",
    "validator_private_key": "0x7238ccb430a3dba535a4ce0f78821c7445171138465eb07d3510cb54b33cd501",
    "erc20_address": "0xA8B6CD0D111CaC94962efE574429C3FF0d6aDaeb",
    "token_reward_amount": "10000000000000000000",
    "gas_limit": 900000,
    "gas_price_multiplier": 1.2,
    "web3_providers": [
      "https://sepolia.infura.io/v3/68b2fb49dbda4903b00ba76025d91cd7",
      "https://rpc.sepolia.org"
    ]
  }
}
```

### Aggregation Configuration
```json
{
  "aggregation": {
    "node_dirs": ["../nodeA", "../nodeB", "../nodeC", "../nodeD"],
    "model_filename": "model_best.h5",
    "metadata_filename": "metadata.json",
    "accuracy_threshold": 0.5,
    "submit_without_rewards": true
  }
}
```

## 🛡️ Security Features

### **Private Key Protection**
- Private keys are stored securely in the configuration file
- Web interface masks private key input
- Validation ensures proper key format

### **Address Validation**
- Ethereum address format validation
- Contract address verification
- Real-time validation feedback

### **Connection Testing**
- Test blockchain connections before saving
- Multiple provider failover testing
- Connection status monitoring

## 📁 Files Created

### **Configuration Files**
- `blockchain_config.json` - Main configuration file
- `config_manager.py` - Configuration management system

### **Web Interface**
- `templates/configuration.html` - Configuration web page
- Updated `web_interface.py` - Configuration API endpoints
- Updated `aggregate.py` - Uses configuration from file

## 🔄 API Endpoints

### **Configuration Management**
- `GET /api/config` - Get full configuration
- `GET /api/config/blockchain` - Get blockchain settings
- `POST /api/config/blockchain` - Update blockchain settings
- `GET /api/config/aggregation` - Get aggregation settings
- `POST /api/config/aggregation` - Update aggregation settings

### **Validation & Testing**
- `POST /api/config/validate` - Validate configuration
- `POST /api/config/test_connection` - Test blockchain connection
- `POST /api/config/reset` - Reset to defaults

### **Import/Export**
- `GET /api/config/export` - Export configuration
- `POST /api/config/import` - Import configuration

## 🎯 Usage Examples

### **Change Contract Address**
1. Go to Configuration → Blockchain Settings
2. Update "Contract Address" field
3. Click "Save Blockchain Configuration"
4. Click "Test Connection" to verify

### **Update Validator Settings**
1. Go to Configuration → Blockchain Settings
2. Update "Validator Address" and "Private Key"
3. Save configuration
4. Test connection to ensure settings work

### **Modify Node Directories**
1. Go to Configuration → Neural Aggregation
2. Update "Node Directories" (one per line)
3. Save aggregation configuration

### **Export/Import Settings**
1. Go to Configuration → System Settings
2. Click "Export Configuration" to download
3. Click "Import Configuration" to upload settings

## ⚠️ Important Notes

### **Security Considerations**
- **Never share your private key** with anyone
- **Keep configuration files secure** and backed up
- **Use test networks** for development
- **Validate addresses** before saving

### **Best Practices**
- **Test connections** before saving changes
- **Export configuration** before major changes
- **Use multiple RPC providers** for reliability
- **Monitor gas prices** for cost optimization

### **Troubleshooting**
- **Check address format**: Must start with "0x" and be 42 characters
- **Verify RPC endpoints**: Test each provider URL
- **Validate private key**: Must be 66 characters including "0x"
- **Check file permissions**: Ensure config file is writable

## 🚀 Benefits

### **For Developers**
- **No code changes** needed for configuration updates
- **Real-time validation** prevents configuration errors
- **Easy testing** of different blockchain networks
- **Version control** for configuration changes

### **For Users**
- **User-friendly interface** for complex settings
- **Visual feedback** for configuration status
- **Import/export** for easy backup and restore
- **Connection testing** ensures settings work

### **For Operations**
- **Centralized configuration** management
- **Validation prevents** deployment issues
- **Easy rollback** to previous configurations
- **Monitoring** of configuration status

## 🎉 Result

You can now easily change blockchain settings, validator addresses, contract addresses, and other parameters directly from the web interface without modifying code files. The system provides:

- ✅ **Web-based configuration management**
- ✅ **Real-time validation and testing**
- ✅ **Secure private key handling**
- ✅ **Import/export functionality**
- ✅ **Connection testing**
- ✅ **Professional AI-themed interface**

The configuration system makes it easy to manage your PoCL blockchain settings through a modern, professional web interface! 🚀⚙️🧠
