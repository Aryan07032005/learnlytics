class ApiError(Exception):
    """Raise anywhere to send a clean JSON error to the browser."""

    def __init__(self, message, status=400):
        super().__init__(message)
        self.message, self.status = message, status
