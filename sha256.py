MASK = 0xFFFFFFFF


def is_prime(n):
    if n < 2:
        return False
    i = 2
    while i * i <= n:
        if n % i == 0:
            return False
        i += 1
    return True


def make_constants():
    primes = []
    x = 2
    while len(primes) < 64:
        if is_prime(x):
            primes.append(x)
        x += 1

    h0 = [int(((p ** 0.5) % 1) * (1 << 32)) & MASK for p in primes[:8]]
    k = [int(((p ** (1 / 3)) % 1) * (1 << 32)) & MASK for p in primes]
    return h0, k


H_INIT, K = make_constants()


def rotr(x, n):
    return ((x >> n) | (x << (32 - n))) & MASK


def pad(msg):
    bit_len = len(msg) * 8
    out = bytearray(msg)
    out.append(0x80)
    while len(out) % 64 != 56:
        out.append(0)
    for shift in range(56, -1, -8):
        out.append((bit_len >> shift) & 0xFF)
    return bytes(out)


def sha256(data):
    if isinstance(data, str):
        raw = data.encode("utf-8")
    elif isinstance(data, (bytes, bytearray)):
        raw = bytes(data)
    else:
        raw = str(data).encode("utf-8")

    data_padded = pad(raw)
    h0, h1, h2, h3, h4, h5, h6, h7 = H_INIT

    for pos in range(0, len(data_padded), 64):
        block = data_padded[pos : pos + 64]
        w = [0] * 64
        for i in range(16):
            j = i * 4
            w[i] = (block[j] << 24) | (block[j + 1] << 16) | (block[j + 2] << 8) | block[j + 3]

        for i in range(16, 64):
            s0 = rotr(w[i - 15], 7) ^ rotr(w[i - 15], 18) ^ (w[i - 15] >> 3)
            s1 = rotr(w[i - 2], 17) ^ rotr(w[i - 2], 19) ^ (w[i - 2] >> 10)
            w[i] = (w[i - 16] + s0 + w[i - 7] + s1) & MASK

        a, b, c, d, e, f, g, h = h0, h1, h2, h3, h4, h5, h6, h7

        for i in range(64):
            s1 = rotr(e, 6) ^ rotr(e, 11) ^ rotr(e, 25)
            ch = (e & f) ^ ((~e & MASK) & g)
            t1 = (h + s1 + ch + K[i] + w[i]) & MASK
            s0 = rotr(a, 2) ^ rotr(a, 13) ^ rotr(a, 22)
            maj = (a & b) ^ (a & c) ^ (b & c)
            t2 = (s0 + maj) & MASK

            h = g
            g = f
            f = e
            e = (d + t1) & MASK
            d = c
            c = b
            b = a
            a = (t1 + t2) & MASK

        h0 = (h0 + a) & MASK
        h1 = (h1 + b) & MASK
        h2 = (h2 + c) & MASK
        h3 = (h3 + d) & MASK
        h4 = (h4 + e) & MASK
        h5 = (h5 + f) & MASK
        h6 = (h6 + g) & MASK
        h7 = (h7 + h) & MASK

    return "".join(f"{x:08x}" for x in (h0, h1, h2, h3, h4, h5, h6, h7))


def diff_bits(hex1, hex2):
    val = int(hex1, 16) ^ int(hex2, 16)
    cnt = 0
    while val:
        cnt += val & 1
        val >>= 1
    return cnt


if __name__ == "__main__":
    print('""  ->', sha256(""))
    print('"abc" ->', sha256("abc"))

    t1 = "hello world"
    t2 = "hello worle"
    h1 = sha256(t1)
    h2 = sha256(t2)
    changed = diff_bits(h1, h2)
    print(f"\nAvalanche ({t1} vs {t2}):")
    print(" ", h1)
    print(" ", h2)
    print(f"  changed bits: {changed}/256 ({changed / 256 * 100:.1f}%)")
