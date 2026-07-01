"""AI message summarization using OpenAI-compatible API."""

import os
from openai import OpenAI


def get_client() -> OpenAI:
    """Create OpenAI client with current env settings."""
    api_base = os.getenv("AI_API_BASE", "https://api.edgefn.net/v1")
    api_key = os.getenv("AI_API_KEY", "")
    return OpenAI(base_url=api_base, api_key=api_key)


def summarize_messages(chat_title: str, messages: list[dict], custom_prompt: str | None = None) -> str:
    """Summarize messages from a chat group."""
    if not messages:
        return "No messages to summarize."

    # Format messages for the prompt
    formatted = []
    for msg in messages:
        sender = msg.get("sender_username") or msg.get("sender_name") or "Unknown"
        text = msg.get("text") or "(media/no text)"
        formatted.append(f"[{sender}]: {text}")

    messages_text = "\n".join(formatted)

    if custom_prompt:
        prompt = f"{custom_prompt}\n\n消息内容：\n{messages_text}"
    else:
        prompt = f"""请用中文总结以下 Telegram 群聊「{chat_title}」的最近消息。

要求：
1. 提炼主要话题和讨论要点
2. 标记重要信息（如空投、白名单、上线、合作、安全事件等）
3. 用简洁的要点列出
4. 如果有值得关注的链接或项目，请特别标注

消息内容：
{messages_text}"""

    client = get_client()
    model_id = os.getenv("AI_MODEL_ID", "DeepSeek-V4-Flash")
    response = client.chat.completions.create(
        model=model_id,
        messages=[
            {"role": "system", "content": "你是一个专业的 Web3/Crypto 社群信息分析师，擅长提炼群聊讨论要点。"},
            {"role": "user", "content": prompt},
        ],
        temperature=0.3,
        max_tokens=1000,
    )

    return response.choices[0].message.content
