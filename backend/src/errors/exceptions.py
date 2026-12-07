"""Application errors contain stable codes, without HTTP dependencies."""


class ApplicationError(Exception):
    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)
