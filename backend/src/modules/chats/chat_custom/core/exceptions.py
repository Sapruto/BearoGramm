class ChatCustomError(Exception):
    pass


class HasNotAccessToAction(ChatCustomError):
    def __init__(self):
        super().__init__("Has not access to action.")
