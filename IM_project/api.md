# API 文档 
<!-- 注释的是后端还需优化的不影响使用的问题 -->
## Base URL
`/api`

## 认证
请在请求头中加入如下内容
```
Authorization: Bearer <jwt_token>
```

## User模块API

### 1. 用户认证

#### Register
```
POST /register
```
**Request Body:**
```json
{
    "username": "string",
    "password": "string",
    "email": "string",
    "avatar": "file (optional, max 10KB)" //？
}
```
**Response:**
```json
{
    "code": 0,
    "info": "Succeed",
    "data": {
        "token": "jwt_token_string"
    }
}
```

#### Login
```
POST /login
```
**Request Body:**
```json
{
    "username": "string",
    "password": "string"
}
```
**Response:** 
```json
{
    "code": 0,
    "info": "Succeed",
    "data": {
        "token": "jwt_token_string"
    }
}
```


### 2. 用户信息

#### 检索(老版本，必须精确)
```
POST /info
```
**Request Body:**
```json
{
    "username": "string"
}
```
**Response:**
*这里及以下的avatar字段都指向头像图片的url*
```json
{
    "code": 0,
    "info": "Succeed",
    "data": {
         "User": 
            {
                "id": "integer",
                "username": "string",
                "createdAt": "string",
                "email": "string",
                "avatar": "string",
            }
    }
}
```

#### 更新用户信息
```
POST /account
```
**Request Body:**
*目前要求各字段都存在* 
```json
{
    "username": "string", //可能需要修改为允许字段不存在
    "newpassword": "string",
    "email": "string"
}
```
**Response:**
*请不要忘记重新拿取jwt_token!*
```json
{
    "code": 0,
    "info": "Succeed",
    "data": {
        "token": "jwt_token_string" 
    }
}
```

#### 检索（新版本，支持模糊检索）
```
POST /search
```
**Request Body:**
```json
{
    "username": "string"  
}
```
**Response:**
```json
{
    "code": 0,
    "info": "Succeed",
    "data": {
        "User": [
            {
                "id": "integer",
                "username": "string",
                "createdAt": "string",
                "email": "string",
                "avatar": "string",
            }
        ]
    }
}
```

### 3. Friend管理

#### Get Friend List
```
POST /friend/list
```
**Response:**
```json
{
    "code": 0,
    "info": "Succeed",
    "data": {
        "friendlist": [
            {
                "id": "integer",
                "username": "string",
                "createdAt": "string",
                "email": "string",
                "avatar": "string",
            }
        ]
    }
}
```

#### Delete Friend
```
POST /friend/delete
```
**Request Body:**
```json
{
    "username": "string"
}
```
**Response:**
```json
{
    "code": 0,
    "info": "Succeed",
    "data": "None"
}
```

### 4. Tag Management

#### Set Tag
```
POST /tag/set
```
**Request Body:**
```json
{
    "tag": "string",
    "users": ["string"],
    "action": "create|update" //注意，如果是创建就填create，否则就update，无论何种情况都应该传入tag中的所有用户，而不是一个一个添加
}
```
**Response:**
```json
{
    "code": 0,
    "info": "Succeed",
    "data": "None"
}
```

#### Get Tags
```
POST /tag/get
```
**Response:**
```json
{
    "code": 0,
    "info": "Succeed",
    "data": {
        "tag_name": [
             {
                "id": "integer",
                "username": "string",
                "createdAt": "string",
                "email": "string",
                "avatar": "string",
            }
            //......
        ]
        //......
    }
}
```

## Chat模块管理

### 1.消息操作

#### 消息删除（只有自己看不到）
```
POST /msg/delete
```
**Request Body:**
```json
{
    "message_id": "string"
}
```
**Response:**
```json
{
    "code": 0,
    "info": "Succeed",
    "data": "None"
}
```

