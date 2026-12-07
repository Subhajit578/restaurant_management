class NotFoundError(Exception):
    """Something the request asked for doesn't exist (-> HTTP 404)."""


class InvalidRequestError(Exception):
    """The request breaks a business rule (-> HTTP 400)."""