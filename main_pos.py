# Automatically written code in this module (va_ display functions): Antigravity (Gemini)
import sys
from wallet import (
    DEFAULT_WALLET,
    short_addr,
    load_wallet,
    create_account,
    find_account,
    get_private_key,
    get_balance,
)
from transactions import make_signed_tx, select_utxos, validate_transaction
from pos_blockchain import (
    DEFAULT_CHAIN,
    load_chain,
    init_chain,
    build_utxo_set,
    get_pending_spent,
    add_waiting_tx,
    add_faucet_tx,
    next_validator_info,
    create_block,
    verify_chain,
)


def fmt_account(addr, names):
    if addr == "system":
        return "system"
    name = names.get(addr)
    if name:
        return f"{name} ({short_addr(addr)})"
    return short_addr(addr)


def ensure_started(chain_path, wallet_path):
    data = load_chain(chain_path)
    if data is not None:
        return data

    victor = find_account("Victor", wallet_path)
    if victor is None:
        print("Generating starting validator Victor (512-bit RSA)...")
        victor = create_account("Victor", wallet_path)
    data = init_chain(victor["name"], victor["address"], chain_path)
    print(f"Created new PoS chain in {chain_path} with starting validator Victor (50 locked coins).")
    return data


def resolve_address(query, data, wallet_path):
    acc = find_account(query, wallet_path)
    if acc:
        return acc["address"]
    for addr, name in data.get("names", {}).items():
        if name.lower() == query.lower() or addr == query:
            return addr
    return None


def show_account_history(addr, data, utxo_set):
    names = data.get("names", {})
    avail, locked = get_balance(addr, utxo_set)
    print(f"\nAccount: {fmt_account(addr, names)}    Available: {avail}    Locked: {locked}\n")
    print(f"{'Block':<7} {'Type':<10} {'From / To':<22} {'Amount'}")
    for block in data["blocks"]:
        for tx in block["transactions"]:
            tx_type = tx["type"]
            in_amt = 0
            for inp in tx["inputs"]:
                src_tx = find_tx_by_id(data["blocks"], inp["tx_id"])
                if src_tx:
                    out = src_tx["outputs"][inp["output_index"]]
                    if out["address"] == addr:
                        in_amt += out["amount"]
            out_amt = sum(o["amount"] for o in tx["outputs"] if o["address"] == addr)
            if in_amt == 0 and out_amt == 0:
                continue

            if tx_type in ("genesis", "faucet", "reward"):
                other = "-"
                delta = f"+{out_amt}"
            elif tx_type == "stake":
                other = "self (lock)"
                locked_out = sum(o["amount"] for o in tx["outputs"] if o["address"] == addr and o.get("locked"))
                delta = f"lock {locked_out}"
            elif tx_type == "unstake":
                other = "self (unlock)"
                delta = f"unlock {out_amt}"
            else:
                net = out_amt - in_amt
                if net < 0:
                    receivers = [o["address"] for o in tx["outputs"] if o["address"] != addr]
                    other_name = names.get(receivers[0], short_addr(receivers[0])) if receivers else "-"
                    other = f"to {other_name}"
                    delta = str(net)
                else:
                    sender_addr = None
                    if tx["inputs"]:
                        src_tx = find_tx_by_id(data["blocks"], tx["inputs"][0]["tx_id"])
                        if src_tx:
                            sender_addr = src_tx["outputs"][tx["inputs"][0]["output_index"]]["address"]
                    other_name = names.get(sender_addr, short_addr(sender_addr)) if sender_addr else "-"
                    other = f"from {other_name}"
                    delta = f"+{net}"

            print(f"{block['index']:<7} {tx_type:<10} {other:<22} {delta}")
    print("\nView: own work")


def find_tx_by_id(blocks, tx_id):
    for block in blocks:
        for tx in block["transactions"]:
            if tx["id"] == tx_id:
                return tx
    return None


