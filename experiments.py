import copy
import json
import os
import tempfile
from wallet import create_account, short_addr
from transactions import make_signed_tx, select_utxos, calc_tx_id
from pos_blockchain import (
    init_chain,
    load_chain,
    save_chain,
    add_faucet_tx,
    add_waiting_tx,
    build_utxo_set,
    next_validator_info,
    create_block,
    verify_chain,
    calc_block_merkle,
    calc_block_hash,
)
from signature import sign


def run_pos_experiment(num_blocks=120):
    print(f"=== Task 5: Proof of Stake Experiment ({num_blocks} blocks, stakes 50 / 30 / 20) ===")
    with tempfile.TemporaryDirectory() as tmp:
        chain_path = os.path.join(tmp, "exp_chain.json")
        wallet_path = os.path.join(tmp, "exp_wallet.json")

        victor = create_account("Victor", wallet_path)
        alice = create_account("Alice", wallet_path)
        bob = create_account("Bob", wallet_path)
        keys = {
            victor["address"]: tuple(victor["private_key"]),
            alice["address"]: tuple(alice["private_key"]),
            bob["address"]: tuple(bob["private_key"]),
        }

        init_chain("Victor", victor["address"], chain_path)
        add_faucet_tx("Alice", alice["address"], chain_path)
        add_faucet_tx("Bob", bob["address"], chain_path)
        create_block(victor["address"], keys[victor["address"]], chain_path)

        data = load_chain(chain_path)
        utxo = build_utxo_set(data["blocks"])
        a_in, a_tot = select_utxos(alice["address"], 30, utxo, locked=False)
        a_stake = make_signed_tx(
            "stake",
            keys[alice["address"]],
            a_in,
            [
                {"address": alice["address"], "amount": 30, "locked": True},
                {"address": alice["address"], "amount": a_tot - 30, "locked": False},
            ],
            note="alice stake 30",
        )
        add_waiting_tx(a_stake, chain_path, expected_sender=alice["address"])

        b_in, b_tot = select_utxos(bob["address"], 20, utxo, locked=False)
        b_stake = make_signed_tx(
            "stake",
            keys[bob["address"]],
            b_in,
            [
                {"address": bob["address"], "amount": 20, "locked": True},
                {"address": bob["address"], "amount": b_tot - 20, "locked": False},
            ],
            note="bob stake 20",
        )
        add_waiting_tx(b_stake, chain_path, expected_sender=bob["address"])

        create_block(victor["address"], keys[victor["address"]], chain_path)

        counts = {victor["address"]: 0, alice["address"]: 0, bob["address"]: 0}
        for _ in range(num_blocks):
            data = load_chain(chain_path)
            _, chosen, _ = next_validator_info(data)
            block, reason = create_block(chosen, keys[chosen], chain_path)
            assert block is not None, reason
            counts[chosen] += 1

        data = load_chain(chain_path)
        ok, msg = verify_chain(data["blocks"])
        print(f"Chain verification after {len(data['blocks'])} blocks: {msg} (ok={ok})")
        print(f"{'Validator':<12} {'Stake':<8} {'Stake %':<10} {'Blocks':<8} {'Block %'}")
        for acc, st in ((victor, 50), (alice, 30), (bob, 20)):
            cnt = counts[acc["address"]]
            print(f"{acc['name']:<12} {st:<8} {st:>5.1f}%     {cnt:<8} {cnt / num_blocks * 100:>5.1f}%")


