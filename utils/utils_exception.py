
# class UserError(Exception):
#     def __init__(self, code, message):
#         self.code = code
#         self.message = message
#         super().__init__(message)

class BaseCustomError(Exception):
    def __init__(self, code, message):
        self.code = code
        self.message = message
        super().__init__(message)

class UserError(BaseCustomError):
    ERROR_CODES = {
        1001: "User does not exist",
        1002: "User already exists", 
        1003: "Invalid username",
        1004: "Invalid password",
        1005: "Authentication failed"
    }
    @classmethod
    def throw(cls, code):
        if code in cls.ERROR_CODES:
            raise cls(code, cls.ERROR_CODES[code])
        else:
            raise cls(1000, "Unknown error")
class FriendError(BaseCustomError):
    ERROR_CODES = {
        2001: "Cannot add yourself as friend",
        2002: "Users are already friends",
        2003: "Friend request already exists",
        2004: "Friend request not found",
        2005: "Invalid request status",
        2006: "Users are not friends",
        2007: "Tag length not valid",
        2008: "Tag already exists",
        2009: "Tag not found",
    }
    @classmethod
    def throw(cls, code):
        if code in cls.ERROR_CODES:
            raise cls(code, cls.ERROR_CODES[code])
        else:
            raise cls(2000, "Unknown error")
class ChatError(BaseCustomError):
    ERROR_CODES = {
        3001: "User not in chat",
        3002: "Invalid chat type",
        3003: "Message not found",
        3004: "Invalid message type",
        3005: "Group info not found",
        3006: "Operation need higer admin level",
        3007: "Owner cannot quit group",
        3008: "Invalid operation direction",
        3009: "Chat not found",
        3010: "Message not available",
        3011: "Chat dismissed",
        3012: "User already in chat",
    }
    @classmethod
    def throw(cls, code):
        if code in cls.ERROR_CODES:
            raise cls(code, cls.ERROR_CODES[code])
        else:
            raise cls(3000, "Unknown error")
class GeneralError(BaseCustomError):
    ERROR_CODES = {
        5001: "Wrong Option",
        5002: "File not found",
        5003: "Unknown Error",
        5004: "File too large",
    }
    @classmethod
    def throw(cls, code):
        if code in cls.ERROR_CODES:
            raise cls(code, cls.ERROR_CODES[code])
        else:
            raise cls(5000, "Unknown error")
    # class WebSocketError(Exception):
    #     ERROR_CODES = {
    #         4001: "Invalid authentication in WebSocket",
    #         4002: "Connection error",
    #         4003: "Invalid message format",
    #         4004: "Invalid action type",
    #         4005: "WebSocket connection closed",
    #         4006: "Message delivery failed",
    #         4007: "Invalid WebSocket handshake",
    #         4008: "WebSocket timeout"
    #     }
    #     @classmethod
    #     def throw(cls, code):
    #         if code in cls.ERROR_CODES:
    #             raise cls(code, cls.ERROR_CODES[code])
    #         else:
    #             raise cls(4000, "Unknown error")