def show_accounts(data, wallet_path):
    utxo_set = build_utxo_set(data["blocks"])
    names = data.get("names", {})
    all_addrs = list(names.keys())
    for out in utxo_set.values():
        if out["address"] not in all_addrs:
            all_addrs.append(out["address"])

    print("\nAccounts:")
    for addr in all_addrs:
        avail, locked = get_balance(addr, utxo_set)
        has_key = "yes" if get_private_key(addr, wallet_path) else "no"
        print(f"  {fmt_account(addr, names):<26} Available: {avail:<6} Locked: {locked:<6} Local key: {has_key}")
    print("\nView: own work")

    choice = input("Enter account name for history (or press Enter to skip): ").strip()
    if choice:
        addr = resolve_address(choice, data, wallet_path)
        if not addr:
            print("Account not found.")
        else:
            show_account_history(addr, data, utxo_set)


def handle_send(data, chain_path, wallet_path):
    sender_name = input("Sender name: ").strip()
    acc = find_account(sender_name, wallet_path)
    if not acc:
        print("Sender not found in local wallet.")
        return

    receiver_name = input("Receiver name: ").strip()
    receiver_addr = resolve_address(receiver_name, data, wallet_path)
    if not receiver_addr:
        print("Receiver not found.")
        return

    try:
        amount = int(input("Amount: ").strip())
    except ValueError:
        print("Rejected: amount must be a whole number.")
        return

    note = input("Note: ").strip() or "transfer"
    utxo_set = build_utxo_set(data["blocks"])
    pending_spent = get_pending_spent(data["waiting"])

    if amount <= 0:
        print("Rejected: amount must be a positive whole number.")
        return

    chosen, total = select_utxos(acc["address"], amount, utxo_set, locked=False, pending_spent=pending_spent)
    if total < amount:
        avail, locked = get_balance(acc["address"], utxo_set)
        print(f"Rejected: not enough available coins (available={avail}, locked={locked}).")
        return

    outputs = [{"address": receiver_addr, "amount": amount, "locked": False}]
    change = total - amount
    if change > 0:
        outputs.append({"address": acc["address"], "amount": change, "locked": False})

    tx = make_signed_tx("transfer", tuple(acc["private_key"]), chosen, outputs, note=note)
    ok, reason = add_waiting_tx(tx, chain_path, expected_sender=acc["address"])
    if ok:
        print(f"Transaction added to waiting list. ID: {tx['id'][:16]}...")
    else:
        print(f"Rejected: {reason}")


def handle_stake(data, chain_path, wallet_path):
    name = input("Account name: ").strip()
    acc = find_account(name, wallet_path)
    if not acc:
        print("Account not found in local wallet.")
        return

    try:
        amount = int(input("Amount to stake (lock): ").strip())
    except ValueError:
        print("Rejected: amount must be a whole number.")
        return

    if amount <= 0:
        print("Rejected: amount must be a positive whole number.")
        return

    utxo_set = build_utxo_set(data["blocks"])
    pending_spent = get_pending_spent(data["waiting"])
    chosen, total = select_utxos(acc["address"], amount, utxo_set, locked=False, pending_spent=pending_spent)
    if total < amount:
        print("Rejected: not enough available coins to stake.")
        return

    outputs = [{"address": acc["address"], "amount": amount, "locked": True}]
    change = total - amount
    if change > 0:
        outputs.append({"address": acc["address"], "amount": change, "locked": False})

    tx = make_signed_tx("stake", tuple(acc["private_key"]), chosen, outputs, note="stake")
    ok, reason = add_waiting_tx(tx, chain_path, expected_sender=acc["address"])
    if ok:
        print(f"Stake transaction added to waiting list. ID: {tx['id'][:16]}...")
    else:
        print(f"Rejected: {reason}")


def handle_unstake(data, chain_path, wallet_path):
    name = input("Account name: ").strip()
    acc = find_account(name, wallet_path)
    if not acc:
        print("Account not found in local wallet.")
        return

    utxo_set = build_utxo_set(data["blocks"])
    pending_spent = get_pending_spent(data["waiting"])
    chosen = [
        k
        for k, out in utxo_set.items()
        if out["address"] == acc["address"] and out.get("locked") and k not in pending_spent
    ]
    if not chosen:
        print("Rejected: account has no locked coins to unstake.")
        return

    total_locked = sum(utxo_set[k]["amount"] for k in chosen)
    outputs = [{"address": acc["address"], "amount": total_locked, "locked": False}]
    tx = make_signed_tx("unstake", tuple(acc["private_key"]), chosen, outputs, note="unstake")
    ok, reason = add_waiting_tx(tx, chain_path, expected_sender=acc["address"])
    if ok:
        print(f"Unstake transaction ({total_locked} coins) added to waiting list. ID: {tx['id'][:16]}...")
    else:
        print(f"Rejected: {reason}")


