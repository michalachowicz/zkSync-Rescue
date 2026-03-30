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

def invalidateNonce(address):
    caller = callers[address]
    private_key_address = os.getenv(address)
    private_key_caller = os.getenv(caller)

    fund_tx = {
        'from': caller,
        'to': address,
        'nonce': w3.eth.get_transaction_count(caller),
        'gas': gas_limit,
        'gasPrice': gas_price,
        'value': int(gas_limit*gas_price*1.1),
        'chainId': chain_id
    }

    signed_fund_tx = w3.eth.account.sign_transaction(fund_tx, private_key_caller)

    invalidate_tx = contract.functions.invalidateNonce().build_transaction({
        'from': address,
        'nonce': w3.eth.get_transaction_count(address),
        'gas': gas_limit,
        'gasPrice': gas_price,
        "chainId": chain_id
    })

    signed_invalidate_tx = w3.eth.account.sign_transaction(invalidate_tx, private_key_address)

    w3.eth.send_raw_transaction(signed_fund_tx.rawTransaction)

    t = time.time()

    while time.time() < t + 10:
        try:
            w3.eth.send_raw_transaction(signed_invalidate_tx.rawTransaction)
        except Exception as e:
            print(e)

while True:
    t = w3.eth.get_block('latest')['timestamp']
    if t >= timestamp - 25:
        for address in addresses:
            Thread(target=invalidateNonce,args=(address,)).start()
        break
    else:
        print(timestamp-t-25)
        time.sleep(0.2)
