from web3 import Web3
import json
import time
from eth_account import Account
from eth_account.messages import encode_structured_data
import os
from threading import Thread
from dotenv import load_dotenv, find_dotenv

load_dotenv(find_dotenv())

# Initialize web3
w3 = Web3(Web3.HTTPProvider(os.getenv('RPC')))

# Contract ABI and address
with open('abi/distributor_abi.json', 'r') as f:
    contract_abi = json.load(f)

with open('data/data.json', 'r') as f:
    proofs = json.load(f)

contract_address = os.getenv('DISTRIBUTOR')

# Initialize contract
contract = w3.eth.contract(address=contract_address, abi=contract_abi)

# Domain separator and types for EIP-712
domain = {
    'name': 'ZkMerkleDistributor',
    'version': '1',
    'chainId': 324,  # ZKSync Era mainnet
    'verifyingContract': contract_address,
}

types = {
    'EIP712Domain': [
        {'name': 'name', 'type': 'string'},
        {'name': 'version', 'type': 'string'},
        {'name': 'chainId', 'type': 'uint256'},
        {'name': 'verifyingContract', 'type': 'address'}
    ],
    'Claim': [
        {'name': 'index', 'type': 'uint256'},
        {'name': 'claimant', 'type': 'address'},
        {'name': 'amount', 'type': 'uint256'},
        {'name': 'expiry', 'type': 'uint256'},
        {'name': 'nonce', 'type': 'uint256'}
    ]
}

addresses = [
    "0xcc4076710723e840aD4072bBf8E12F24182d7bE7",
    "0xB3f9abE9D41368596201c605d439A5C7fdeeD094",
    "0x7Db199a23d7361c09e0e41B4e040DA035A6d6981",
    "0xeB79bf1c0b55d2b852a8AD8B8Fa5e8128a209e0b",
    "0xE75Aa806B36eE9b33BF22102D4a6855E9326f9D7",
    "0xe41611010BBC0F773e92bC6e00623b29D2Bc1fE8"
]

nonces = [0,1,2]
signatures = {}

def prepare_signatures(address):
    proof = proofs[address]
    _index = int(proof['merkleIndex'])
    _amount = int(proof["tokenAmount"])

    private_key_address = os.getenv(address)

    expiry = int(time.time()) + 360000  # 1 hour from now

    signatures[address] = []

    for nonce in nonces:

        message = {
            'index': _index,
            'claimant': address,
            'amount': _amount,
            'expiry': expiry,
            'nonce': nonce
        }

        structured_data = {
            'types': types,
            'domain': domain,
            'primaryType': 'Claim',
            'message': message
        }

        # Encode the structured data
        data = encode_structured_data(primitive=structured_data)

        # Sign the message
        signed_message = Account.sign_message(data, private_key_address)
        v, r, s = signed_message.v, signed_message.r, signed_message.s

        # Ensure the correct data types are passed to the function
        r_hex = '0x' + r.to_bytes(32, 'big').hex()
        s_hex = '0x' + s.to_bytes(32, 'big').hex()
        signature = f'0x{r_hex[2:]}{s_hex[2:]}{v:02x}'

        # Prepare claimSignatureInfo dictionary
        claim_signature_info = (
            address,
            expiry,
            signature
        )

        signatures[address].append(claim_signature_info)


for address in addresses:
    prepare_signatures(address)

with open('data/signatures.json', 'w') as f:
    json.dump(signatures, f)