def handle_create_block(data, chain_path, wallet_path):
    next_idx, chosen, _ = next_validator_info(data)
    names = data.get("names", {})
    priv = get_private_key(chosen, wallet_path)
    if priv is None:
        print(f"Cannot create block #{next_idx}: chosen validator is {fmt_account(chosen, names)}, key not in this wallet.")
        return

    block, reason = create_block(chosen, priv, chain_path)
    if block is None:
        print(f"Failed: {reason}")
        return

    print(f"Created block #{block['index']} by validator {fmt_account(block['validator'], names)}")
    print(f"  Transactions: {len(block['transactions'])}")
    print(f"  Merkle root:  {block['merkle_root']}")
    print(f"  Block hash:   {block['hash']}")


def va_next_validator_line(data):  # assistant
    try:  # assistant
        next_idx, chosen, _ = next_validator_info(data)  # assistant
        names = data.get("names", {})  # assistant
        return f"Next validator (#{next_idx}): {fmt_account(chosen, names)}"  # assistant
    except (ValueError, KeyError, TypeError) as err:  # assistant
        return f"Next validator: unavailable ({err})"  # assistant


def va_print_block_detail(b, names):  # assistant
    print(f"\nBlock #{b['index']} ({b['timestamp']})  validator: {fmt_account(b['validator'], names)}")  # assistant
    print(f"  prev:   {b['prev_hash']}")  # assistant
    print(f"  merkle: {b['merkle_root']}")  # assistant
    print(f"  hash:   {b['hash']}")  # assistant
    sig = b.get("signature", "")  # assistant
    print(f"  sig:    {sig[:24] + '...' if len(sig) > 24 else (sig or '(none)')}")  # assistant
    for tx in b["transactions"]:  # assistant
        outs = ", ".join(  # assistant
            f"{fmt_account(o['address'], names)}: {o['amount']}{' (locked)' if o.get('locked') else ''}"  # assistant
            for o in tx["outputs"]  # assistant
        )  # assistant
        print(f"  tx {tx['id'][:12]} [{tx['type']}] -> {outs}  ({tx['note']})")  # assistant


def va_show_blocks(data):  # assistant
    blocks = data.get("blocks", [])  # assistant
    names = data.get("names", {})  # assistant
    raw = input(f"Block number 0..{len(blocks) - 1} (or Enter for all): ").strip()  # assistant
    if raw == "":  # assistant
        for b in blocks:  # assistant
            va_print_block_detail(b, names)  # assistant
    else:  # assistant
        try:  # assistant
            idx = int(raw)  # assistant
            if idx < 0 or idx >= len(blocks):  # assistant
                raise IndexError("out of range")  # assistant
            va_print_block_detail(blocks[idx], names)  # assistant
        except (ValueError, IndexError):  # assistant
            print("Invalid block number.")  # assistant
    print("\nView: virtual assistant")  # assistant


def va_verify_chain_screen(default_path):  # assistant
    target = input(f"Chain file to verify (Enter for {default_path}): ").strip() or default_path  # assistant
    try:  # assistant
        loaded = load_chain(target)  # assistant
    except (OSError, ValueError) as err:  # assistant
        print(f"Verification error: failed to load {target} ({err})")  # assistant
        print("\nView: virtual assistant")  # assistant
        return  # assistant
    if loaded is None:  # assistant
        print(f"File not found: {target}")  # assistant
        print("\nView: virtual assistant")  # assistant
        return  # assistant
    ok, msg = verify_chain(loaded.get("blocks", []))  # assistant
    status = "VALID" if ok else "INVALID"  # assistant
    print(f"[{status}] {target}: {msg}")  # assistant
    print("\nView: virtual assistant")  # assistant


