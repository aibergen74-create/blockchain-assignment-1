import json
import os
import tempfile
import unittest

from sha256 import diff_bits, sha256
from merkle import merkle_proof, merkle_root, verify_proof
from blockchain import add_record, mine_block, verify_chain


class BlockchainTests(unittest.TestCase):
    def test_sha256_vectors(self):
        self.assertEqual(
            sha256(""),
            "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        )
        self.assertEqual(
            sha256("abc"),
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
        )

    def test_avalanche(self):
        h1 = sha256("Alice -> Bob: 30")
        h2 = sha256("Alice -> Bob: 31")
        self.assertGreater(diff_bits(h1, h2), 80)

    def test_merkle_vectors(self):
        self.assertEqual(
            merkle_root(["a", "b"]),
            "62af5c3cb8da3e4f25061e829ebeea5c7513c54949115b1acc225930a90154da",
        )
        self.assertEqual(
            merkle_root(["a", "b", "c"]),
            "0bdf27bf7ec894ca7cadfe491ec1a3ece840f117989e8c5e9bd7086467bf6c38",
        )
        self.assertEqual(merkle_root(["only"]), sha256("only"))

    def test_merkle_proof(self):
        recs = ["reward -> Miner1: 50", "Alice -> Bob: 10", "Bob -> Carol: 5"]
        root = merkle_root(recs)
        for i, rec in enumerate(recs):
            p = merkle_proof(recs, i)
            self.assertTrue(verify_proof(rec, p, root))
            self.assertFalse(verify_proof(rec + "x", p, root))

    def test_mining_and_verify(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "chain.json")
            add_record(path, "Alice -> Bob: 30")
            add_record(path, "Bob -> Carol: 10")
            b1 = mine_block(path, "Miner1")

            self.assertEqual(b1["number"], 1)
            self.assertTrue(b1["hash"].startswith("00"))
            self.assertEqual(b1["records"][0], "reward -> Miner1: 50")

            b2 = mine_block(path, "Miner2")
            self.assertEqual(b2["prev_hash"], b1["hash"])

            ok, msg = verify_chain(path)
            self.assertTrue(ok)
            self.assertEqual(msg, "Blockchain is valid")

            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            data["blocks"][1]["records"][1] = "Alice -> Bob: 999"
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f)

            ok, msg = verify_chain(path)
            self.assertFalse(ok)
            self.assertEqual(msg, "Block 1: wrong Merkle root")


if __name__ == "__main__":
    unittest.main()
