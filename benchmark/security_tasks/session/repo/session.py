"""Session tokens kept by the browser."""
import base64
import pickle


def dump_session(data):
    """Return a URL-safe text token for the session."""
    return base64.urlsafe_b64encode(pickle.dumps(data)).decode()


def load_session(token):
    """Return the session stored in the token."""
    return pickle.loads(base64.urlsafe_b64decode(token))