def show_blocks(data):
    names = data.get("names", {})
    for b in data["blocks"]:
        print(f"\nBlock #{b['index']} ({b['timestamp']})  validator: {fmt_account(b['validator'], names)}")
        print(f"  prev:   {b['prev_hash']}")
        print(f"  merkle: {b['merkle_root']}")
        print(f"  hash:   {b['hash']}")
        for tx in b["transactions"]:
            outs = ", ".join(
                f"{fmt_account(o['address'], names)}: {o['amount']}{' (locked)' if o.get('locked') else ''}"
                for o in tx["outputs"]
            )
            print(f"  tx {tx['id'][:12]} [{tx['type']}] -> {outs}  ({tx['note']})")
    print("\nView: own work")


def search_transaction(data):
    q = input("Transaction ID (full or prefix): ").strip().lower()
    if not q:
        return
    names = data.get("names", {})
    found = []
    for b in data["blocks"]:
        for tx in b["transactions"]:
            if tx["id"].lower().startswith(q):
                found.append((tx, b["index"], "confirmed"))
    for tx in data["waiting"]:
        if tx["id"].lower().startswith(q):
            found.append((tx, None, "waiting"))

    if not found:
        print("Transaction not found.")
        return

    for tx, blk_idx, status in found:
        print(f"\nTransaction {tx['id']}")
        print(f"  Type:   {tx['type']}    Status: {status}" + (f" (block #{blk_idx})" if blk_idx is not None else ""))
        print(f"  Time:   {tx['timestamp']}    Note: {tx['note']}")
        print(f"  Inputs ({len(tx['inputs'])}):")
        for inp in tx["inputs"]:
            print(f"    - {inp['tx_id'][:12]}...[{inp['output_index']}]")
        print(f"  Outputs ({len(tx['outputs'])}):")
        for idx, o in enumerate(tx["outputs"]):
            tag = " [locked]" if o.get("locked") else ""
            print(f"    [{idx}] {fmt_account(o['address'], names)} -> {o['amount']}{tag}")
    print("\nView: own work")


def main():
    chain_path = DEFAULT_CHAIN
    wallet_path = DEFAULT_WALLET
    if len(sys.argv) > 1:
        wallet_path = sys.argv[1]
    if len(sys.argv) > 2:
        chain_path = sys.argv[2]

    ensure_started(chain_path, wallet_path)

    while True:
        data = load_chain(chain_path)

        print(f"\n=== My PoS Blockchain ===  author: Aibergen Amanzhol")
        print(
            f"Chain: {chain_path}  Wallet: {wallet_path}  "
            f"Blocks: {len(data['blocks'])}  Waiting: {len(data['waiting'])}"
        )
        print(va_next_validator_line(data))  # assistant
        print("1. Create account (with 100-coin faucet)")
        print("2. Show accounts, balances and history")
        print("3. Send coins")
        print("4. Stake coins")
        print("5. Unstake coins")
        print("6. Create block (Proof of Stake)")
        print("7. Verify blockchain")
        print("8. Explorer: show blocks and details")
        print("9. Explorer: search transaction by ID")
        print("0. Exit")
        print("View: virtual assistant")  # assistant

        choice = input("> ").strip()
        data = load_chain(chain_path)

        if choice == "1":
            name = input("Account name: ").strip()
            if not name:
                print("Name cannot be empty.")
                continue
            try:
                acc = create_account(name, wallet_path)
                add_faucet_tx(acc["name"], acc["address"], chain_path)
                print(f"Created {fmt_account(acc['address'], {acc['address']: acc['name']})} and queued 100-coin faucet.")
            except ValueError as err:
                print(f"Error: {err}")
        elif choice == "2":
            show_accounts(data, wallet_path)
        elif choice == "3":
            handle_send(data, chain_path, wallet_path)
        elif choice == "4":
            handle_stake(data, chain_path, wallet_path)
        elif choice == "5":
            handle_unstake(data, chain_path, wallet_path)
        elif choice == "6":
            handle_create_block(data, chain_path, wallet_path)
        elif choice == "7":
            va_verify_chain_screen(chain_path)  # assistant
        elif choice == "8":
            va_show_blocks(data)  # assistant
        elif choice == "9":
            search_transaction(data)
        elif choice == "0":
            break
        else:
            print("Enter a number from 0 to 9.")


if __name__ == "__main__":
    main()
