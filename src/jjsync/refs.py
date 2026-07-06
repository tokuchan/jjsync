def encode_target(target: str) -> str:
    return target.replace("/", "%2F")


def decode_target(encoded: str) -> str:
    return encoded.replace("%2F", "/")
