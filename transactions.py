import json
import time
from sha256 import sha256
from rsa import str_to_pub
from signature import sign, verify

SYSTEM_TYPES = ("genesis", "faucet", "reward")
USER_TYPES = ("transfer", "stake", "unstake")
ALL_TYPES = SYSTEM_TYPES + USER_TYPES


def now_str():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def calc_tx_id(tx):
    body = {
        "type": tx["type"],
        "inputs": [
            {"tx_id": inp["tx_id"], "output_index": inp["output_index"]}
            for inp in tx["inputs"]
        ],
        "outputs": tx["outputs"],
        "note": tx["note"],
        "timestamp": tx["timestamp"],
    }
    raw = json.dumps(body, sort_keys=True, separators=(",", ":"))
    return sha256(raw)


def tx_sign_payload(tx):
    body = {
        "type": tx["type"],
        "inputs": [
            {"tx_id": inp["tx_id"], "output_index": inp["output_index"]}
            for inp in tx["inputs"]
        ],
        "outputs": tx["outputs"],
        "note": tx["note"],
    }
    return json.dumps(body, sort_keys=True, separators=(",", ":"))


def make_system_tx(tx_type, outputs, note="", timestamp=None):
    tx = {
        "id": "",
        "type": tx_type,
        "inputs": [],
        "outputs": outputs,
        "note": note,
        "timestamp": timestamp or now_str(),
    }
    tx["id"] = calc_tx_id(tx)
    return tx


def make_signed_tx(tx_type, sender_priv, selected_keys, outputs, note="", timestamp=None):
    tx = {
        "id": "",
        "type": tx_type,
        "inputs": [
            {"tx_id": tx_id, "output_index": out_idx, "signature": ""}
            for tx_id, out_idx in selected_keys
        ],
        "outputs": outputs,
        "note": note,
        "timestamp": timestamp or now_str(),
    }
    payload = tx_sign_payload(tx)
    sig = sign(payload, sender_priv)
    for inp in tx["inputs"]:
        inp["signature"] = sig
    tx["id"] = calc_tx_id(tx)
    return tx


def select_utxos(address, target_amount, utxo_set, locked=False, pending_spent=None):
    if pending_spent is None:
        pending_spent = set()
    chosen = []
    total = 0
    for key, out in utxo_set.items():
        if key in pending_spent:
            continue
        if out["address"] != address:
            continue
        if bool(out.get("locked", False)) != bool(locked):
            continue
        chosen.append(key)
        total += out["amount"]
        if total >= target_amount:
            break
    return chosen, total


def total_locked_coins(utxo_set):
    total = 0
    for out in utxo_set.values():
        if out.get("locked"):
            total += out["amount"]
    return total


def validate_transaction(tx, utxo_set, pending_spent=None, expected_sender=None):
    if pending_spent is None:
        pending_spent = set()

    tx_type = tx.get("type")
    if tx_type not in ALL_TYPES:
        return False, f"unknown transaction type '{tx_type}'"

    if tx.get("id") != calc_tx_id(tx):
        return False, "wrong transaction id"

    outputs = tx.get("outputs", [])
    if not outputs:
        return False, "transaction has no outputs"

    total_out = 0
    for out in outputs:
        amt = out.get("amount")
        if not isinstance(amt, int) or isinstance(amt, bool) or amt <= 0:
            return False, "amount must be a positive whole number"
        total_out += amt

    if tx_type in SYSTEM_TYPES:
        if tx.get("inputs"):
            return False, f"{tx_type} transaction must have no inputs"
        return True, "ok"

    inputs = tx.get("inputs", [])
    if not inputs:
        return False, "transaction has no inputs"

    payload = tx_sign_payload(tx)
    seen_in_tx = set()
    total_in = 0
    unstaked_locked = 0
    sender_addr = None

    for inp in inputs:
        key = (inp.get("tx_id"), inp.get("output_index"))
        if key in seen_in_tx:
            return False, "same output used twice in one transaction"
        seen_in_tx.add(key)

        if key in pending_spent:
            return False, "output already used in a waiting transaction (double spend)"

        if key not in utxo_set:
            return False, "input does not exist or is already spent"

        utxo = utxo_set[key]
        owner_addr = utxo["address"]

        if expected_sender is not None and owner_addr != expected_sender:
            return False, "input does not belong to sender"

        if sender_addr is None:
            sender_addr = owner_addr
        elif owner_addr != sender_addr:
            return False, "inputs belong to different accounts"

        if tx_type in ("transfer", "stake") and utxo.get("locked"):
            return False, "cannot spend a locked (staked) output"

        if tx_type == "unstake" and not utxo.get("locked"):
            return False, "unstake must spend a locked output"

        try:
            pub = str_to_pub(owner_addr)
        except ValueError:
            return False, "invalid owner public key"

        if not verify(payload, inp.get("signature", ""), pub):
            return False, "wrong signature"

        total_in += utxo["amount"]
        if utxo.get("locked"):
            unstaked_locked += utxo["amount"]

    if total_in != total_out:
        return False, f"sum of inputs ({total_in}) does not equal sum of outputs ({total_out})"

    if tx_type == "stake":
        locked_outs = [o for o in outputs if o.get("locked")]
        if not locked_outs:
            return False, "stake transaction must have a locked output"
        for o in locked_outs:
            if o["address"] != sender_addr:
                return False, "stake output must belong to the staker"

    if tx_type == "unstake":
        if any(o.get("locked") for o in outputs):
            return False, "unstake outputs must be unlocked"
        if total_locked_coins(utxo_set) - unstaked_locked <= 0:
            return False, "unstake would leave no locked coins in the system"

    return True, "ok"


def apply_transaction(tx, utxo_set):
    for inp in tx["inputs"]:
        key = (inp["tx_id"], inp["output_index"])
        utxo_set.pop(key, None)

    for idx, out in enumerate(tx["outputs"]):
        utxo_set[(tx["id"], idx)] = {
            "address": out["address"],
            "amount": out["amount"],
            "locked": bool(out.get("locked", False)),
        }