def run_four_attacks():
    print("\n=== Task 6: Four Attack Demonstrations ===")
    with tempfile.TemporaryDirectory() as tmp:
        chain_path = os.path.join(tmp, "atk_chain.json")
        wallet_path = os.path.join(tmp, "atk_wallet.json")

        victor = create_account("Victor", wallet_path)
        alice = create_account("Alice", wallet_path)
        bob = create_account("Bob", wallet_path)
        keys = {
            victor["address"]: tuple(victor["private_key"]),
            alice["address"]: tuple(alice["private_key"]),
            bob["address"]: tuple(bob["private_key"]),
        }

        init_chain("Victor", victor["address"], chain_path)
        add_faucet_tx("Alice", alice["address"], chain_path)
        add_faucet_tx("Bob", bob["address"], chain_path)
        create_block(victor["address"], keys[victor["address"]], chain_path)

        data = load_chain(chain_path)
        utxo = build_utxo_set(data["blocks"])
        a_in, a_tot = select_utxos(alice["address"], 30, utxo, locked=False)
        tx_pay = make_signed_tx(
            "transfer",
            keys[alice["address"]],
            a_in,
            [
                {"address": bob["address"], "amount": 30, "locked": False},
                {"address": alice["address"], "amount": a_tot - 30, "locked": False},
            ],
            note="for lunch",
        )
        add_waiting_tx(tx_pay, chain_path, expected_sender=alice["address"])
        create_block(victor["address"], keys[victor["address"]], chain_path)

        base_data = load_chain(chain_path)
        ok, msg = verify_chain(base_data["blocks"])
        print(f"Baseline chain: {msg} (ok={ok})")

        # Attack 1: Changed amount
        c1 = copy.deepcopy(base_data["blocks"])
        c1[2]["transactions"][0]["outputs"][0]["amount"] = 99
        ok1, msg1 = verify_chain(c1)
        print(f"1. Changed amount    -> valid={ok1} | {msg1}")

        # Attack 2: Double spend (reuse Alice's already spent faucet UTXO in block 3)
        c2 = copy.deepcopy(base_data["blocks"])
        dup_tx = copy.deepcopy(tx_pay)
        dup_tx["note"] = "double spend"
        dup_tx["id"] = calc_tx_id(dup_tx)
        reward3 = copy.deepcopy(c2[2]["transactions"][-1])
        reward3["note"] = "block #3 reward"
        reward3["id"] = calc_tx_id(reward3)
        b3 = {
            "index": 3,
            "timestamp": c2[2]["timestamp"],
            "prev_hash": c2[2]["hash"],
            "merkle_root": calc_block_merkle([dup_tx, reward3]),
            "validator": victor["address"],
            "signature": "",
            "transactions": [dup_tx, reward3],
        }
        b3["hash"] = calc_block_hash(b3)
        b3["signature"] = sign(b3["hash"], keys[victor["address"]])
        c2.append(b3)
        ok2, msg2 = verify_chain(c2)
        print(f"2. Double spend      -> valid={ok2} | {msg2}")

        # Attack 3: Forged signature (signed with Bob's key instead of Alice's, hashes recomputed)
        c3 = copy.deepcopy(base_data["blocks"])
        forged = copy.deepcopy(tx_pay)
        forged["inputs"][0]["signature"] = sign("forged", keys[bob["address"]])
        c3[2]["transactions"][0] = forged
        c3[2]["merkle_root"] = calc_block_merkle(c3[2]["transactions"])
        c3[2]["hash"] = calc_block_hash(c3[2])
        c3[2]["signature"] = sign(c3[2]["hash"], keys[victor["address"]])
        ok3, msg3 = verify_chain(c3)
        print(f"3. Forged signature  -> valid={ok3} | {msg3}")

        # Attack 4: Wrong validator (Bob signs block 2 instead of Victor)
        c4 = copy.deepcopy(base_data["blocks"])
        c4[2]["validator"] = bob["address"]
        c4[2]["hash"] = calc_block_hash(c4[2])
        c4[2]["signature"] = sign(c4[2]["hash"], keys[bob["address"]])
        ok4, msg4 = verify_chain(c4)
        print(f"4. Wrong validator   -> valid={ok4} | {msg4}")


if __name__ == "__main__":
    run_pos_experiment(120)
    run_four_attacks()
