import os, json, hashlib, time
import numpy as np
from tensorflow.keras.models import load_model
from cnn_model import build_model
from web3 import Web3
import requests
from config_manager import config_manager

# === Load Configuration ===
config = config_manager.get_config()
blockchain_config = config.get('blockchain', {})
aggregation_config = config.get('aggregation', {})

# === Aggregation Config ===
NODE_DIRS = aggregation_config.get('node_dirs', ['../nodeA', '../nodeB', '../nodeC', '../nodeD'])
MODEL_FILENAME = aggregation_config.get('model_filename', 'model_best.h5')
METADATA_FILENAME = aggregation_config.get('metadata_filename', 'metadata.json')
ACCURACY_THRESHOLD = aggregation_config.get('accuracy_threshold', 0.5)
SUBMIT_WITHOUT_REWARDS = aggregation_config.get('submit_without_rewards', True)

# === Blockchain Config ===
WEB3_PROVIDERS = blockchain_config.get('web3_providers', [
    "https://sepolia.infura.io/v3/68b2fb49dbda4903b00ba76025d91cd7",
    "https://rpc.sepolia.org",
    "https://sepolia.gateway.tenderly.co"
])
CONTRACT_ADDRESS = blockchain_config.get('contract_address', "0xE3699602114a022D61F93DAFC556896aAca9B732")
CONTRACT_ABI_PATH = blockchain_config.get('contract_abi_path', "contract_abi.json")
ERC20_ADDRESS = blockchain_config.get('erc20_address', "0xA8B6CD0D111CaC94962efE574429C3FF0d6aDaeb")
ERC20_ABI_PATH = blockchain_config.get('erc20_abi_path', "erc20_abi.json")
VALIDATOR_ADDRESS = blockchain_config.get('validator_address', "0xf9a263037eCBD4D52A41afe149d163ea9EF9E027")
VALIDATOR_PRIVATE_KEY = blockchain_config.get('validator_private_key', "0x7238ccb430a3dba535a4ce0f78821c7445171138465eb07d3510cb54b33cd501")
TOKEN_REWARD_AMOUNT = int(blockchain_config.get('token_reward_amount', "10000000000000000000"))  # 10 tokens with 18 decimals
GAS_LIMIT = blockchain_config.get('gas_limit', 900000)
GAS_PRICE_MULTIPLIER = blockchain_config.get('gas_price_multiplier', 1.2)

# === Helpers ===
def file_sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()

# === Load ABIs and Web3 ===
with open(CONTRACT_ABI_PATH, "r") as f:
    contract_abi = json.load(f)

with open(ERC20_ABI_PATH, "r") as f:
    erc20_abi = json.load(f)

def initialize_web3():
    for url in WEB3_PROVIDERS:
        try:
            w3 = Web3(Web3.HTTPProvider(url, request_kwargs={"timeout": 30}))
            if w3.is_connected():
                print(f"🔗 Connected to Sepolia via: {url}")
                return w3
        except Exception as e:
            print(f"⚠️ Provider failed {url}: {e}")
    raise RuntimeError("No working Sepolia RPC provider available")

w3 = initialize_web3()
contract = w3.eth.contract(address=w3.to_checksum_address(CONTRACT_ADDRESS), abi=contract_abi)
erc20_contract = w3.eth.contract(address=w3.to_checksum_address(ERC20_ADDRESS), abi=erc20_abi)

def switch_provider():
    """Rotate to next available provider on rate-limit/errors."""
    current = WEB3_PROVIDERS.pop(0)
    WEB3_PROVIDERS.append(current)
    return initialize_web3()

def build_fees(w3_inst):
    latest = w3_inst.eth.get_block('latest')
    base_fee = latest.get('baseFeePerGas', w3_inst.eth.gas_price)
    # Fallback for max_priority_fee method
    try:
        priority = w3_inst.eth.max_priority_fee
        priority_fee = priority if isinstance(priority, int) else priority()
    except Exception:
        priority_fee = int(2e9)
    max_fee = int(base_fee + 2 * priority_fee)
    return max_fee, priority_fee

