import json
import os
import time
from sha256 import sha256
from merkle import merkle_root
from rsa import str_to_pub
from signature import sign, verify
from transactions import (
    make_system_tx,
    validate_transaction,
    apply_transaction,
    SYSTEM_TYPES,
)

DEFAULT_CHAIN = "chain_pos.json"
GENESIS_STAKE = 50
FAUCET_AMOUNT = 100
REWARD_AMOUNT = 10


def tx_leaf(tx):
    return json.dumps(tx, sort_keys=True, separators=(",", ":"))


def calc_block_merkle(txs):
    return merkle_root([tx_leaf(tx) for tx in txs])


def calc_block_hash(block):
    header = (
        f"{block['index']}|{block['timestamp']}|{block['prev_hash']}|"
        f"{block['merkle_root']}|{block['validator']}"
    )
    return sha256(header)


def make_genesis_block(victor_addr, timestamp=None):
    ts = timestamp or time.strftime("%Y-%m-%d %H:%M:%S")
    gen_tx = make_system_tx(
        "genesis",
        [{"address": victor_addr, "amount": GENESIS_STAKE, "locked": True}],
        note="genesis stake",
        timestamp=ts,
    )
    txs = [gen_tx]
    block = {
        "index": 0,
        "timestamp": ts,
        "prev_hash": "0" * 64,
        "merkle_root": calc_block_merkle(txs),
        "validator": "system",
        "signature": "",
        "transactions": txs,
    }
    block["hash"] = calc_block_hash(block)
    return block


def load_chain(path=DEFAULT_CHAIN):
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_chain(data, path=DEFAULT_CHAIN):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def init_chain(victor_name, victor_addr, path=DEFAULT_CHAIN):
    genesis = make_genesis_block(victor_addr)
    data = {
        "blocks": [genesis],
        "waiting": [],
        "names": {victor_addr: victor_name},
    }
    save_chain(data, path)
    return data


def build_utxo_set(blocks):
    utxo_set = {}
    for block in blocks:
        for tx in block["transactions"]:
            apply_transaction(tx, utxo_set)
    return utxo_set


def get_stakes(utxo_set):
    stakes = {}
    for out in utxo_set.values():
        if out.get("locked"):
            addr = out["address"]
            stakes[addr] = stakes.get(addr, 0) + out["amount"]
    return {addr: amt for addr, amt in stakes.items() if amt > 0}


def get_pending_spent(waiting):
    spent = set()
    for tx in waiting:
        for inp in tx.get("inputs", []):
            spent.add((inp["tx_id"], inp["output_index"]))
    return spent


def choose_validator(prev_hash, block_number, stakes):
    total_stake = sum(stakes.values())
    if total_stake <= 0:
        raise ValueError("no active stakes in system")
    seed = int(sha256(prev_hash + str(block_number)), 16)
    ticket = seed % total_stake
    running = 0
    for addr in sorted(stakes.keys()):
        running += stakes[addr]
        if running > ticket:
            return addr
    return sorted(stakes.keys())[-1]


def add_waiting_tx(tx, path=DEFAULT_CHAIN, expected_sender=None):
    data = load_chain(path)
    if data is None:
        return False, "blockchain file does not exist"
    utxo_set = build_utxo_set(data["blocks"])
    pending_spent = get_pending_spent(data["waiting"])
    ok, reason = validate_transaction(
        tx, utxo_set, pending_spent=pending_spent, expected_sender=expected_sender
    )
    if not ok:
        return False, reason
    data["waiting"].append(tx)
    save_chain(data, path)
    return True, "ok"


def add_faucet_tx(name, addr, path=DEFAULT_CHAIN):
    data = load_chain(path)
    if data is None:
        return False, "blockchain file does not exist"
    tx = make_system_tx(
        "faucet",
        [{"address": addr, "amount": FAUCET_AMOUNT, "locked": False}],
        note=f"faucet for {name}",
    )
    data["names"][addr] = name
    data["waiting"].append(tx)
    save_chain(data, path)
    return True, tx


def next_validator_info(data):
    last = data["blocks"][-1]
    next_idx = last["index"] + 1
    utxo_set = build_utxo_set(data["blocks"])
    stakes = get_stakes(utxo_set)
    chosen = choose_validator(last["hash"], next_idx, stakes)
    return next_idx, chosen, stakes


