from web3 import Web3
import time
from eth_account import Account
from eth_account.messages import encode_structured_data
import os
from threading import Thread
from dotenv import load_dotenv, find_dotenv
from utils import load_json

load_dotenv(find_dotenv())

w3 = Web3(Web3.HTTPProvider(os.getenv('RPC')))

token_abi = load_json('abi/erc20.json')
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
token = w3.to_checksum_address(os.getenv('TOKEN'))
contract_address = w3.to_checksum_address(os.getenv('DISTRIBUTOR'))
my_contract_address = w3.to_checksum_address(os.getenv('MY_CONTRACT'))

contract = w3.eth.contract(address=contract_address, abi=contract_abi)
my_contract = w3.eth.contract(address=my_contract_address, abi=my_contract_abi)

token_contract = w3.eth.contract(address=token, abi=token_abi)
token_name = token_contract.functions.name().call()

domain = {
        'name': 'ZkMerkleDistributor',
        'version': '1',
        'chainId': chain_id,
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

domain_token = {
    'name': token_name,
    'version': '1',
    'chainId': chain_id,
    'verifyingContract': token,
}

types_token = {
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

def claim(address):
    try:
        proof = proofs[address]
        index = int(proof['merkleIndex'])
        amount = int(proof["tokenAmount"])
        merkleProof = proof["merkleProof"]

        caller = callers[address]
        private_key_address = os.getenv(address)
        private_key_caller = os.getenv(caller)

        expiry = int(time.time()) + 36000

        nonce = contract.functions.nonces(address).call()

        message = {
            'index': index,
            'claimant': address,
            'amount': amount,
            'expiry': expiry,
            'nonce': nonce
        }

        structured_data = {
            'types': types,
            'domain': domain,
            'primaryType': 'Claim',
            'message': message
        }

        data = encode_structured_data(primitive=structured_data)

        signed_message = Account.sign_message(data, private_key_address)
        v, r, s = signed_message.v, signed_message.r, signed_message.s

        r_hex = r.to_bytes(32, 'big').hex()
        s_hex = s.to_bytes(32, 'big').hex()
        signature = f'0x{r_hex}{s_hex}{v:02x}'

        nonce_token = token_contract.functions.nonces(address).call()

        message_token = {
            'owner': address,
            'spender': my_contract_address,
            'value': amount,
            'nonce': nonce_token,
            'deadline': expiry
        }

        structured_data_token = {
            'types': types_token,
            'domain': domain_token,
            'primaryType': 'Permit',
            'message': message_token
        }

        data = encode_structured_data(primitive=structured_data_token)
        signed_message_token = Account.sign_message(data, os.getenv(address))

        v_token = signed_message_token.v
        r_token = signed_message_token.r.to_bytes(32, 'big')
        s_token = signed_message_token.s.to_bytes(32, 'big')

        tx_data = my_contract.functions.callClaimOnBehalf(
            index, amount, merkleProof, address, expiry, bytes.fromhex(signature[2:]),
            expiry, v_token, r_token, s_token
            ).build_transaction({
            'from': caller,
            'nonce': w3.eth.get_transaction_count(caller),
            'gas': gas_limit,
            'gasPrice': gas_price,
            'chainId': chain_id
        })

        signed_tx = w3.eth.account.sign_transaction(tx_data, private_key_caller)
        tx_hash = w3.eth.send_raw_transaction(signed_tx.rawTransaction)
        print(f'Transaction hash: {tx_hash.hex()}')
    except Exception as e:
        print(f'{address} Error: {str(e)[:100]}')

for address in addresses:
    Thread(target=claim, args=(address,)).start()
    time.sleep(0.1)
