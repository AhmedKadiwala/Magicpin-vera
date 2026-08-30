class VeraException(Exception):
    pass

class StaleVersionException(VeraException):
    def __init__(self, current_version: int):
        self.current_version = current_version
        super().__init__(f'Stale version context. Current version: {current_version}')

class InvalidScopeException(VeraException):
    def __init__(self, scope: str):
        self.scope = scope
        super().__init__(f'Invalid context scope: {scope}')

class InvalidPayloadException(VeraException):
    def __init__(self, details: str):
        self.details = details
        super().__init__(f'Invalid payload: {details}')