#### 筛选消息
```
POST /msg/select
```
**Request Body:**
```json
{
    "chat_id": "string",
    "time_start": "float (optional)",
    "time_end": "float (optional)",
    "sender": "string (optional)"
}
```
**Response:**
```json
{
    "code": 0,
    "info": "Succeed",
    "data":
    [
        {
            "id": "string",
            "sender": "string",
            "chat": "string",
            "content": "string",
            "file": "string",
            "msg_type": "string",
            "created_time": "string",
            "reply_to": "string",
        },
        //......
    ]
}
```
#### 加载消息
```
POST /chat/load
```
**Request Body:**
```json
{
    "chat_id": "string",
    "direction": "string(upwards|downwards|both)",
    "time": "string"
}
```
**Response:**
```json
{
    "code": 0,
    "info": "Succeed",
    "data":
    [
        {
            "id": "string",
            "sender": "string",
            "chat": "string",
            "content": "string",
            "file": "string",
            "msg_type": "string",
            "created_time": "string",
            "reply_to": "string",
        },
        //......
    ]
}
```
### 2. Chat设置

#### 设置聊天信息
```
POST /chat/set
```
**Request Body:**
```json
{
    "chat_id": "string",
    "mute": "boolean (optional)",
    "pinned": "boolean (optional)",
    "nickname": "string (optional)"
}
```
**Response:**
```json
{
    "code": 0,
    "info": "Succeed",
    "data": "None"
}
```

#### 获取Chat信息
*注意一般信息都通过/chat/info获得，只有群聊特殊信息通过/group/info获得*
```
POST /chat/info
```
**Request Body:**
```json
{
    "chat_id": "string"
}
```
**Response:**
```json
{ 
    "code": 0,
    "info": "Succeed",
    "data":
        {
            "chat_id": "string",
            "name": "string",
            "nickname": "string",
            "joined_at": "string",
            "is_admin": "integer",
            "pinned": "bool",
            "mute": "bool",
            "dismissed": "bool",
        }
}
```
### 3. Group操作

#### 创建群聊
```
POST /group/create
```
**Request Body:**
```json
{
    "name": "string",
    "userlist": ["string"]
}
```
**Response:**
```json
{
    "code":0,
    "info": "success",
    "data": {
        "chat_id":"string"
        }
}
```
#### 获取群聊信息
```
POST /group/info
```
**Request Body:**
```json
{
    "chat_id":"string",
}
```
**Response:**
```json
{
    "code":0,
    "info": "success",
    "data": {
        "participants":[
            {
                "id": "integer",
                "username": "string",
                "createdAt": "string",
                "email": "string",
                "avatar": "string",
            }
            //......
        ],
        "dismissed": "boolean",
        "notices":[   //群公告列表
            {
            "id": "string",
            "sender": "string",
            "chat": "string",
            "content": "string",
            "file": "string",
            "msg_type": "string",
            "created_time": "string",
            "reply_to": "string",
            },
            //......
        ]
        }
}
```


#### 群主交接
```
POST /group/handover
```
**Request Body:**
```json
{
    "chat_id": "string",
    "new_ownername": "string"
}
```

#### 退出群聊
```
POST /group/quit
```
**Request Body:**
```json
{
    "chat_id": "string"
}
```

#### 设置群管理员
```
POST /group/admin
```
**Request Body:**
```json
{
    "chat_id": "string",
    "admin": "string",
    "action": "string(add|remove)" 
}
```

#### 踢出群成员
```
POST /group/remove
```
**Request Body:**
```json
{
    "chat_id": "string",
    "user_to_remove": "string"
}
```

#### 解散群聊
```
POST /group/dismiss
```
**Request Body:**
```json
{
    "chat_id": "string"
}
```

### 4. File Operations

#### Upload File
```
POST /upload
```
**Request Body:**
```
Multipart form data with 'file' field
```
**Response:**
```json
{
    "code":0,
    "info":"success",
    "data": {
        "url": "string"
    }
}
```

## 错误响应
所有错误响应都应该是以下格式：
```json
{
    "code": "integer",
    "info": "string"
}
```

### Error Codes
- 1xxx: User related errors
- 2xxx: Friend related errors
- 3xxx: Chat related errors
- 5xxx: System related errors

1001: "User does not exist",
1002: "User already exists", 
1003: "Invalid username",
1004: "Invalid password",
1005: "Authentication failed"

2001: "Cannot add yourself as friend",
2002: "Users are already friends",
2003: "Friend request already exists",
2004: "Friend request not found",
2005: "Invalid request status",
2006: "Users are not friends",
2007: "Tag length not valid",
2008: "Tag already exists",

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

5001: "Wrong Option",
5002: "File not found",
5003: "Unknown Error"

zhuyuxia24: 请根据我目前的http错误种类，帮我整理一下各类错误，并统一编写错误码（code)（自定义）和错误信息

