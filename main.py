import sys

from blockchain import (
    add_record,
    check_record_proof,
    load_data,
    mine_block,
    verify_chain,
)

AUTHOR = "Aibergen Amanzhol"
CHAIN_FILE = "chain.json"


def show_menu(miner, path, count):
    print()
    print(f"=== My Blockchain ===   author: {AUTHOR}   interface: handmade")
    print(f"Miner: {miner}   file: {path}   blocks: {count}")
    print("1. Add a record")
    print("2. Show waiting records")
    print("3. Mine")
    print("4. Verify")
    print("5. Show blocks and block details")
    print("6. Check a record with a Merkle proof")
    print("0. Exit")


def main():
    if len(sys.argv) > 1:
        miner = sys.argv[1]
    else:
        miner = input("Miner name: ").strip() or "Miner1"

    path = sys.argv[2] if len(sys.argv) > 2 else CHAIN_FILE
    load_data(path)

    while True:
        data = load_data(path)
        show_menu(miner, path, len(data["blocks"]))
        cmd = input("> ").strip()

        if cmd == "1":
            rec = input("Record (e.g. Alice -> Bob: 30): ").strip()
            if rec:
                add_record(path, rec)
                print("Added.")

        elif cmd == "2":
            waiting = load_data(path)["waiting"]
            if not waiting:
                print("No waiting records.")
            else:
                for i, r in enumerate(waiting):
                    print(f"  {i}: {r}")

        elif cmd == "3":
            b = mine_block(path, miner)
            print(f"Mined block #{b['number']}")
            print(f"Records:     {len(b['records'])}")
            print(f"Merkle root: {b['merkle_root']}")
            print(f"Nonce:       {b['nonce']}")
            print(f"Block hash:  {b['hash']}")

        elif cmd == "4":
            _, msg = verify_chain(path)
            print(msg)

        elif cmd == "5":
            blocks = load_data(path)["blocks"]
            for b in blocks:
                print(f"\nBlock #{b['number']} ({b['time']}) by {b['miner']}")
                print(f"  prev:   {b['prev_hash']}")
                print(f"  merkle: {b['merkle_root']}")
                print(f"  nonce:  {b['nonce']}")
                print(f"  hash:   {b['hash']}")
                for i, r in enumerate(b["records"]):
                    print(f"    [{i}] {r}")

        elif cmd == "6":
            blocks = load_data(path)["blocks"]
            try:
                b_num = int(input(f"Block number (0..{len(blocks) - 1}): "))
                recs = blocks[b_num]["records"]
                for i, r in enumerate(recs):
                    print(f"  [{i}] {r}")
                r_idx = int(input(f"Record index (0..{len(recs) - 1}): "))
                rec, proof, root, ok = check_record_proof(path, b_num, r_idx)
                print(f"Record: {rec}")
                print(f"Root:   {root}")
                for side, h in proof:
                    print(f"  {side}: {h}")
                print(f"Valid:  {ok}")
            except (ValueError, IndexError):
                print("Wrong block or record number.")

        elif cmd == "0":
            break
        else:
            print("Enter a number from 0 to 6.")


if __name__ == "__main__":
    main()
