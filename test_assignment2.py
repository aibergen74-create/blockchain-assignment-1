# Automatically written code in this module (TestAssignment2Extra_generated): Antigravity (Gemini)
import copy
import os
import tempfile
import unittest

from rsa import mod_pow, gcd, mod_inverse, is_probable_prime, generate_keys, encrypt_int, decrypt_int, encrypt, decrypt
from signature import sign, verify
from wallet import create_account, get_balance
from transactions import make_signed_tx, select_utxos, validate_transaction, calc_tx_id
from pos_blockchain import (
    init_chain,
    load_chain,
    add_faucet_tx,
    add_waiting_tx,
    build_utxo_set,
    get_stakes,
    choose_validator,
    next_validator_info,
    create_block,
    verify_chain,
    calc_block_merkle,
    calc_block_hash,
)


class TestAssignment2(unittest.TestCase):
    def test_rsa_small_example_and_miller_rabin(self):
        p, q = 61, 53
        n = p * q
        phi = (p - 1) * (q - 1)
        e = 17
        d = mod_inverse(e, phi)
        self.assertEqual(n, 3233)
        self.assertEqual(d, 2753)
        self.assertEqual(encrypt_int(65, (e, n)), 2790)
        self.assertEqual(decrypt_int(2790, (d, n)), 65)
        self.assertEqual(gcd(48, 18), 6)
        self.assertEqual(mod_pow(2, 10, 1000), 24)
        self.assertFalse(is_probable_prime(561))  # Carmichael number
        self.assertTrue(is_probable_prime(7919))

    def test_rsa_512_encrypt_decrypt(self):
        pub1, priv1 = generate_keys(512)
        pub2, priv2 = generate_keys(512)
        self.assertGreaterEqual(pub1[1].bit_length(), 512)
        text = "Proof of Stake test message that spans multiple RSA chunks cleanly!"
        ct = encrypt(text, pub1)
        self.assertEqual(decrypt(ct, priv1), text)
        with self.assertRaises(ValueError):
            decrypt(ct, priv2)

    def test_digital_signature_three_cases(self):
        pub1, priv1 = generate_keys(512)
        pub2, _ = generate_keys(512)
        msg = "transfer 30 coins"
        sig = sign(msg, priv1)
        self.assertTrue(verify(msg, sig, pub1))
        self.assertFalse(verify(msg + "x", sig, pub1))
        self.assertFalse(verify(msg, sig, pub2))

    def test_utxo_and_eight_rejection_rules(self):
        with tempfile.TemporaryDirectory() as tmp:
            chain_path = os.path.join(tmp, "c.json")
            wallet_path = os.path.join(tmp, "w.json")
            victor = create_account("Victor", wallet_path)
            alice = create_account("Alice", wallet_path)
            bob = create_account("Bob", wallet_path)

            init_chain("Victor", victor["address"], chain_path)
            add_faucet_tx("Alice", alice["address"], chain_path)
            add_faucet_tx("Bob", bob["address"], chain_path)
            create_block(victor["address"], tuple(victor["private_key"]), chain_path)

            data = load_chain(chain_path)
            utxo = build_utxo_set(data["blocks"])
            self.assertEqual(get_balance(alice["address"], utxo), (100, 0))
            self.assertEqual(get_balance(victor["address"], utxo), (10, 50))

            a_in, _ = select_utxos(alice["address"], 100, utxo, locked=False)
            v_locked, _ = select_utxos(victor["address"], 50, utxo, locked=True)

            # Rule 1: non-existent input
            tx1 = make_signed_tx(
                "transfer",
                tuple(alice["private_key"]),
                [("0" * 64, 0)],
                [{"address": bob["address"], "amount": 10, "locked": False}],
            )
            ok, _ = validate_transaction(tx1, utxo)
            self.assertFalse(ok)

            # Rule 2: same output used twice in one tx
            tx2 = make_signed_tx(
                "transfer",
                tuple(alice["private_key"]),
                [a_in[0], a_in[0]],
                [{"address": bob["address"], "amount": 200, "locked": False}],
            )
            ok, _ = validate_transaction(tx2, utxo)
            self.assertFalse(ok)

            # Rule 3 & 4: wrong sender / wrong signature
            tx3 = make_signed_tx(
                "transfer",
                tuple(bob["private_key"]),
                a_in,
                [{"address": bob["address"], "amount": 100, "locked": False}],
            )
            ok, _ = validate_transaction(tx3, utxo)
            self.assertFalse(ok)

            # Rule 5: zero or negative amount
            tx5 = make_signed_tx(
                "transfer",
                tuple(alice["private_key"]),
                a_in,
                [{"address": bob["address"], "amount": -5, "locked": False}],
            )
            ok, _ = validate_transaction(tx5, utxo)
            self.assertFalse(ok)

            # Rule 6: inputs != outputs
            tx6 = make_signed_tx(
                "transfer",
                tuple(alice["private_key"]),
                a_in,
                [{"address": bob["address"], "amount": 90, "locked": False}],
            )
            ok, _ = validate_transaction(tx6, utxo)
            self.assertFalse(ok)

            # Rule 7: transfer trying to spend locked output
            tx7 = make_signed_tx(
                "transfer",
                tuple(victor["private_key"]),
                v_locked,
                [{"address": bob["address"], "amount": 50, "locked": False}],
            )
            ok, _ = validate_transaction(tx7, utxo)
            self.assertFalse(ok)

            # Rule 8: unstake leaving 0 locked coins in the system
            tx8 = make_signed_tx(
                "unstake",
                tuple(victor["private_key"]),
                v_locked,
                [{"address": victor["address"], "amount": 50, "locked": False}],
            )
            ok, _ = validate_transaction(tx8, utxo)
            self.assertFalse(ok)

            # Valid transfer + rule 2 waiting double-spend check
            tx_ok = make_signed_tx(
                "transfer",
                tuple(alice["private_key"]),
                a_in,
                [
                    {"address": bob["address"], "amount": 30, "locked": False},
                    {"address": alice["address"], "amount": 70, "locked": False},
                ],
                note="lunch",
            )
            ok, _ = add_waiting_tx(tx_ok, chain_path, expected_sender=alice["address"])
            self.assertTrue(ok)
            ok_dup, _ = add_waiting_tx(tx_ok, chain_path, expected_sender=alice["address"])
            self.assertFalse(ok_dup)

    def test_pos_verification_and_attacks(self):
        with tempfile.TemporaryDirectory() as tmp:
            chain_path = os.path.join(tmp, "c.json")
            wallet_path = os.path.join(tmp, "w.json")
            victor = create_account("Victor", wallet_path)
            alice = create_account("Alice", wallet_path)
            bob = create_account("Bob", wallet_path)

            init_chain("Victor", victor["address"], chain_path)
            add_faucet_tx("Alice", alice["address"], chain_path)
            add_faucet_tx("Bob", bob["address"], chain_path)
            create_block(victor["address"], tuple(victor["private_key"]), chain_path)

            data = load_chain(chain_path)
            utxo = build_utxo_set(data["blocks"])
            b_in, _ = select_utxos(bob["address"], 50, utxo, locked=False)
            tx_stake = make_signed_tx(
                "stake",
                tuple(bob["private_key"]),
                b_in,
                [
                    {"address": bob["address"], "amount": 50, "locked": True},
                    {"address": bob["address"], "amount": 50, "locked": False},
                ],
                note="bob stake",
            )
            ok, _ = add_waiting_tx(tx_stake, chain_path, expected_sender=bob["address"])
            self.assertTrue(ok)
            create_block(victor["address"], tuple(victor["private_key"]), chain_path)

            data = load_chain(chain_path)
            ok, msg = verify_chain(data["blocks"])
            self.assertTrue(ok, msg)

            # Wrong validator attack
            bad = copy.deepcopy(data["blocks"])
            bad[2]["validator"] = bob["address"]
            bad[2]["hash"] = calc_block_hash(bad[2])
            bad[2]["signature"] = sign(bad[2]["hash"], tuple(bob["private_key"]))
            ok_bad, _ = verify_chain(bad)
            self.assertFalse(ok_bad)