def send_tx_with_retry(build_fn, desc):
    """Send a transaction with provider rotation and exponential backoff on 429."""
    backoff = 1
    for attempt in range(1, 6):
        try:
            max_fee, priority_fee = build_fees(w3)
            nonce = w3.eth.get_transaction_count(w3.to_checksum_address(VALIDATOR_ADDRESS))
            tx = build_fn(nonce, max_fee, priority_fee)
            signed = w3.eth.account.sign_transaction(tx, private_key=VALIDATOR_PRIVATE_KEY)
            tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
            receipt = w3.eth.wait_for_transaction_receipt(tx_hash)
            return tx_hash, receipt
        except Exception as e:
            msg = str(e)
            if any(code in msg for code in ["429", "rate limit", "Too Many Requests"]):
                print(f"⚠️ {desc} hit rate limit (attempt {attempt}). Rotating provider and retrying...")
                try:
                    new_w3 = switch_provider()
                    globals()['w3'] = new_w3
                    # Re-create contracts on new provider
                    globals()['contract'] = new_w3.eth.contract(address=new_w3.to_checksum_address(CONTRACT_ADDRESS), abi=contract_abi)
                    globals()['erc20_contract'] = new_w3.eth.contract(address=new_w3.to_checksum_address(ERC20_ADDRESS), abi=erc20_abi)
                except Exception as re:
                    print(f"⚠️ Provider rotation failed: {re}")
                time.sleep(backoff)
                backoff = min(backoff * 2, 10)
                continue
            # Non-rate-limit error -> rethrow
            raise

# === Aggregation ===
weights_list, sample_counts, contributors, contributor_names = [], [], [], []
node_accuracies, valid_nodes = [], []
rewarded_nodes, penalized_nodes = [], []

for nd in NODE_DIRS:
    model_path = os.path.join(nd, MODEL_FILENAME)
    meta_path = os.path.join(nd, METADATA_FILENAME)

    if not os.path.exists(meta_path):
        print(f"⚠️ Node {nd} missing metadata.json → skipped")
        continue

    with open(meta_path, "r") as f:
        md = json.load(f)

    n = int(md.get("num_samples", 1))
    addr = md.get("address", "0x0")
    name = md.get("name", "UNKNOWN")
    acc = float(md.get("val_accuracy", 0))

    contributors.append(addr)
    contributor_names.append(name)

    if not os.path.exists(model_path) or acc < ACCURACY_THRESHOLD:
        print(f"❌ Node {nd} rejected: no model or low accuracy ({acc:.4f}) → Penalty")
        penalized_nodes.append(addr)
        continue

    node_model = load_model(model_path, compile=False)
    weights_list.append(node_model.get_weights())
    sample_counts.append(max(1, n))
    node_accuracies.append(acc)
    valid_nodes.append(nd)
    rewarded_nodes.append(addr)

    print(f"✅ Node {nd} accepted: samples={n}, acc={acc:.4f}, name={name} → Reward")

if not weights_list:
    raise RuntimeError("No valid node models to aggregate")

# === PoCL Consensus (Validation + Aggregation) ===
start_pocl = time.time()
total_samples = sum(sample_counts)
avg_weights = []

for layer_idx in range(len(weights_list[0])):
    layer_accum = sum(w[layer_idx] * s for w, s in zip(weights_list, sample_counts))
    avg_weights.append(layer_accum / total_samples)

global_model = build_model()
global_model.set_weights(avg_weights)

# Save global model with proper file handling
import tempfile
import shutil

global_model_path = 'global_model_pocl.h5'
global_latest_path = "global_latest_pocl.h5"

# Create temporary files first to avoid locking issues
temp_model_path = tempfile.mktemp(suffix='.h5')
temp_latest_path = tempfile.mktemp(suffix='.h5')

try:
    # Save to temporary files first
    global_model.save(temp_model_path)
    global_model.save(temp_latest_path)
    
    # Move to final locations
    shutil.move(temp_model_path, global_model_path)
    shutil.move(temp_latest_path, global_latest_path)
    
    print(f"✅ Global model saved successfully to {global_model_path}")
    print(f"✅ Latest model saved successfully to {global_latest_path}")
    
except Exception as e:
    print(f"❌ Error saving global model: {e}")
    # Clean up temporary files if they exist
    for temp_file in [temp_model_path, temp_latest_path]:
        if os.path.exists(temp_file):
            try:
                os.remove(temp_file)
            except:
                pass
    raise e

fed_acc = sum(a * s for a, s in zip(node_accuracies, sample_counts)) / total_samples
final_hash = file_sha256(global_model_path)
end_pocl = time.time()

print("\n=== Aggregation Summary ===")
print(f"✅ Global model saved: {global_model_path}")
print(f"📊 Federated Validation Accuracy: {fed_acc:.4f}")
print(f"🔐 Final Global Model Hash: {final_hash}")
print(f"🕒 Timestamp (UTC): {time.strftime('%Y-%m-%dT%H:%M:%S', time.gmtime())}")
print(f"👥 Contributors: {contributor_names}")
print(f"🏆 Rewarded: {rewarded_nodes}")
print(f"⚠️ Penalized: {penalized_nodes}")
print(f"⏱️ PoCL Validation Duration: {end_pocl - start_pocl:.2f} sec")

