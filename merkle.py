from sha256 import sha256


def merkle_root(records):
    if not records:
        return sha256("")

    hashes = [sha256(r) for r in records]

    while len(hashes) > 1:
        if len(hashes) % 2 == 1:
            hashes.append(hashes[-1])

        next_lvl = []
        for i in range(0, len(hashes), 2):
            next_lvl.append(sha256(hashes[i] + hashes[i + 1]))
        hashes = next_lvl

    return hashes[0]


def merkle_proof(records, idx):
    if idx < 0 or idx >= len(records):
        raise IndexError("bad record index")

    hashes = [sha256(r) for r in records]
    proof = []
    pos = idx

    while len(hashes) > 1:
        if len(hashes) % 2 == 1:
            hashes.append(hashes[-1])

        if pos % 2 == 0:
            proof.append(("right", hashes[pos + 1]))
        else:
            proof.append(("left", hashes[pos - 1]))

        next_lvl = []
        for i in range(0, len(hashes), 2):
            next_lvl.append(sha256(hashes[i] + hashes[i + 1]))
        hashes = next_lvl
        pos //= 2

    return proof


def verify_proof(record, proof, expected_root):
    cur = sha256(record)
    for side, sibling in proof:
        if side == "left":
            cur = sha256(sibling + cur)
        else:
            cur = sha256(cur + sibling)
    return cur == expected_root
