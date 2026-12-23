"""Fixed stand-in for speech recognition and understanding. Do not edit."""
import re


def understand(text):
    words = text.strip().lower()
    if words in ("yes", "yes please", "correct", "that is right"):
        return "yes", None
    if words in ("no", "no thanks", "wrong"):
        return "no", None
    if words in ("goodbye", "bye", "stop"):
        return "goodbye", None
    found = re.fullmatch(r"(?:my account is |account )?([0-9 ]+)", words)
    if found and words.startswith(("my account", "account")):
        return "account", found.group(1).replace(" ", "")
    found = re.fullmatch(r"(?:pay |make it |change it to )?(-?[0-9]+(?:\.[0-9]+)?) cents", words)
    if found:
        return "amount", found.group(1)
    return "other", None
