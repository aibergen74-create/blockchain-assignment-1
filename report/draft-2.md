# Report Draft - Assignment 2 Task Explanations

## Task 1. Asymmetric encryption
generate_keys creates two prime numbers using our own Miller-Rabin check and multiplies them to get a 512-bit modulus n. It finds the private exponent d using the iterative Extended Euclidean Algorithm so (e * d) mod phi == 1. All modular powers use our own binary exponentiation function mod_pow instead of built-in pow(a, b, m). encrypt splits long messages into chunks smaller than n with a leading 0x01 byte so decrypt restores the exact original text.

## Task 2. Digital signature
sign imports sha256 from Assignment 1 and mod_pow from rsa.py. It hashes the message to a 256-bit integer h and raises it to the private exponent d modulo n. verify hashes the message again, raises the signature to the public exponent e modulo n, and checks if the recovered value equals h. Only the matching private key and unchanged message pass verification.

## Task 3. Accounts and wallets
create_account generates a fresh 512-bit RSA key pair, formats the public key as the account address (e:n in hex), and saves the private key only in the local wallet.json file which is ignored by Git. Every new account receives 100 coins through a faucet transaction queued for the next block. get_balance never reads a stored balance field; instead it scans the UTXO set and sums available and locked outputs for that address.

## Task 4. Transactions and UTXO
validate_transaction checks a transaction before it enters the waiting list or during chain verification. It verifies the transaction id hash, checks that all output amounts are positive integers, rejects duplicate or already-spent inputs, checks that transfer and stake do not spend locked outputs, and verifies every input signature against the UTXO owner's public key. It also enforces that total inputs equal total outputs and that unstake never leaves zero locked coins in the system.

## Task 5. Proof of Stake instead of Proof of Work
choose_validator computes a deterministic seed by hashing the previous block hash plus the new block number, then takes ticket = seed mod total_stake. It iterates over validators sorted by address using only stakes from before the current block and picks the first validator whose running total exceeds ticket. create_block checks that the local wallet holds the chosen validator's private key, adds a 10-coin reward transaction, and signs the block hash.

## Task 6. Full verification
verify_chain starts from an empty UTXO set and replays every block from genesis to the tip. It checks block indices, prev_hash links, Merkle roots, block hashes, deterministic validator selection using prior stakes, and validator block signatures. For each transaction it re-checks signatures, double-spending, locked outputs, faucet uniqueness, single 10-coin block reward, and the total coin supply formula 50 + 100 * created_accounts + 10 * blocks_after_genesis.

## Task 7. Console client and explorer
main_pos.py reloads chain_pos.json before every menu and action so two PowerShell windows stay synchronized on the same blockchain file. Users can create accounts, view available and locked balances with transaction history, send coins, stake or unstake, create PoS blocks, verify the chain, and inspect blocks or search transactions by ID. Every screen ends with View: own work.
