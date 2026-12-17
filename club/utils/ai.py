# -*- coding: utf-8 -*-
"""
大模型客户端封装（SiliconFlow，OpenAI 兼容协议）
- 统一异常 LLMError，视图层给用户友好提示
- 支持同步 chat 与流式 chat_stream
"""
import re

from django.conf import settings

MAX_INPUT_LENGTH = 2000
MAX_HISTORY = 8


class LLMError(Exception):
    """可直接展示给用户的异常信息"""


def _clean_text(text):
    if text is None:
        return ''
    text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', str(text))
    return text.strip()


class LLMClient:
    def __init__(self):
        self._client = None

    def _get_client(self):
        if self._client is None:
            if not settings.SILICONFLOW_API_KEY:
                raise LLMError('未配置大模型 API Key，请在项目根目录 .env 中设置 SILICONFLOW_API_KEY')
            try:
                from openai import OpenAI
            except ImportError as exc:
                raise LLMError('未安装 openai 依赖，请先执行 pip install -r requirements.txt') from exc
            self._client = OpenAI(api_key=settings.SILICONFLOW_API_KEY,
                                  base_url=settings.SILICONFLOW_BASE_URL,
                                  timeout=settings.SILICONFLOW_TIMEOUT)
        return self._client

    def _validate(self, prompt):
        prompt = _clean_text(prompt)
        if not prompt:
            raise LLMError('内容不能为空')
        if len(prompt) > MAX_INPUT_LENGTH:
            raise LLMError('输入内容过长（上限 %s 字），请精简后再试' % MAX_INPUT_LENGTH)
        return prompt

    def _build_messages(self, prompt, system=None, history=None):
        system_prompt = system or '你是巴塞罗那足球俱乐部球队管理系统的智能助手，请用简洁专业的中文回答。'
        messages = [{'role': 'system', 'content': system_prompt}]
        for item in (history or [])[-MAX_HISTORY:]:
            if item.get('role') in ('user', 'assistant') and item.get('content'):
                messages.append({'role': item['role'], 'content': _clean_text(item['content'])})
        messages.append({'role': 'user', 'content': prompt})
        return messages

    def chat(self, prompt, system=None, history=None, temperature=0.6, max_tokens=700,
             frequency_penalty=0.0, presence_penalty=0.0):
        prompt = self._validate(prompt)
        messages = self._build_messages(prompt, system, history)
        try:
            response = self._get_client().chat.completions.create(
                model=settings.SILICONFLOW_MODEL,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                frequency_penalty=frequency_penalty,
                presence_penalty=presence_penalty,
            )
            return (response.choices[0].message.content or '').strip()
        except LLMError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise LLMError('调用大模型失败：%s' % type(exc).__name__) from exc

    def chat_stream(self, prompt, system=None, history=None, temperature=0.6, max_tokens=700):
        prompt = self._validate(prompt)
        messages = self._build_messages(prompt, system, history)
        try:
            stream = self._get_client().chat.completions.create(
                model=settings.SILICONFLOW_MODEL,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True,
            )
            for chunk in stream:
                delta = chunk.choices[0].delta
                content = getattr(delta, 'content', None)
                if content:
                    yield content
        except LLMError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise LLMError('调用大模型失败：%s' % type(exc).__name__) from exc


llm_client = LLMClient()


def chat(prompt, system=None, history=None, temperature=0.6, max_tokens=700):
    return llm_client.chat(prompt, system=system, history=history,
                           temperature=temperature, max_tokens=max_tokens)
