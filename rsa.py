import random


def mod_pow(base, exp, mod):
    if mod == 1:
        return 0
    result = 1
    base = base % mod
    while exp > 0:
        if exp & 1:
            result = (result * base) % mod
        exp >>= 1
        base = (base * base) % mod
    return result


def gcd(a, b):
    a = abs(a)
    b = abs(b)
    while b != 0:
        a, b = b, a % b
    return a


def egcd(a, b):
    old_r, r = a, b
    old_s, s = 1, 0
    old_t, t = 0, 1
    while r != 0:
        q = old_r // r
        old_r, r = r, old_r - q * r
        old_s, s = s, old_s - q * s
        old_t, t = t, old_t - q * t
    return old_r, old_s, old_t


def mod_inverse(e, phi):
    g, x, _ = egcd(e, phi)
    if g != 1:
        raise ValueError("modular inverse does not exist")
    return x % phi


def is_probable_prime(n, rounds=20):
    if n < 2:
        return False
    small_primes = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)
    for p in small_primes:
        if n == p:
            return True
        if n % p == 0:
            return False

    d = n - 1
    r = 0
    while (d & 1) == 0:
        d >>= 1
        r += 1

    for _ in range(rounds):
        a = random.randrange(2, n - 1)
        x = mod_pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        passed = False
        for _ in range(r - 1):
            x = mod_pow(x, 2, n)
            if x == n - 1:
                passed = True
                break
        if not passed:
            return False
    return True


def generate_prime(bits):
    if bits < 2:
        raise ValueError("bits must be >= 2")
    while True:
        cand = random.getrandbits(bits)
        cand |= (1 << (bits - 1)) | 1
        if is_probable_prime(cand):
            return cand


def generate_keys(bits=512):
    half = bits // 2
    while True:
        p = generate_prime(half + 1)
        q = generate_prime(bits - half)
        if p == q:
            continue
        n = p * q
        if n.bit_length() < bits:
            continue
        phi = (p - 1) * (q - 1)
        e = 65537
        if e >= phi or gcd(e, phi) != 1:
            e = 3
            while e < phi and gcd(e, phi) != 1:
                e += 2
        d = mod_inverse(e, phi)
        return (e, n), (d, n)


def encrypt_int(m, public_key):
    e, n = public_key
    if m < 0 or m >= n:
        raise ValueError("message integer out of range")
    return mod_pow(m, e, n)


def decrypt_int(c, private_key):
    d, n = private_key
    if c < 0 or c >= n:
        raise ValueError("ciphertext integer out of range")
    return mod_pow(c, d, n)


def encrypt(message, public_key):
    e, n = public_key
    raw = message.encode("utf-8") if isinstance(message, str) else bytes(message)
    max_chunk = (n.bit_length() - 1) // 8 - 1
    if max_chunk < 1:
        raise ValueError("key is too small for byte encryption")

    if len(raw) == 0:
        return [encrypt_int(1, public_key)]

    blocks = []
    for i in range(0, len(raw), max_chunk):
        chunk = b"\x01" + raw[i : i + max_chunk]
        m = int.from_bytes(chunk, "big")
        blocks.append(encrypt_int(m, public_key))
    return blocks


def decrypt(ciphertext, private_key):
    out = bytearray()
    for c in ciphertext:
        m = decrypt_int(c, private_key)
        byte_len = max(1, (m.bit_length() + 7) // 8)
        chunk = m.to_bytes(byte_len, "big")
        if not chunk or chunk[0] != 1:
            raise ValueError("decryption failed (wrong key or corrupted data)")
        out.extend(chunk[1:])
    return out.decode("utf-8")


def pub_to_str(public_key):
    e, n = public_key
    return f"{e:x}:{n:x}"


def str_to_pub(addr):
    parts = addr.split(":")
    if len(parts) != 2:
        raise ValueError("invalid public key address")
    return int(parts[0], 16), int(parts[1], 16)


if __name__ == "__main__":
    p, q = 61, 53
    n = p * q
    phi = (p - 1) * (q - 1)
    e = 17
    d = mod_inverse(e, phi)
    c = encrypt_int(65, (e, n))
    m = decrypt_int(c, (d, n))
    print(f"Small RSA check: n={n}, e={e}, d={d}, enc(65)={c}, dec({c})={m}")

    pub, priv = generate_keys(512)
    text = "Hello Proof of Stake blockchain! Testing multi-block RSA encryption."
    enc = encrypt(text, pub)
    dec = decrypt(enc, priv)
    print(f"512-bit key modulus bits: {pub[1].bit_length()}")
    print(f"Round-trip match: {dec == text}")
