import json
import os
import time

from sha256 import sha256
from merkle import merkle_root, merkle_proof, verify_proof

PREFIX = "00"


def calc_block_hash(block):
    header = (
        f"{block['number']}|{block['time']}|{block['prev_hash']}|"
        f"{block['merkle_root']}|{block['miner']}|{block['nonce']}"
    )
    return sha256(header)


def make_genesis():
    recs = ["Genesis block"]
    b = {
        "number": 0,
        "time": time.strftime("%Y-%m-%d %H:%M:%S"),
        "prev_hash": "0" * 64,
        "merkle_root": merkle_root(recs),
        "miner": "system",
        "nonce": 0,
        "records": recs,
    }
    b["hash"] = calc_block_hash(b)
    return b


def load_data(path):
    if not os.path.exists(path):
        data = {"blocks": [make_genesis()], "waiting": []}
        save_data(path, data)
        return data
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_data(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def add_record(path, text):
    data = load_data(path)
    data["waiting"].append(text)
    save_data(path, data)


def mine_block(path, miner):
    data = load_data(path)
    recs = [f"reward -> {miner}: 50"] + data["waiting"]
    last = data["blocks"][-1]

    block = {
        "number": last["number"] + 1,
        "time": time.strftime("%Y-%m-%d %H:%M:%S"),
        "prev_hash": last["hash"],
        "merkle_root": merkle_root(recs),
        "miner": miner,
        "nonce": 0,
        "records": recs,
    }

    while True:
        h = calc_block_hash(block)
        if h.startswith(PREFIX):
            block["hash"] = h
            break
        block["nonce"] += 1

    data["blocks"].append(block)
    data["waiting"] = []
    save_data(path, data)
    return block


def verify_chain(path):
    data = load_data(path)
    blocks = data["blocks"]

    for i, b in enumerate(blocks):
        if b["number"] != i:
            return False, f"Block {i}: wrong block number"

        if i > 0 and b["prev_hash"] != blocks[i - 1]["hash"]:
            return False, f"Block {i}: wrong previous hash"

        if b["merkle_root"] != merkle_root(b["records"]):
            return False, f"Block {i}: wrong Merkle root"

        if b["hash"] != calc_block_hash(b):
            return False, f"Block {i}: wrong block hash"

        if i > 0 and not b["hash"].startswith(PREFIX):
            return False, f"Block {i}: hash does not start with {PREFIX}"

    return True, "Blockchain is valid"


def check_record_proof(path, block_num, rec_idx):
    data = load_data(path)
    b = data["blocks"][block_num]
    rec = b["records"][rec_idx]
    proof = merkle_proof(b["records"], rec_idx)
    ok = verify_proof(rec, proof, b["merkle_root"])
    return rec, proof, b["merkle_root"], ok
