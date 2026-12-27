# Blockchain Technologies 1 - Assignment 1 & Assignment 2

Warning: your keys are small and your code has not been audited. Never use it for real data or real money.

Machine-generated files: none.

## Overview

- **Branch `assignment-1`**: SHA-256 from scratch (`sha256.py`), Merkle tree & proofs (`merkle.py`), Proof of Work blockchain (`blockchain.py`), and console client (`main.py`).
- **Branch `assignment-2`**: Accounts, 512-bit RSA asymmetric encryption (`rsa.py`), digital signatures (`signature.py`), local wallet (`wallet.py`), UTXO transactions (`transactions.py`), Proof of Stake & full verification (`pos_blockchain.py`), and console client/explorer (`main_pos.py`). Both `sha256.py` and `merkle.py` from Assignment 1 are imported directly without rewriting.

## Structure (Assignment 2)

- `sha256.py` - SHA-256 hash function from Assignment 1 (imported as a library).
- `merkle.py` - Merkle tree root and proof verification from Assignment 1 (imported as a library).
- `rsa.py` - 512-bit RSA key generation, Miller-Rabin primality test, Extended Euclidean Algorithm, modular exponentiation, and chunked text encryption/decryption from scratch.
- `signature.py` - Digital signature (`sign`, `verify`) importing `sha256.py` and `rsa.py`.
- `wallet.py` - Account key pairs stored in a local wallet file (`wallet.json`, excluded via `.gitignore`) and UTXO balance lookup.
- `transactions.py` - Transaction types (`genesis`, `faucet`, `reward`, `transfer`, `stake`, `unstake`), signing payload, UTXO selection, and all 8 rejection rules.
- `pos_blockchain.py` - Shared `chain_pos.json` storage, deterministic Proof of Stake validator selection, signed block creation, and full UTXO + emission verification.
- `main_pos.py` - Multi-window console client and blockchain explorer.
- `experiments.py` - 120-block Proof of Stake stake-share experiment (stakes 50/30/20) and 4-attack verification test.
- `test_assignment2.py` - Unit tests for RSA, digital signatures, UTXO rules, Proof of Stake, and attack detection.

## How to Run

1. Run unit tests:
   ```bash
   python -m unittest test_assignment2.py -v
   ```
2. Run RSA and digital signature standalone checks:
   ```bash
   python rsa.py
   python signature.py
   ```
3. Run the 120-block Proof of Stake experiment and 4-attack check:
   ```bash
   python experiments.py
   ```
4. Start two console clients on the same blockchain file (in two separate terminal windows):
   ```bash
   python main_pos.py
   ```
   (Optionally pass custom wallet and chain paths: `python main_pos.py wallet.json chain_pos.json`.)

## Chosen Asymmetric Algorithm & Known Limits

- **Algorithm**: RSA with 512-bit modulus `n = p * q`, implemented using Python big integers with custom `mod_pow`, `gcd`/`egcd`/`mod_inverse`, and 20-round Miller-Rabin primality testing. Because `n` is 512 bits and SHA-256 is 256 bits, `h < n` always holds during signing (no truncation needed).
- **Known limits**:
  - 512-bit RSA keys are only for learning and can be factored with modern hardware (real systems use 2048+ bits or elliptic curves).
  - Textbook RSA without OAEP/PSS padding is vulnerable to mathematical attacks in production.
  - Private keys are stored in plaintext in local `wallet.json` (excluded from Git via `.gitignore`).
  - No P2P networking or file locking for simultaneous writes from two windows.
