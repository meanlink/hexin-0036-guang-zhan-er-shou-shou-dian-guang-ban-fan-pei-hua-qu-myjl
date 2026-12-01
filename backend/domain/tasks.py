from core.errors import DomainError

from domain import attempts


def run(conn, kind, payload):
    if kind != attempts.TASK:
        raise DomainError(422, "Unknown optical bench task")
    return attempts.execute(conn, payload["trial_id"])
