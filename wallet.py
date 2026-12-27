import json
import os
from rsa import generate_keys, pub_to_str

DEFAULT_WALLET = "wallet.json"


def short_addr(addr):
    if ":" in addr:
        body = addr.split(":", 1)[1]
    else:
        body = addr
    if len(body) <= 10:
        return body
    return f"{body[:4]}...{body[-4:]}"


def load_wallet(path=DEFAULT_WALLET):
    if not os.path.exists(path):
        return {"accounts": {}}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_wallet(wallet, path=DEFAULT_WALLET):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(wallet, f, indent=2)


def create_account(name, path=DEFAULT_WALLET, bits=512):
    wallet = load_wallet(path)
    for acc in wallet["accounts"].values():
        if acc["name"].lower() == name.lower():
            raise ValueError(f"account '{name}' already exists in wallet")

    pub, priv = generate_keys(bits)
    addr = pub_to_str(pub)
    acc = {
        "name": name,
        "address": addr,
        "public_key": [pub[0], pub[1]],
        "private_key": [priv[0], priv[1]],
    }
    wallet["accounts"][addr] = acc
    save_wallet(wallet, path)
    return acc


def find_account(query, path=DEFAULT_WALLET):
    wallet = load_wallet(path)
    if query in wallet["accounts"]:
        return wallet["accounts"][query]
    for acc in wallet["accounts"].values():
        if acc["name"].lower() == query.lower():
            return acc
    return None


def get_private_key(address, path=DEFAULT_WALLET):
    wallet = load_wallet(path)
    acc = wallet["accounts"].get(address)
    if not acc:
        return None
    return tuple(acc["private_key"])


def get_balance(address, utxo_set):
    available = 0
    locked = 0
    for out in utxo_set.values():
        if out["address"] == address:
            if out.get("locked"):
                locked += out["amount"]
            else:
                available += out["amount"]
    return available, locked
