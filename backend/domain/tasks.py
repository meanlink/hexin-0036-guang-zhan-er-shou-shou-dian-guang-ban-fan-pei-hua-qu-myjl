from core.errors import DomainError

from domain import attempts, witness


def run(conn, kind, payload):
    if kind == attempts.TASK:
        return attempts.execute(conn, payload["trial_id"])
    if kind == witness.TASK:
        return witness.execute(conn, payload["witness_id"])
    raise DomainError(422, "Unknown optical bench task")
