from web3 import Web3
import json
import time
from eth_account import Account
from eth_account.messages import encode_structured_data
import os
from dotenv import load_dotenv, find_dotenv
from utils import load_json

load_dotenv(find_dotenv())

w3 = Web3(Web3.HTTPProvider(os.getenv('RPC')))

token_abi = load_json('abi/erc20.json')
proofs = load_json('data/data.json')
config = load_json('data/config.json')
addresses = config["addresses"]

chain_id = int(os.getenv('CHAIN_ID'))
token = w3.to_checksum_address(os.getenv('TOKEN'))
my_contract_address = w3.to_checksum_address(os.getenv('MY_CONTRACT'))

deadline = int(time.time()) + 360000

token_contract = w3.eth.contract(address=token, abi=token_abi)
token_name = token_contract.functions.name().call()

domain = {
    'name': token_name,
    'version': '1',
    'chainId': chain_id,
    'verifyingContract': token,
}

types = {
    'EIP712Domain': [
        {'name': 'name', 'type': 'string'},
        {'name': 'version', 'type': 'string'},
        {'name': 'chainId', 'type': 'uint256'},
        {'name': 'verifyingContract', 'type': 'address'}
    ],
    'Permit': [
        {'name': 'owner', 'type': 'address'},
        {'name': 'spender', 'type': 'address'},
        {'name': 'value', 'type': 'uint256'},
        {'name': 'nonce', 'type': 'uint256'},
        {'name': 'deadline', 'type': 'uint256'}
    ]
}

permits = {}

for address in addresses:
    token_nonce = token_contract.functions.nonces(address).call()
    amount = int(proofs[address]["tokenAmount"])

    message = {
        'owner': address,
        'spender': my_contract_address,
        'value': amount,
        'nonce': token_nonce,
        'deadline': deadline
    }

    structured_data = {
        'types': types,
        'domain': domain,
        'primaryType': 'Permit',
        'message': message
    }

    data = encode_structured_data(primitive=structured_data)
    signed_message = Account.sign_message(data, os.getenv(address))

    v = signed_message.v
    r_bytes = signed_message.r.to_bytes(32, 'big').hex()
    s_bytes = signed_message.s.to_bytes(32, 'big').hex()

    permits[address] = [
        deadline,
        v,
        r_bytes,
        s_bytes
    ]

with open('data/permits.json', 'w') as f:
    json.dump(permits, f)