GitHub Copilot: Enable Claude 3.5 Sonnet for all clients
Enable access to the latest Claude 3.5 Sonnet model from Anthropic. [Learn more about how GitHub Copilot serves Claude 3.5 Sonnet](https://docs.github.com/copilot/using-github-copilot/using-claude-sonnet-in-github-copilot).

zhuyuxia24: @GitHubCopilot Enable: "Enable Claude 3.5 Sonnet for all clients"

GitHub Copilot: Based on your code, I'll help organize the error types and suggest a standardized error code system. Here's a suggested structure:

### User Related Errors (1xxx)
```python
class UserError(Exception):
    ERROR_CODES = {
        1001: "User does not exist",
        1002: "User already exists", 
        1003: "Invalid username",
        1004: "Invalid password",
        1005: "Authentication failed"
    }

```

### Friend Related Errors (2xxx)
```python
class FriendRequestError(Exception):
    ERROR_CODES = {
        2001: "Cannot add yourself as friend",
        2002: "Users are already friends",
        2003: "Friend request already exists",
        2004: "Friend request not found",
        2005: "Invalid request status",
        2006: "Users are not friends"
    }
```

### Chat Related Errors (3xxx)
```python
class ChatError(Exception):
    ERROR_CODES = {
        3001: "User not in chat",
        3002: "Invalid chat type",
        3003: "Message not found",
        3004: "Invalid message type",
        3005: "Group info not found",
        3006: "Not group owner",
        3007: "Owner cannot quit group",
        3008: "Invalid operation direction"
    }
```

### Implementation Example
```python
# Usage example:
def raise_error(code):
    if code in UserError.ERROR_CODES:
        raise UserError(code, UserError.ERROR_CODES[code])
    elif code in FriendRequestError.ERROR_CODES:
        raise FriendRequestError(code, FriendRequestError.ERROR_CODES[code])
    elif code in ChatError.ERROR_CODES:
        raise ChatError(code, ChatError.ERROR_CODES[code])
```

This structure:
1. Groups errors by domain (User, Friend, Chat)
2. Uses meaningful 4-digit codes (1xxx for user, 2xxx for friend, 3xxx for chat)
3. Provides clear error messages
4. Makes error handling consistent throughout the application

You can implement these error classes in your utils_exception.py file and use them across your application for consistent error handling.

zhuyuxia24: 这些错误设计非常好。你应该能看到我的代码中还有一些4开头的适用于ws的错误码，也帮我设计一下。如果必要的话，也可以不局限于ws

GitHub Copilot: 基于您的代码和测试用例，我会帮您完整地组织错误码系统，包括WebSocket相关的错误。以下是完整的错误码体系：

### 1. User Related Errors (1xxx)
```python
class UserError(Exception):
    ERROR_CODES = {
        1001: "User does not exist",
        1002: "Invalid anonymous user operation", 
        1003: "Cannot operate on anonymous user",
        1004: "Invalid password format",
        1005: "Authentication failed/Invalid token"
    }
```

### 2. Friend Related Errors (2xxx)
```python
class FriendError(Exception):
    ERROR_CODES = {
        2001: "Cannot add yourself as friend",
        2002: "Users are already friends",
        2003: "Friend request already exists",
        2004: "Friend request not found",
        2005: "Invalid request status",
        2006: "Users are not friends"
    }
```

### 3. Chat Related Errors (3xxx)
```python
class ChatError(Exception):
    ERROR_CODES = {
        3001: "User not in chat",
        3002: "Invalid chat type",
        3003: "Message not found",
        3004: "Invalid message type",
        3005: "Group info not found",
        3006: "Not group owner",
        3007: "Owner cannot quit group",
        3008: "Invalid operation direction"
    }
```

### 4. WebSocket Related Errors (4xxx)
```python
class WebSocketError(Exception):
    ERROR_CODES = {
        4001: "Invalid authentication in WebSocket",
        4002: "Connection error",
        4003: "Invalid message format",
        4004: "Invalid action type",
        4005: "WebSocket connection closed",
        4006: "Message delivery failed",
        4007: "Invalid WebSocket handshake",
        4008: "WebSocket timeout"
    }
```

### 5. General System Errors (5xxx)
```python
class SystemError(Exception):
    ERROR_CODES = {
        5001: "Database operation failed",
        5002: "File operation failed",
        5003: "Network error",
        5004: "Server internal error",
        5005: "Rate limit exceeded",
        5006: "Service unavailable"
    }
```

### Implementation Example
```python
def create_error_response(code, message=None):
    """
    Create a standardized error response
    """
    if code in UserError.ERROR_CODES:
        error_message = message or UserError.ERROR_CODES[code]
        error_type = "UserError"
    elif code in FriendError.ERROR_CODES:
        error_message = message or FriendError.ERROR_CODES[code]
        error_type = "FriendError"
    elif code in ChatError.ERROR_CODES:
        error_message = message or ChatError.ERROR_CODES[code]
        error_type = "ChatError"
    elif code in WebSocketError.ERROR_CODES:
        error_message = message or WebSocketError.ERROR_CODES[code]
        error_type = "WebSocketError"
    elif code in SystemError.ERROR_CODES:
        error_message = message or SystemError.ERROR_CODES[code]
        error_type = "SystemError"
    else:
        error_message = "Unknown error"
        error_type = "UnknownError"

    return {
        "status": "error",
        "error": {
            "code": code,
            "type": error_type,
            "message": error_message
        }
    }
```

这个错误码系统的特点：

1. **分层结构**：
   - 1xxx: 用户相关
   - 2xxx: 好友相关
   - 3xxx: 聊天相关
   - 4xxx: WebSocket相关
   - 5xxx: 系统相关

2. **错误码设计原则**：
   - 每类错误都有明确的前缀
   - 错误信息具有描述性
   - 保持一致性和可扩展性

3. **使用方便**：
   - 提供统一的错误响应格式
   - 支持自定义错误信息
   - 易于在WebSocket和HTTP响应中使用

4. **可维护性**：
   - 集中管理所有错误码
   - 易于添加新的错误类型
   - 便于文档记录和维护

您可以将这个错误码系统集成到您现有的代码中，它将帮助您更好地管理和处理各种错误情况。

zhuyuxia24: 请根据user.url.py和chat.url.py中的url，结合user.views.py和chat.views.py，帮我写一份http方法的api文档

GitHub Copilot: I'll help you create a comprehensive API documentation combining both user and chat endpoints. Since I can only see the views.py file, I'll document what I can see and provide a template structure for the chat endpoints.

# API Documentation

## Authorization
Most endpoints require JWT authentication. Include the token in request headers:
```
Authorization: Bearer <jwt_token>
```

## User Management APIs

### 1. Register User
```
POST /api/register/
```

**Request Body:**
```json
{
    "username": "string",
    "password": "string",
    "email": "string"
}
```
**Optional:**
- `avatar`: File upload (max size: 10KB)

**Response:**
```json
{
    "success": true,
    "data": {
        "token": "jwt_token_string"
    }
}
```

### 2. Login
```
POST /api/login/
```

**Request Body:**
```json
{
    "username": "string",
    "password": "string"
}
```

**Response:**
```json
{
    "success": true,
    "data": {
        "token": "jwt_token_string"
    }
}
```

### 3. Logout
```
POST /api/logout/
```

**Response:**
```json
{
    "success": true
}
```

### 4. Get User Info
```
POST /api/info/
```

**Request Body:**
```json
{
    "username": "string"
}
```

**Response:**
```json
{
    "success": true,
    "data": {
        "User": {
            "id": "integer",
            "name": "string",
            "email": "string",
            "avatar": "string"
        }
    }
}
```

### 5. Search Users
```
POST /api/search/
```

**Request Body:**
```json
{
    "username": "string"
}
```

**Response:**
```json
{
    "success": true,
    "data": {
        "User": [
            {
                "id": "integer",
                "name": "string",
                "email": "string",
                "avatar": "string"
            }
        ]
    }
}
```

### 6. Update Account
```
POST /api/account/
```

**Request Body:**
```json
{
    "username": "string",
    "newpassword": "string",
    "email": "string"
}
```

**Response:**
```json
{
    "success": true,
    "data": {
        "token": "jwt_token_string"
    }
}
```

### 7. Friend Management

#### Get Friend List
```
POST /api/friendlist/
```

**Response:**
```json
{
    "success": true,
    "data": {
        "friendlist": [
            {
                "id": "integer",
                "name": "string",
                "email": "string",
                "avatar": "string"
            }
        ]
    }
}
```

#### Delete Friend
```
POST /api/delete_friend/
```

**Request Body:**
```json
{
    "username": "string"
}
```

### 8. Tag Management

#### Initialize/Update Tag
```
POST /api/init_tag/
```

**Request Body:**
```json
{
    "tag": "string",
    "users": ["string"],
    "action": "create|update"
}
```

#### Get Tags
```
POST /api/get_tag/
```

**Response:**
```json
{
    "success": true,
    "data": {
        "tag_name": [
            {
                "id": "integer",
                "name": "string",
                "email": "string",
                "avatar": "string"
            }
        ]
    }
}
```

## Error Responses

All endpoints may return error responses in the following format:

```json
{
    "success": false,
    "code": "integer",
    "message": "string"
}
```

Common error codes:
- 1xxx: User related errors
- 2xxx: Friend related errors
- 3xxx: Chat related errors
- 4xxx: WebSocket related errors
- 5xxx: System related errors

For the Chat APIs documentation, please provide the chat.urls.py and chat.views.py files so I can add those endpoints as well.

zhuyuxia24: 现在请完整列一份

GitHub Copilot: # IM Backend API Documentation

## Base URL
`/api`

## Authentication
Most endpoints require JWT authentication. Include the token in request headers:
```
Authorization: Bearer <jwt_token>
```

## User Management APIs

### 1. User Authentication

#### Register
```
POST /register
```
**Request Body:**
```json
{
    "username": "string",
    "password": "string",
    "email": "string",
    "avatar": "file (optional, max 10KB)"
}
```
**Response:**
```json
{
    "success": true,
    "data": {
        "token": "jwt_token_string"
    }
}
```

#### Login
```
POST /login
```
**Request Body:**
```json
{
    "username": "string",
    "password": "string"
}
```
**Response:** Same as Register

#### Password Verification
```
POST /verify
```
**Request Body:**
```json
{
    "password": "string"
}
```
**Response:**
```json
{
    "success": true,
    "data": {
        "isVerified": true
    }
}
```

### 2. User Information

#### Get User Info
```
POST /info
```
**Request Body:**
```json
{
    "username": "string"
}
```
**Response:**
```json
{
    "success": true,
    "data": {
        "User": {
            "id": "integer",
            "name": "string",
            "email": "string",
            "avatar": "string"
        }
    }
}
```

#### Update Account
```
POST /account
```
**Request Body:**
```json
{
    "username": "string",
    "newpassword": "string",
    "email": "string"
}
```
**Response:**
```json
{
    "success": true,
    "data": {
        "token": "jwt_token_string"
    }
}
```

#### Search Users
```
POST /search
```
**Request Body:**
```json
{
    "username": "string"
}
```
**Response:**
```json
{
    "success": true,
    "data": {
        "User": [
            {
                "id": "integer",
                "name": "string",
                "email": "string",
                "avatar": "string"
            }
        ]
    }
}
```

### 3. Friend Management

#### Get Friend List
```
POST /friend/list
```
**Response:**
```json
{
    "success": true,
    "data": {
        "friendlist": [
            {
                "id": "integer",
                "name": "string",
                "email": "string",
                "avatar": "string"
            }
        ]
    }
}
```

#### Delete Friend
```
POST /friend/delete
```
**Request Body:**
```json
{
    "username": "string"
}
```

### 4. Tag Management

#### Set Tag
```
POST /tag/set
```
**Request Body:**
```json
{
    "tag": "string",
    "users": ["string"],
    "action": "create|update"
}
```

#### Get Tags
```
POST /tag/get
```
**Response:**
```json
{
    "success": true,
    "data": {
        "tag_name": [
            {
                "id": "integer",
                "name": "string",
                "email": "string",
                "avatar": "string"
            }
        ]
    }
}
```

## Chat Management APIs

### 1. Message Operations

#### Delete Message
```
POST /msg/delete
```
**Request Body:**
```json
{
    "message_id": "string"
}
```

#### Select Messages
```
POST /msg/select
```
**Request Body:**
```json
{
    "chat_id": "string",
    "time_start": "float (optional)",
    "time_end": "float (optional)",
    "sender": "string (optional)"
}
```

#### Load Messages
```
POST /chat/load
```
**Request Body:**
```json
{
    "chat_id": "string",
    "direction": "string",
    "time": "float"
}
```

### 2. Chat Settings

#### Set Chat Properties
```
POST /chat/set
```
**Request Body:**
```json
{
    "chat_id": "string",
    "mute": "boolean (optional)",
    "pinned": "boolean (optional)",
    "nickname": "string (optional)"
}
```

#### Get Chat Info
```
POST /chat/info
```
**Request Body:**
```json
{
    "chat_id": "string"
}
```

### 3. Group Operations

#### Create Group
```
POST /group/create
```
**Request Body:**
```json
{
    "name": "string",
    "userlist": ["string"]
}
```

#### Get Group Info
```
POST /group/info
```
**Request Body:**
```json
{
    "chat_id": "string"
}
```

#### Group Owner Handover
```
POST /group/handover
```
**Request Body:**
```json
{
    "chat_id": "string",
    "new_ownername": "string"
}
```

#### Quit Group
```
POST /group/quit
```
**Request Body:**
```json
{
    "chat_id": "string"
}
```

#### Set Group Admin
```
POST /group/admin
```
**Request Body:**
```json
{
    "chat_id": "string",
    "admin": "string",
    "action": "string"
}
```

#### Remove Group Participant
```
POST /group/remove
```
**Request Body:**
```json
{
    "chat_id": "string",
    "user_to_remove": "string"
}
```

#### Dismiss Group
```
POST /group/dismiss
```
**Request Body:**
```json
{
    "chat_id": "string"
}
```

### 4. File Operations

#### Upload File
```
POST /upload
```
**Request Body:**
```
Multipart form data with 'file' field
```
**Response:**
```json
{
    "success": true,
    "data": {
        "url": "string"
    }
}
```

## Error Responses
All endpoints may return error responses in the following format:
```json
{
    "success": false,
    "code": "integer",
    "message": "string"
}
```

### Error Codes
- 1xxx: User related errors
- 2xxx: Friend related errors
- 3xxx: Chat related errors
- 4xxx: WebSocket related errors
- 5xxx: System related errors

zhuyuxia24: 请帮我总结一份chat websocket连接的api(不需要连接方法)

GitHub Copilot: # Chat WebSocket API Documentation

## Base WebSocket URL
```
ws://<server>/ws/friend/
```

Authentication via query parameter:
```
?token=<jwt_token>
```

## Message Format
All WebSocket messages use JSON format for both sending and receiving.

### 1. Send Message
**Client sends:**
```json
{
    "action": "send_message",
    "chat_id": "string (UUID)",
    "content": "string",
    "msg_type": "string (optional, default: 'text')",
    "reply_to": "string (UUID, optional)",
    "file": "string (optional)"
}
```

**Server responses:**
```json
{
    "action": "send_message",
    "status": "success"
}
```

And broadcasts to chat participants:
```json
{
    "action": "message_notification",
    "message": {
        "id": "string (UUID)",
        "sender": {
            "id": "integer",
            "username": "string",
            "email": "string",
            "avatar": "string"
        },
        "chat": "string (UUID)",
        "content": "string",
        "file": "string (URL) or null",
        "msg_type": "string",
        "created_time": "float",
        "reply_to": "string (UUID) or null"
    }
}
```

### 2. Get Chat List
**Automatically sent upon connection**

**Server response:**
```json
{
    "action": "get_chat_list",
    "status": "success",
    "data": [
        {
            "chat_id": "string (UUID)",
            "name": "string",
            "nickname": "string or null",
            "joined_at": "float",
            "is_admin": "integer",
            "pinned": "boolean",
            "mute": "boolean",
            "dismissed": "boolean",
            "message": [
                {
                    "id": "string (UUID)",
                    "sender": {},
                    "chat": "string (UUID)",
                    "content": "string",
                    "file": "string or null",
                    "msg_type": "string",
                    "created_time": "float",
                    "reply_to": "string or null"
                }
            ]
        }
    ]
}
```

## Message Types
- `text`: Text message
- `image`: Image file
- `audio`: Audio file
- `video`: Video file
- `emoji`: Emoji message
- `notice`: System notice (requires admin privileges)

## Error Responses
When an error occurs, server responds with:
```json
{
    "action": "error",
    "code": "integer",
    "message": "string"
}
```


## Notes
1. Messages are automatically broadcasted to all participants in the chat
2. File uploads should be handled separately through HTTP endpoints
3. Admin privileges are required for sending notice type messages
4. The server maintains the connection and automatically sends chat updates