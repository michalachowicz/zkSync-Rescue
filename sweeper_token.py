from web3 import Web3
import json
import time
import os
from threading import Thread
from dotenv import load_dotenv, find_dotenv
from utils import load_json

load_dotenv(find_dotenv())

w3 = Web3(Web3.HTTPProvider(os.getenv('RPC')))

contract_abi = load_json('abi/distributor_abi.json')
token_abi = load_json('abi/erc20.json')
config = load_json('data/config.json') 

addresses = config["addresses"]
callers = config["callers"]
gas_limit = config["gasLimit"][0]
gas_price = config["gasPrice"][0]
gas_price = w3.to_wei(gas_price, 'gwei')

collector = w3.to_checksum_address(os.getenv('COLLECTOR_ADDRESS'))
contract_address = w3.to_checksum_address(os.getenv('DISTRIBUTOR'))
token = w3.to_checksum_address(os.getenv('TOKEN'))
chain_id = os.getenv('CHAIAN_ID')


contract = w3.eth.contract(address=contract_address, abi=contract_abi)
token_contract = w3.eth.contract(address=token, abi=token_abi)

timestamp = contract.functions.WINDOW_START().call()

def drain(address, caller, private_key):

    while True:
        balance = token_contract.functions.balanceOf(address).call()
        if balance > 0:
            tx = token_contract.functions.transferFrom(address, collector, balance).build_transaction(
                {
                    "from": caller,
                    "value": 0,
                    "nonce": w3.eth.get_transaction_count(caller),
                    "chainId": chain_id
                }
            )

            try:
                tx["gas"] = gas_limit
                tx["gasPrice"] = gas_price
                signed_tx = w3.eth.account.sign_transaction(tx, private_key)
                tx_hash = w3.eth.send_raw_transaction(signed_tx.rawTransaction)
                print(f'Transaction sent: https://era.zksync.network/tx/{w3.to_hex(tx_hash)}')
            except Exception as e:
                print(e)

        else:
            print('ok')
            time.sleep(0.1)


while True:
    t = w3.eth.get_block('latest')['timestamp']
    if t >= timestamp - 5:
        for address in addresses:
            Thread(target=drain,args=(address, callers[address], os.getenv(callers[address]))).start()
        break
    else:
        print(timestamp-t-5)
        time.sleep(0.2)