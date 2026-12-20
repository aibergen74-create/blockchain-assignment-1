# Report Draft - Task Explanations

## Task 1. Hash function by hand
This loop runs the 64 rounds of SHA-256 on each 64-byte chunk of the padded message. In every round it mixes the eight 32-bit state variables (a through h) using right rotations (rotr), XOR, choice (ch), majority (maj), the round constant K[i], and message word w[i]. & MASK keeps every sum within 32 bits because Python integers have no fixed bit width. Running this 64 times is what gives the avalanche effect, where changing one character flips around half of the 256 output bits.

## Task 2. Merkle tree
This function computes the Merkle root for all records inside one block. First it hashes each record to build the leaf level. If a level has an odd number of hashes, it repeats the last hash, just like Bitcoin. Then it joins pairs of lowercase hex hashes (left + right) and hashes each pair until only one root hash is left, which gets saved in the block header.

## Task 3. Blocks and the shared file
calc_block_hash puts all six block header fields into one string in a fixed order and hashes it with sha256. Because the Merkle root and prev_hash are inside the header, changing any record or link changes the block hash. make_genesis creates block 0 with a 64-zero prev_hash when chain.json does not exist yet. Every command loads and saves this same chain.json file so multiple windows stay in sync.

## Task 4. Mining with simple Proof of Work
When the user mines a block, the program reloads chain.json, puts reward -> <miner>: 50 at the start of the waiting records, and computes the Merkle root. It sets prev_hash to the last block's hash and starts nonce at 0. The while loop increments nonce by 1 until the calculated block hash starts with 00, which takes around 256 tries on average. After that it saves the new block and clears the waiting list.

## Task 5. Verification with hashes
verify_chain goes through every block from the genesis block to the end of the file. It checks that block numbers are sequential, prev_hash matches the previous block's hash, the Merkle root matches the records, the header hash matches the stored hash, and mined blocks start with 00. As soon as any check fails (for example after editing chain.json), it stops and returns the block number and the reason.

## Task 6. Console client
The console client takes the miner name from command-line arguments (or asks for it) so two windows can run as Miner1 and Miner2 on the same chain.json. Before printing the menu and before every action, it calls load_data(path) to read the latest blocks from disk. That way, when one window mines a block or adds a record, the second window immediately sees the updated blockchain.
