# Blockchain Technologies 1: Assignment 2 Report

## Statement of contribution (First page)

I implemented the Assignment 1 libraries (`sha256.py`, `merkle.py`) and the core Assignment 2 modules (`rsa.py`, `signature.py`, `wallet.py`, `transactions.py`, `pos_blockchain.py`, `experiments.py`, base `main_pos.py`, base `test_assignment2.py`, and initial `report/draft-2.md`) myself.

Antigravity (Gemini) contributed only within the limits permitted by Section 1.5 (all committed separately under `Antigravity (Gemini) <ai@example.invalid>` and marked in code):
- `main_pos.py` (`va_` display helpers, 56 of 383 code lines = 14.6%, marked `# assistant`, commit `view by assistant`)
- `attacks_generated.py` (helper script generating and verifying the 4 attack file copies, marked `# [AI]`)
- `test_assignment2.py` (`TestAssignment2Extra_generated`, 94 of 273 code lines = 34.4%, marked `# [AI]`)
- `README.md`, `PROMPTS.md`, and the layout of `report/report-2.md` (using the already-committed explanations from `report/draft-2.md`).

[Student: confirm/adjust this statement if you edit anything further before exporting to PDF.]

---

## Git repository

- **Public repository**: https://github.com/aibergen74-create/blockchain-assignment-1
- **Branch**: `assignment-2`
- **Last commit hash of Assignment 1 (`assignment-1`)**: `a4dafadcf2b75f55e2b0b11aa09a7da719553d1e`
- **Full last commit hash of Assignment 2 (`assignment-2`)**: `[STUDENT: run git rev-parse HEAD after final push and paste 40-char hash here]`

### Commit authors and history

`[STUDENT: paste output of git shortlog -sn assignment-1..assignment-2 and git log --oneline assignment-1..assignment-2]`

---

## Your contribution by task

| Task | Done by me | Done by others or by tools (which) | Commits |
| :--- | :--- | :--- | :--- |
| 1. Asymmetric encryption | `rsa.py` (512-bit RSA, Miller-Rabin, `mod_pow`, `egcd`/`mod_inverse`, chunked encrypt/decrypt) | None | `84b502f` |
| 2. Digital signature | `signature.py` (`sign`, `verify`, 3 test cases importing `sha256.py` and `rsa.py`) | None | `e1959d5` |
| 3. Accounts and wallets | `wallet.py` (`create_account`, `find_account`, `get_private_key`, `get_balance` from UTXO) | None | `4711114` |
| 4. Transactions and UTXO | `transactions.py` (`calc_tx_id`, `tx_sign_payload`, `select_utxos`, `validate_transaction` with 8 rules) | None | `24f4159` |
| 5. Proof of Stake | `pos_blockchain.py` (`choose_validator`, `create_block`, genesis/reward), `experiments.py` (120-block experiment) | None | `171d1d9`, `30d4b79` |
| 6. Full verification | `pos_blockchain.py` (`verify_chain`), `experiments.py` (4 attack demos) | Antigravity (Gemini): `attacks_generated.py` helper to save 4 attack JSON file copies | `171d1d9`, `30d4b79`, `6a3ea5a` |
| 7. Console client and explorer | `main_pos.py` (menus, account/send/stake/unstake/create block, account history, tx search) | Antigravity (Gemini): `va_` single-block view & file-verify helpers (56/383 lines = 14.6%) | `68d7d5d`, `e462bff` |
| Tests & Docs | `test_assignment2.py` (`TestAssignment2`, 179 code lines), `README.md`, `report/draft-2.md` | Antigravity (Gemini): `TestAssignment2Extra_generated` (94/273 lines = 34.4%), `README.md`, `PROMPTS.md`, `report/report-2.md` layout | `30d4b79`, `9642e35`, `8e750e5`, `[docs commit hashes]` |

---

## Screenshots of your running program

`[STUDENT: insert real screenshots taken from your own program runs:]`
1. **3 accounts with available and locked balances**
2. **3 transactions between them**
3. **The blocks containing these transactions opened in the explorer**
4. **Two clients open with the same blockchain file, successful verification, and one detected attack**
5. **Result of the 100-block (120-block) PoS experiment (`python experiments.py`)**

---

## Task explanations and key code snippets

### Task 1. Asymmetric encryption

- **Feature**: Task 1. Asymmetric encryption
- **Code snippet**: `[STUDENT: choose and paste the most important 5-20 lines from rsa.py with exact line numbers]`
- **Written by**: Me (Admin)
- **Use of tools**: Not used for code
- **Explanation** (from committed `report/draft-2.md`):
  `generate_keys` creates two prime numbers using our own Miller-Rabin check and multiplies them to get a 512-bit modulus `n`. It finds the private exponent `d` using the iterative Extended Euclidean Algorithm so `(e * d) mod phi == 1`. All modular powers use our own binary exponentiation function `mod_pow` instead of built-in `pow(a, b, m)`. `encrypt` splits long messages into chunks smaller than `n` with a leading `0x01` byte so `decrypt` restores the exact original text.

### Task 2. Digital signature

- **Feature**: Task 2. Digital signature
- **Code snippet**: `[STUDENT: choose and paste the most important 5-20 lines from signature.py with exact line numbers]`
- **Written by**: Me (Admin)
- **Use of tools**: Not used for code
- **Explanation** (from committed `report/draft-2.md`):
  `sign` imports `sha256` from Assignment 1 and `mod_pow` from `rsa.py`. It hashes the message to a 256-bit integer `h` and raises it to the private exponent `d` modulo `n`. `verify` hashes the message again, raises the signature to the public exponent `e` modulo `n`, and checks if the recovered value equals `h`. Only the matching private key and unchanged message pass verification.

