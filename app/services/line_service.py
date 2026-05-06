"""LINE service for sending messages."""
import httpx


class LineService:
    """LINE Messaging API service."""

    BASE_URL = "https://api.line.me/v2/bot"

    def __init__(self, channel_access_token: str):
        self.channel_access_token = channel_access_token
        self.headers = {
            "Authorization": f"Bearer {channel_access_token}",
            "Content-Type": "application/json",
        }

    async def send_text_message(self, user_id: str, text: str) -> bool:
        """Send text message to user."""
        url = f"{self.BASE_URL}/message/push"
        payload = {
            "to": user_id,
            "messages": [
                {
                    "type": "text",
                    "text": text,
                }
            ]
        }

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    url,
                    headers=self.headers,
                    json=payload,
                    timeout=10.0
                )
                return response.status_code == 200
        except Exception as e:
            print(f"Error sending LINE message: {e}")
            return False

    async def reply_message(self, reply_token: str, text: str) -> bool:
        """Reply to a message."""
        url = f"{self.BASE_URL}/message/reply"
        payload = {
            "replyToken": reply_token,
            "messages": [
                {
                    "type": "text",
                    "text": text,
                }
            ]
        }

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    url,
                    headers=self.headers,
                    json=payload,
                    timeout=10.0
                )
                return response.status_code == 200
        except Exception as e:
            print(f"Error replying to LINE message: {e}")
            return False

    async def send_flex_message(self, user_id: str, alt_text: str, contents: dict) -> bool:
        """Send Flex Message to user."""
        url = f"{self.BASE_URL}/message/push"
        payload = {
            "to": user_id,
            "messages": [
                {
                    "type": "flex",
                    "altText": alt_text,
                    "contents": contents,
                }
            ]
        }

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    url,
                    headers=self.headers,
                    json=payload,
                    timeout=10.0
                )
                return response.status_code == 200
        except Exception as e:
            print(f"Error sending Flex message: {e}")
            return False
