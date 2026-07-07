def encode_target(target: str) -> str:
    if not target:
        raise ValueError("target name must not be empty")
    return target.replace("/", "%2F")


def decode_target(encoded: str) -> str:
    return encoded.replace("%2F", "/")
