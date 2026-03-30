"""
This script was developed as a defensive mechanism to block transaction 
execution from compromised wallets during the zkSync Era airdrop. 

Unlike standard EVM chains, zkSync gas limit depends on 
L1 gas costs. Standard transfer is not always 21000 gas. 
Therefore dedicated threads were needed to constantly update gas limit and gas price.
"""

from web3 import Web3
import json
import time
import os
from threading import Thread
from dotenv import load_dotenv, find_dotenv

load_dotenv(find_dotenv())

w3 = Web3(Web3.HTTPProvider(os.getenv('RPC')))

with open('abi/distributor_abi.json', 'r') as f:
    contract_abi = json.load(f)

with open('data/config.json', 'r') as f:
    config = json.load(f)

addresses = config["addresses"]

chain_id = int(os.getenv('CHAIN_ID'))
collector = os.getenv('COLLECTOR_ADDRESS')
contract_address = os.getenv('DISTRIBUTOR')
contract = w3.eth.contract(address=contract_address, abi=contract_abi)

timestamp = contract.functions.WINDOW_START().call()

gas_limit_global = config["gasLimit"][0]
gas_price_global = config["gasPrice"][0]
gas_price_global = w3.to_wei(gas_price_global, 'gwei')
min_balance = config["minBalance"]
min_balance = w3.to_wei(min_balance, 'ether')

def update_gas():
    global gas_limit_global
    global gas_price_global
    while True:
        tx = {
            "from": collector,
            "to": collector,
            "value": 0,
            "nonce": w3.eth.get_transaction_count(collector),
            "chainId": chain_id
        }
        try:
            gas_limit_global = w3.eth.estimate_gas(tx)
            gas_price_global = w3.eth.gas_price
        except Exception as e:
            print(e)
        time.sleep(0.5)


def drain(address, private_key):
    global gas_limit_global
    global gas_price_global
    while True:
        balance = w3.eth.get_balance(address)
        if balance > min_balance:
            tx = {
                "from": address,
                "to": collector,
                "value": 0,
                "nonce": w3.eth.get_transaction_count(address),
                "chainId": chain_id
            }

            try:
                gas_limit = gas_limit_global
                gas_price = gas_price_global
                tx["gas"] = gas_limit
                tx["gasPrice"] = gas_price
                tx['value'] = balance - int(gas_limit*gas_price)
                if tx['value'] >= 0:
                    signed_tx = w3.eth.account.sign_transaction(tx, private_key)
                    tx_hash = w3.eth.send_raw_transaction(signed_tx.rawTransaction)
                    print(f'Transaction sent: https://era.zksync.network/tx/{w3.to_hex(tx_hash)}')
                else:
                    print('minus value')

            except Exception as e:
                if 'nonce too low' in str(e):
                    try:
                        tx['nonce'] += 1
                        signed_tx = w3.eth.account.sign_transaction(tx, private_key)
                        tx_hash = w3.eth.send_raw_transaction(signed_tx.rawTransaction)
                        print(f'Transaction sent: https://era.zksync.network/tx/{w3.to_hex(tx_hash)}')
                    except Exception as e:
                        print(e)
   
                elif 'Not enough gas for transaction validation' in str(e):
                    try:
                        gas_limit = int(gas_limit_global * 1.1)
                        gas_price = gas_price_global
                        tx["gas"] = gas_limit
                        tx["gasPrice"] = gas_price
                        tx['value'] = balance - int(gas_limit*gas_price)
                        signed_tx = w3.eth.account.sign_transaction(tx, private_key)
                        tx_hash = w3.eth.send_raw_transaction(signed_tx.rawTransaction)
                        print(f'Transaction sent: https://era.zksync.network/tx/{w3.to_hex(tx_hash)}')
                    except Exception as e:
                        print(e)

                else:
                    print(e)
        else:
            print('ok')
            time.sleep(0.1)


while True:
    t = w3.eth.get_block('latest')['timestamp']
    if t >= timestamp - 5:
        Thread(target=update_gas).start()
        for address in addresses:
            Thread(target=drain,args=(address, os.getenv(address))).start()
        break
    else:
        print(timestamp-t-5)
        time.sleep(1)