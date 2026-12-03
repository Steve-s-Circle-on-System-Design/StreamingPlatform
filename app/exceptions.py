class UnsupportedDatabaseProviderError(Exception):
    def __init__(self, provider: str):
        self.provider = provider

        super().__init__(f"Database provider '{provider}' is not supported")


class NoDatabaseModeError(Exception):
    def __init__(self):

        super().__init__("Database mode must be inserted")
