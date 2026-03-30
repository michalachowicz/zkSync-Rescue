from web3 import Web3
import time
import os
from threading import Thread
from dotenv import load_dotenv, find_dotenv
from utils import load_json

load_dotenv(find_dotenv())

w3 = Web3(Web3.HTTPProvider(os.getenv('RPC')))

contract_abi = load_json('abi/distributor_abi.json')
my_contract_abi = load_json('abi/my_claim.json')
proofs = load_json('data/data.json')
signatures = load_json('data/signatures.json')
config = load_json('data/config.json')
addresses = config["addresses"]
callers = config ["callers"]
gas_limit = config["gasLimit"][0]
gas_price = config["gasPrice"][0]
gas_price = w3.to_wei(gas_price, 'gwei')

chain_id = int(os.getenv('CHAIN_ID'))
contract_address = os.getenv('DISTRIBUTOR')
my_address = os.getenv('MY_CONTRACT')

contract = w3.eth.contract(address=contract_address, abi=contract_abi)
my_contract = w3.eth.contract(address=my_address, abi=my_contract_abi)

timestamp = contract.functions.WINDOW_START().call()

def claim(address):
    proof = proofs[address]
    index = int(proof['merkleIndex'])
    amount = int(proof["tokenAmount"])
    merkleProof = proof["merkleProof"]

    caller = callers[address]
    private_key_caller = os.getenv(caller)
    nonce = w3.eth.get_transaction_count(caller)

    sig = signatures[address]
    signature0 = sig[0]
    signature1 = sig[1]
    signature2 = sig[2]

    for i in range(3):

        tx_data0 = my_contract.functions.callClaimOnBehalf(index, amount, merkleProof, signature0[0], signature0[1], bytes.fromhex(signature0[2][2:])).build_transaction({
            'from': caller,
            'nonce': nonce,
            'gas': gas_limit,
            'gasPrice': w3.to_wei(gas_price, 'gwei')
        })

        tx_data1 = my_contract.functions.callClaimOnBehalf(index, amount, merkleProof, signature1[0], signature1[1], bytes.fromhex(signature1[2][2:])).build_transaction({
            'from': caller,
            'nonce': nonce+1,
            'gas': gas_limit,
            'gasPrice': w3.to_wei(gas_price, 'gwei')
        })

        tx_data2 = my_contract.functions.callClaimOnBehalf(index, amount, merkleProof, signature2[0], signature2[1], bytes.fromhex(signature2[2][2:])).build_transaction({
            'from': caller,
            'nonce': nonce+2,
            'gas': gas_limit,
            'gasPrice': w3.to_wei(gas_price, 'gwei')
        })

        signed_tx0 = w3.eth.account.sign_transaction(tx_data0, private_key_caller)
        signed_tx1 = w3.eth.account.sign_transaction(tx_data1, private_key_caller)
        signed_tx2 = w3.eth.account.sign_transaction(tx_data2, private_key_caller)

        try:
            tx_hash = w3.eth.send_raw_transaction(signed_tx0.rawTransaction)
        except:
            pass
        try:
            tx_hash = w3.eth.send_raw_transaction(signed_tx1.rawTransaction)
        except:
            pass
        try:
            tx_hash = w3.eth.send_raw_transaction(signed_tx2.rawTransaction)
        except:
            pass
        print(f'Transaction hash:')

        nonce +=3
        time.sleep(1)

while True:
    t = w3.eth.get_block('latest')['timestamp']
    if t >= timestamp - 4:
        for address in addresses:
            Thread(target=claim, args=(address,)).start()
        break
    else:
        print(timestamp-t-4)
        time.sleep(0.2)
