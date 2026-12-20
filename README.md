# Blockchain Technologies 1 - Assignment 1

Warning: this is a learning project only. The code is simplified and has not been audited. Never use it for real data or real money.

Machine-generated files: none.

## Structure

All modules, classes, and functions were written manually without AI-generated code, so no names carry `_generated` or `_artificial` suffixes.

- `sha256.py` - SHA-256 hash function written from scratch (no crypto libraries) and avalanche effect check.
- `merkle.py` - Merkle tree root, Merkle proof generation and proof check. Imports `sha256.py`.
- `blockchain.py` - blocks, genesis block, shared `chain.json` file, Proof of Work mining (`00`), and chain verification.
- `main.py` - console client. Can be started in several windows with the same `chain.json`.
- `test_blockchain.py` - unit tests for hash, Merkle tree, mining, and verification.

## Hash algorithm

SHA-256 implemented from scratch with basic operators and loops.

## How to run

Open two terminals in the project folder:

```bash
python main.py Miner1
```

```bash
python main.py Miner2
```

Run SHA-256 test values and avalanche demo:

```bash
python sha256.py
```

Run tests:

```bash
python -m unittest test_blockchain.py -v
```

## Known limits

- No accounts, keys, signatures, or balance checks.
- No network between clients, only one local JSON file.
- No lock if two windows press Mine at the exact same moment.
- Low fixed difficulty (`00`).

