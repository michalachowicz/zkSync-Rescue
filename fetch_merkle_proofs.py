from web3 import Web3
import requests
import json

url = 'https://api.zknation.io/eligibility?id='

headers = {'X-Api-Key': '46001d8f026d4a5bb85b33530120cd38'}

addresses = [
    "0xcc4076710723e840aD4072bBf8E12F24182d7bE7", #SZU
    "0xB3f9abE9D41368596201c605d439A5C7fdeeD094", #lambo
    "0x7Db199a23d7361c09e0e41B4e040DA035A6d6981", #loisar
    "0xeB79bf1c0b55d2b852a8AD8B8Fa5e8128a209e0b", #feq
    "0xE75Aa806B36eE9b33BF22102D4a6855E9326f9D7", #niepolak 
    "0xe41611010BBC0F773e92bC6e00623b29D2Bc1fE8", #testy
]

proofs = {}

for address in addresses:
    r = requests.get(url=url+address, headers=headers)
    data = {
        "tokenAmount": r.json()["allocations"][0]["tokenAmount"],
        "merkleIndex": r.json()["allocations"][0]["merkleIndex"],
        "merkleProof": r.json()["allocations"][0]["merkleProof"]
    }

    proofs[r.json()["allocations"][0]["userId"]] = data

with open('data/data.json', 'w') as f:
    json.dump(proofs, f)