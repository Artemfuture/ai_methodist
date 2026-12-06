"""Create local credentials once. Existing .env is never overwritten."""

import secrets
from pathlib import Path


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    db_password = secrets.token_urlsafe(32)
    content = (root / ".env.example").read_text(encoding="utf-8")
    content = content.replace(
        "CHANGE_ME_GENERATE_AT_LEAST_32_RANDOM_CHARACTERS", secrets.token_urlsafe(48)
    ).replace("CHANGE_ME_GENERATE_RANDOM_PASSWORD", secrets.token_urlsafe(24))
    content = content.replace("CHANGE_ME", db_password)
    try:
        with (root / ".env").open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(content)
        (root / ".env").chmod(0o600)
    except FileExistsError:
        print(".env already exists; no changes made.")
        return
    print("Created private .env with random credentials. Keep this file local.")


if __name__ == "__main__":
    main()