def create_block(validator_addr, validator_priv, path=DEFAULT_CHAIN):
    data = load_chain(path)
    if data is None:
        return None, "blockchain file does not exist"

    last = data["blocks"][-1]
    next_idx = last["index"] + 1
    utxo_set = build_utxo_set(data["blocks"])
    stakes = get_stakes(utxo_set)
    chosen = choose_validator(last["hash"], next_idx, stakes)

    if validator_addr != chosen:
        chosen_name = data.get("names", {}).get(chosen, chosen[:12])
        return None, f"not your turn; chosen validator is {chosen_name}"

    block_txs = []
    temp_utxo = dict(utxo_set)
    for tx in data["waiting"]:
        ok, _ = validate_transaction(tx, temp_utxo)
        if ok:
            apply_transaction(tx, temp_utxo)
            block_txs.append(tx)

    reward_tx = make_system_tx(
        "reward",
        [{"address": chosen, "amount": REWARD_AMOUNT, "locked": False}],
        note=f"block #{next_idx} reward",
    )
    block_txs.append(reward_tx)

    block = {
        "index": next_idx,
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "prev_hash": last["hash"],
        "merkle_root": calc_block_merkle(block_txs),
        "validator": chosen,
        "signature": "",
        "transactions": block_txs,
    }
    block["hash"] = calc_block_hash(block)
    block["signature"] = sign(block["hash"], validator_priv)

    data["blocks"].append(block)
    data["waiting"] = []
    save_chain(data, path)
    return block, "ok"


def verify_chain(blocks):
    if not blocks:
        return False, "chain is empty"

    utxo_set = {}
    faucet_accounts = set()
    starting_validator = None

    for i, block in enumerate(blocks):
        if block.get("index") != i:
            return False, f"Block {i}: wrong block number"

        if i == 0:
            if block.get("prev_hash") != "0" * 64:
                return False, "Block 0: wrong previous hash"
        else:
            if block.get("prev_hash") != blocks[i - 1].get("hash"):
                return False, f"Block {i}: wrong previous hash"

        txs = block.get("transactions", [])
        if block.get("merkle_root") != calc_block_merkle(txs):
            return False, f"Block {i}: wrong Merkle root"

        expected_hash = calc_block_hash(block)
        if block.get("hash") != expected_hash:
            return False, f"Block {i}: wrong block hash"

        if i == 0:
            if len(txs) != 1 or txs[0].get("type") != "genesis":
                return False, "Block 0: must contain one genesis transaction"
            g_tx = txs[0]
            ok, reason = validate_transaction(g_tx, utxo_set)
            if not ok:
                return False, f"Block 0: {reason}"
            outs = g_tx["outputs"]
            if len(outs) != 1 or outs[0]["amount"] != GENESIS_STAKE or not outs[0].get("locked"):
                return False, "Block 0: genesis must give 50 locked coins to starting validator"
            starting_validator = outs[0]["address"]
            apply_transaction(g_tx, utxo_set)
            continue

        stakes_before = get_stakes(utxo_set)
        if not stakes_before:
            return False, f"Block {i}: no stakes available"

        expected_val = choose_validator(blocks[i - 1]["hash"], i, stakes_before)
        if block.get("validator") != expected_val:
            return False, f"Block {i}: wrong validator"

        try:
            val_pub = str_to_pub(expected_val)
        except ValueError:
            return False, f"Block {i}: invalid validator public key"

        if not verify(block["hash"], block.get("signature", ""), val_pub):
            return False, f"Block {i}: wrong block signature"

        reward_count = 0
        for tx in txs:
            tx_type = tx.get("type")
            if tx_type == "genesis":
                return False, f"Block {i}: genesis transaction only allowed in block 0"

            ok, reason = validate_transaction(tx, utxo_set)
            if not ok:
                return False, f"Block {i}: {reason}"

            if tx_type == "faucet":
                outs = tx["outputs"]
                if len(outs) != 1 or outs[0]["amount"] != FAUCET_AMOUNT or outs[0].get("locked"):
                    return False, f"Block {i}: invalid faucet transaction"
                target = outs[0]["address"]
                if target == starting_validator:
                    return False, f"Block {i}: starting validator cannot receive faucet"
                if target in faucet_accounts:
                    return False, f"Block {i}: duplicate faucet for account"
                faucet_accounts.add(target)

            elif tx_type == "reward":
                outs = tx["outputs"]
                if (
                    len(outs) != 1
                    or outs[0]["amount"] != REWARD_AMOUNT
                    or outs[0].get("locked")
                    or outs[0]["address"] != expected_val
                ):
                    return False, f"Block {i}: invalid reward transaction"
                reward_count += 1

            apply_transaction(tx, utxo_set)

        if reward_count != 1:
            return False, f"Block {i}: must contain exactly one reward transaction"

        total_coins = sum(out["amount"] for out in utxo_set.values())
        expected_total = GENESIS_STAKE + FAUCET_AMOUNT * len(faucet_accounts) + REWARD_AMOUNT * i
        if total_coins != expected_total:
            return False, f"Block {i}: total coins {total_coins} != expected {expected_total}"

    return True, "Blockchain is valid"