### Task 3. Accounts and wallets

- **Feature**: Task 3. Accounts and wallets
- **Code snippet**: `[STUDENT: choose and paste the most important 5-20 lines from wallet.py with exact line numbers]`
- **Written by**: Me (Admin)
- **Use of tools**: Not used for code
- **Explanation** (from committed `report/draft-2.md`):
  `create_account` generates a fresh 512-bit RSA key pair, formats the public key as the account address (`e:n` in hex), and saves the private key only in the local `wallet.json` file which is ignored by Git. Every new account receives 100 coins through a faucet transaction queued for the next block. `get_balance` never reads a stored balance field; instead it scans the UTXO set and sums available and locked outputs for that address.

### Task 4. Transactions and UTXO

- **Feature**: Task 4. Transactions and UTXO
- **Code snippet**: `[STUDENT: choose and paste the most important 5-20 lines from transactions.py with exact line numbers]`
- **Written by**: Me (Admin)
- **Use of tools**: Not used for code
- **Explanation** (from committed `report/draft-2.md`):
  `validate_transaction` checks a transaction before it enters the waiting list or during chain verification. It verifies the transaction `id` hash, checks that all output amounts are positive integers, rejects duplicate or already-spent inputs, checks that `transfer` and `stake` do not spend locked outputs, and verifies every input signature against the UTXO owner's public key. It also enforces that total inputs equal total outputs and that `unstake` never leaves zero locked coins in the system.

### Task 5. Proof of Stake instead of Proof of Work

- **Feature**: Task 5. Proof of Stake instead of Proof of Work
- **Code snippet**: `[STUDENT: choose and paste the most important 5-20 lines from pos_blockchain.py with exact line numbers]`
- **Written by**: Me (Admin)
- **Use of tools**: Not used for code
- **Explanation** (from committed `report/draft-2.md`):
  `choose_validator` computes a deterministic seed by hashing the previous block hash plus the new block number, then takes `ticket = seed mod total_stake`. It iterates over validators sorted by address using only stakes from before the current block and picks the first validator whose running total exceeds `ticket`. `create_block` checks that the local wallet holds the chosen validator's private key, adds a 10-coin reward transaction, and signs the block hash.

### Task 6. Full verification

- **Feature**: Task 6. Full verification
- **Code snippet**: `[STUDENT: choose and paste the most important 5-20 lines from pos_blockchain.py with exact line numbers]`
- **Written by**: Me (Admin) (`attacks_generated.py` helper written by Antigravity (Gemini))
- **Use of tools**: Antigravity (Gemini) wrote `attacks_generated.py` to generate and verify the 4 attack copy files (`# [AI]`).
- **Explanation** (from committed `report/draft-2.md`):
  `verify_chain` starts from an empty UTXO set and replays every block from genesis to the tip. It checks block indices, `prev_hash` links, Merkle roots, block hashes, deterministic validator selection using prior stakes, and validator block signatures. For each transaction it re-checks signatures, double-spending, locked outputs, faucet uniqueness, single 10-coin block reward, and the total coin supply formula `50 + 100 * created_accounts + 10 * blocks_after_genesis`.

### Task 7. Console client and explorer

- **Feature**: Task 7. Console client and explorer
- **Code snippet**: `[STUDENT: choose and paste the most important 5-20 lines from main_pos.py with exact line numbers]`
- **Written by**: Both (Me: base console client, accounts, transfers, staking, search; Antigravity (Gemini): `va_` display and file-verification helpers, 14.6% of code lines)
- **Use of tools**: Antigravity (Gemini) added `va_next_validator_line`, `va_print_block_detail`, `va_show_blocks`, and `va_verify_chain_screen` (`# assistant`, `View: virtual assistant`).
- **Explanation** (from committed `report/draft-2.md`):
  `main_pos.py` reloads `chain_pos.json` before every menu and action so two PowerShell windows stay synchronized on the same blockchain file. Users can create accounts, view available and locked balances with transaction history, send coins, stake or unstake, create PoS blocks, verify the chain, and inspect blocks or search transactions by ID. Every screen ends with `View: own work` (or `View: virtual assistant` where assistant display helpers were used).

---

## Statement of contribution (Last page)

I implemented the Assignment 1 libraries (`sha256.py`, `merkle.py`) and the core Assignment 2 modules (`rsa.py`, `signature.py`, `wallet.py`, `transactions.py`, `pos_blockchain.py`, `experiments.py`, base `main_pos.py`, base `test_assignment2.py`, and initial `report/draft-2.md`) myself.

Antigravity (Gemini) contributed only within the limits permitted by Section 1.5 (all committed separately under `Antigravity (Gemini) <ai@example.invalid>` and marked in code):
- `main_pos.py` (`va_` display helpers, 56 of 383 code lines = 14.6%, marked `# assistant`, commit `view by assistant`)
- `attacks_generated.py` (helper script generating and verifying the 4 attack file copies, marked `# [AI]`)
- `test_assignment2.py` (`TestAssignment2Extra_generated`, 94 of 273 code lines = 34.4%, marked `# [AI]`)
- `README.md`, `PROMPTS.md`, and the layout of `report/report-2.md` (using the already-committed explanations from `report/draft-2.md`).

[Student: confirm/adjust this statement if you edit anything further before exporting to PDF — must match Page 1 word-for-word.]
