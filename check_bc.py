from web3 import Web3
import json
import os

INFURA_URL = "https://sepolia.infura.io/v3/68b2fb49dbda4903b00ba76025d91cd7"
w3 = Web3(Web3.HTTPProvider(INFURA_URL))

# Contract address can be supplied via env var, metadata, or fallback
contract_address = os.environ.get("CONTRACT_ADDRESS")
if not contract_address:
    # Try to read from metadata if present
    try:
        with open("model_metadata.json") as f:
            metadata = json.load(f)
            contract_address = metadata.get("contract_address")
    except Exception:
        contract_address = None
if not contract_address:
    # Final fallback (replace this default as needed)
    contract_address = "0xca9B77a4645F57630d3aC187c89b0ef114cb41c0"

print(f"📜 Using contract: {contract_address}")

with open("contract_abi.json") as f:
    abi = json.load(f)

contract = w3.eth.contract(address=contract_address, abi=abi)

update_count = contract.functions.updateCounter().call()

print("📋 List of Model Submissions:")
for i in range(update_count):
    u = contract.functions.updates(i).call()
    print(f"Update #{i} - Hash: {u[1]}, Score: {u[2]}/{u[3]}")