class TestAssignment2Extra_generated(unittest.TestCase):  # [AI]
    def test_unstake_and_validator_selection_artificial(self):  # [AI]
        with tempfile.TemporaryDirectory() as tmp_artificial:  # [AI]
            chain_path_artificial = os.path.join(tmp_artificial, "c.json")  # [AI]
            wallet_path_artificial = os.path.join(tmp_artificial, "w.json")  # [AI]
            victor_artificial = create_account("Victor", wallet_path_artificial)  # [AI]
            bob_artificial = create_account("Bob", wallet_path_artificial)  # [AI]
            init_chain("Victor", victor_artificial["address"], chain_path_artificial)  # [AI]
            add_faucet_tx("Bob", bob_artificial["address"], chain_path_artificial)  # [AI]
            create_block(victor_artificial["address"], tuple(victor_artificial["private_key"]), chain_path_artificial)  # [AI]

            data_artificial = load_chain(chain_path_artificial)  # [AI]
            utxo_artificial = build_utxo_set(data_artificial["blocks"])  # [AI]
            b_in_artificial, _ = select_utxos(bob_artificial["address"], 40, utxo_artificial, locked=False)  # [AI]
            tx_stake_artificial = make_signed_tx(  # [AI]
                "stake",  # [AI]
                tuple(bob_artificial["private_key"]),  # [AI]
                b_in_artificial,  # [AI]
                [  # [AI]
                    {"address": bob_artificial["address"], "amount": 40, "locked": True},  # [AI]
                    {"address": bob_artificial["address"], "amount": 60, "locked": False},  # [AI]
                ],  # [AI]
                note="stake",  # [AI]
            )  # [AI]
            ok_artificial, _ = add_waiting_tx(tx_stake_artificial, chain_path_artificial, expected_sender=bob_artificial["address"])  # [AI]
            self.assertTrue(ok_artificial)  # [AI]
            create_block(victor_artificial["address"], tuple(victor_artificial["private_key"]), chain_path_artificial)  # [AI]

            data_artificial = load_chain(chain_path_artificial)  # [AI]
            utxo_artificial = build_utxo_set(data_artificial["blocks"])  # [AI]
            self.assertEqual(get_balance(bob_artificial["address"], utxo_artificial), (60, 40))  # [AI]
            b_locked_artificial = [  # [AI]
                k_artificial for k_artificial, out_artificial in utxo_artificial.items()  # [AI]
                if out_artificial["address"] == bob_artificial["address"] and out_artificial.get("locked")  # [AI]
            ]  # [AI]
            tx_unstake_artificial = make_signed_tx(  # [AI]
                "unstake",  # [AI]
                tuple(bob_artificial["private_key"]),  # [AI]
                b_locked_artificial,  # [AI]
                [{"address": bob_artificial["address"], "amount": 40, "locked": False}],  # [AI]
                note="unstake",  # [AI]
            )  # [AI]
            ok_unstake_artificial, _ = add_waiting_tx(tx_unstake_artificial, chain_path_artificial, expected_sender=bob_artificial["address"])  # [AI]
            self.assertTrue(ok_unstake_artificial)  # [AI]

            data_artificial = load_chain(chain_path_artificial)  # [AI]
            _, chosen_artificial, stakes_artificial = next_validator_info(data_artificial)  # [AI]
            self.assertEqual(stakes_artificial[victor_artificial["address"]], 50)  # [AI]
            self.assertEqual(stakes_artificial[bob_artificial["address"]], 40)  # [AI]
            priv_artificial = victor_artificial["private_key"] if chosen_artificial == victor_artificial["address"] else bob_artificial["private_key"]  # [AI]
            create_block(chosen_artificial, tuple(priv_artificial), chain_path_artificial)  # [AI]

            data_artificial = load_chain(chain_path_artificial)  # [AI]
            utxo_after_artificial = build_utxo_set(data_artificial["blocks"])  # [AI]
            self.assertEqual(get_balance(bob_artificial["address"], utxo_after_artificial)[1], 0)  # [AI]
            ok_chain_artificial, msg_artificial = verify_chain(data_artificial["blocks"])  # [AI]
            self.assertTrue(ok_chain_artificial, msg_artificial)  # [AI]
            with self.assertRaises(ValueError):  # [AI]
                choose_validator("0" * 64, 1, {})  # [AI]

    def test_all_four_attack_copies_artificial(self):  # [AI]
        from attacks_generated import verify_attack_files_artificial  # [AI]
        with tempfile.TemporaryDirectory() as tmp_artificial:  # [AI]
            results_artificial = verify_attack_files_artificial(tmp_artificial)  # [AI]
            self.assertEqual(len(results_artificial), 4)  # [AI]
            for _, path_artificial, ok_artificial, msg_artificial in results_artificial:  # [AI]
                self.assertTrue(os.path.exists(path_artificial))  # [AI]
                self.assertFalse(ok_artificial)  # [AI]
                self.assertTrue(msg_artificial.startswith("Block "))  # [AI]

    def test_faucet_reward_and_supply_rules_artificial(self):  # [AI]
        with tempfile.TemporaryDirectory() as tmp_artificial:  # [AI]
            chain_path_artificial = os.path.join(tmp_artificial, "c.json")  # [AI]
            wallet_path_artificial = os.path.join(tmp_artificial, "w.json")  # [AI]
            victor_artificial = create_account("Victor", wallet_path_artificial)  # [AI]
            alice_artificial = create_account("Alice", wallet_path_artificial)  # [AI]
            init_chain("Victor", victor_artificial["address"], chain_path_artificial)  # [AI]
            add_faucet_tx("Alice", alice_artificial["address"], chain_path_artificial)  # [AI]
            create_block(victor_artificial["address"], tuple(victor_artificial["private_key"]), chain_path_artificial)  # [AI]

            data_artificial = load_chain(chain_path_artificial)  # [AI]
            bad_faucet_artificial = copy.deepcopy(data_artificial["blocks"])  # [AI]
            dup_faucet_artificial = copy.deepcopy(bad_faucet_artificial[1]["transactions"][0])  # [AI]
            dup_faucet_artificial["timestamp"] = "2099-01-01 00:00:00"  # [AI]
            dup_faucet_artificial["id"] = calc_tx_id(dup_faucet_artificial)  # [AI]
            bad_faucet_artificial[1]["transactions"].insert(1, dup_faucet_artificial)  # [AI]
            bad_faucet_artificial[1]["merkle_root"] = calc_block_merkle(bad_faucet_artificial[1]["transactions"])  # [AI]
            bad_faucet_artificial[1]["hash"] = calc_block_hash(bad_faucet_artificial[1])  # [AI]
            bad_faucet_artificial[1]["signature"] = sign(bad_faucet_artificial[1]["hash"], tuple(victor_artificial["private_key"]))  # [AI]
            ok_dup_artificial, msg_dup_artificial = verify_chain(bad_faucet_artificial)  # [AI]
            self.assertFalse(ok_dup_artificial)  # [AI]
            self.assertIn("faucet", msg_dup_artificial)  # [AI]

            bad_reward_artificial = copy.deepcopy(data_artificial["blocks"])  # [AI]
            bad_reward_artificial[1]["transactions"][-1]["outputs"][0]["amount"] = 25  # [AI]
            bad_reward_artificial[1]["transactions"][-1]["id"] = calc_tx_id(bad_reward_artificial[1]["transactions"][-1])  # [AI]
            bad_reward_artificial[1]["merkle_root"] = calc_block_merkle(bad_reward_artificial[1]["transactions"])  # [AI]
            bad_reward_artificial[1]["hash"] = calc_block_hash(bad_reward_artificial[1])  # [AI]
            bad_reward_artificial[1]["signature"] = sign(bad_reward_artificial[1]["hash"], tuple(victor_artificial["private_key"]))  # [AI]
            ok_rew_artificial, msg_rew_artificial = verify_chain(bad_reward_artificial)  # [AI]
            self.assertFalse(ok_rew_artificial)  # [AI]
            self.assertIn("reward", msg_rew_artificial)  # [AI]


if __name__ == "__main__":
    unittest.main()
