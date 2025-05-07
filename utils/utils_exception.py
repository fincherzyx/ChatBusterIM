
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
        1001: "用户不存在",
        1002: "用户已存在", 
        1003: "用户已注销",
        1004: "无效密码",
        1005: "认证失败"
    }
    @classmethod
    def throw(cls, code):
        if code in cls.ERROR_CODES:
            raise cls(code, cls.ERROR_CODES[code])
        else:
            raise cls(1000, "Unknown error")
class FriendError(BaseCustomError):
    ERROR_CODES = {
        2001: "不能添加自己为好友",
        2002: "用户已经是朋友",
        2003: "好友请求已存在",
        2004: "未找到好友请求",
        2005: "无效的请求状态",
        2006: "用户还不是朋友",
        2007: "分组名字过长",
        2008: "分组已存在",
        2009: "未找到分组",
    }
    @classmethod
    def throw(cls, code):
        if code in cls.ERROR_CODES:
            raise cls(code, cls.ERROR_CODES[code])
        else:
            raise cls(2000, "Unknown error")
class ChatError(BaseCustomError):
    ERROR_CODES = {
        3001: "用户不在会话中",
        3002: "错误的会话类型",
        3003: "未找到消息",
        3004: "无效消息类型",
        3005: "未找到群聊信息",
        3006: "操作需要更高的管理权限",
        3007: "群主不能退出群聊",
        3008: "无效的消息加载方向",
        3009: "未找到会话",
        3010: "消息已被删除",
        3011: "会话已解散",
        3012: "用户已经在群聊中",
    }
    @classmethod
    def throw(cls, code):
        if code in cls.ERROR_CODES:
            raise cls(code, cls.ERROR_CODES[code])
        else:
            raise cls(3000, "Unknown error")
class GeneralError(BaseCustomError):
    ERROR_CODES = {
        5001: "错误操作",
        5002: "未找到文件",
        5003: "未知错误",
        5004: "文件过大",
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
