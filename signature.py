from sha256 import sha256
from rsa import mod_pow, generate_keys


def sign(message, private_key):
    d, n = private_key
    h = int(sha256(message), 16)
    if h >= n:
        h = h % n
    sig = mod_pow(h, d, n)
    return format(sig, "x")


def verify(message, signature, public_key):
    e, n = public_key
    if not isinstance(signature, str) or not signature:
        return False
    try:
        sig_int = int(signature, 16)
    except ValueError:
        return False
    if sig_int < 0 or sig_int >= n:
        return False

    h = int(sha256(message), 16)
    if h >= n:
        h = h % n
    recovered = mod_pow(sig_int, e, n)
    return recovered == h


if __name__ == "__main__":
    pub1, priv1 = generate_keys(512)
    pub2, _ = generate_keys(512)

    msg = "Alice sends 30 coins to Bob"
    sig = sign(msg, priv1)

    print("1. Valid signature:  ", verify(msg, sig, pub1))
    print("2. Changed message:  ", verify(msg + "!", sig, pub1))
    print("3. Wrong public key: ", verify(msg, sig, pub2))