# === Blockchain Submission (with error handling) ===
try:
    print(f"\n=== Blockchain Submission ===")
    print("🔗 Connecting to blockchain...")
    
    # Check blockchain connection
    if not w3.is_connected():
        raise Exception("Cannot connect to blockchain network")
    
    # === Approve ERC-20 tokens for PoCL contract ===
    # Skip approvals if submitting without rewards
    SUBMIT_WITHOUT_REWARDS = True
    if not SUBMIT_WITHOUT_REWARDS:
        print("💰 Approving ERC-20 tokens...")
        allowance = erc20_contract.functions.allowance(
            w3.to_checksum_address(VALIDATOR_ADDRESS),
            w3.to_checksum_address(CONTRACT_ADDRESS)
        ).call()
        required = TOKEN_REWARD_AMOUNT * max(1, len(rewarded_nodes))
        if allowance < required:
            def build_approve(nonce, max_fee, priority_fee):
                return erc20_contract.functions.approve(
                    w3.to_checksum_address(CONTRACT_ADDRESS),
                    required
                ).build_transaction({
                    'from': w3.to_checksum_address(VALIDATOR_ADDRESS),
                    'chainId': w3.eth.chain_id,
                    'nonce': nonce,
                    'gas': 100000,
                    'maxFeePerGas': max_fee,
                    'maxPriorityFeePerGas': priority_fee
                })
            approve_hash, _ = send_tx_with_retry(build_approve, "ERC-20 approve")
            print(f"✅ ERC-20 tokens approved: {approve_hash.hex()}")
        else:
            print("✅ Sufficient allowance already set")

    # === Submit model to blockchain ===
    print("📤 Submitting model to blockchain...")
    # Preflight call to catch reverts
    try:
        # If submitting without rewards, zero out arrays
        if SUBMIT_WITHOUT_REWARDS:
            _rewarded = []
            _penalized = []
        else:
            _rewarded = rewarded_nodes
            _penalized = penalized_nodes

        contract.functions.submitModel(
            final_hash,
            contributors,
            _rewarded,
            _penalized
        ).call({'from': w3.to_checksum_address(VALIDATOR_ADDRESS)})
    except Exception as e:
        raise Exception(f"submitModel preflight reverted: {e}")

    def build_submit(nonce, max_fee, priority_fee):
        # estimate gas
        try:
            gas_est = contract.functions.submitModel(
                final_hash, contributors, _rewarded, _penalized
            ).estimate_gas({'from': w3.to_checksum_address(VALIDATOR_ADDRESS)})
        except Exception:
            gas_est = GAS_LIMIT
        return contract.functions.submitModel(
            final_hash,
            contributors,
            _rewarded,
            _penalized
        ).build_transaction({
            'from': w3.to_checksum_address(VALIDATOR_ADDRESS),
            'chainId': w3.eth.chain_id,
            'nonce': nonce,
            'gas': int(gas_est * GAS_PRICE_MULTIPLIER),
            'maxFeePerGas': max_fee,
            'maxPriorityFeePerGas': priority_fee
        })

    start_tx = time.time()
    tx_hash, tx_receipt = send_tx_with_retry(build_submit, "submitModel")
    end_tx = time.time()

    gas_used = tx_receipt.gasUsed
    gas_fee_eth = gas_used * w3.eth.gas_price / 1e18

    print(f"✅ Submitted to blockchain! TxHash: {tx_hash.hex()}")
    print(f"⛽ Gas Used: {gas_used}")
    print(f"💰 Gas Fee: {gas_fee_eth:.8f} ETH")
    print(f"⏱️ Submission Duration: {end_tx - start_tx:.2f} sec")
    
except Exception as e:
    print(f"⚠️ Blockchain submission failed: {str(e)}")
    print("📝 Model aggregation completed successfully, but blockchain submission failed")
    print("💡 This is normal if blockchain network is unavailable")
    print("✅ Global model and results are still valid and saved locally")

# === Distribute Global Model to All Nodes ===
print(f"\n=== Global Model Distribution ===")
try:
    from global_model_distributor import GlobalModelDistributor
    
    print("🚀 Starting global model distribution to all nodes...")
    distributor = GlobalModelDistributor()
    
    # Check all nodes status first
    distributor.check_all_nodes_status()
    
    # Distribute the global model
    if distributor.distribute_global_model("global_latest.h5"):
        print("🎉 Global model successfully distributed to all nodes!")
    else:
        print("⚠️ Global model distribution completed with some failures")
        print("💡 Check node connectivity and global model receivers")
        
except ImportError:
    print("⚠️ global_model_distributor.py not found - skipping global model distribution")
    print("💡 You can manually distribute the global model using global_model_distributor.py")
except Exception as e:
    print(f"⚠️ Error during global model distribution: {e}")
    print("💡 You can manually distribute the global model using global_model_distributor.py")
