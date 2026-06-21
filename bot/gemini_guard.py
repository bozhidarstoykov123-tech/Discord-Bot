import asyncio
import time
import os
from datetime import date

# ── API Key ────────────────────────────────────────────────────────────────
_api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")

# ── SDK Import — try new SDK first, fall back to legacy ───────────────────
_SDK    = None
_client = None

try:
    import google.genai as _genai_new
    from google.genai import types as _types
    _client = _genai_new.Client(api_key=_api_key)
    _SDK = "new"
    print("✅ google.genai SDK loaded (new)")
except Exception as _e1:
    try:
        import google.generativeai as _genai_old
        if _api_key:
            _genai_old.configure(api_key=_api_key)
        _SDK = "old"
        print("✅ google.generativeai SDK loaded (legacy)")
    except Exception as _e2:
        print(f"❌ CRITICAL: Both SDKs failed! new={_e1} | old={_e2}")

if _api_key:
    print(f"✅ Gemini API key loaded (starts with: {_api_key[:8]}...)")
else:
    print("❌ CRITICAL: No Gemini API key found! Set GEMINI_API_KEY in Render.")

MAX_CALLS_PER_DAY = 200
MAX_CALLS_PER_30S = 10

_calls_today     = 0
_today_date      = date.today()
_request_history = []
_lock            = asyncio.Lock()


def _reset_daily_if_needed():
    global _calls_today, _today_date
    today = date.today()
    if today != _today_date:
        _calls_today = 0
        _today_date  = today


async def ask_gemini(contents, system=None, model_name="gemini-2.5-flash",
                     history=None, safety_settings=None):
    global _calls_today, _request_history

    if not _api_key:
        return "❌ No Gemini API key configured. Set GEMINI_API_KEY in Render."

    if _SDK is None:
        return "❌ Gemini SDK failed to initialize. Check Render logs."

    async with _lock:
        _reset_daily_if_needed()

        if _calls_today >= MAX_CALLS_PER_DAY:
            return "⚠️ Daily limit reached. Try again tomorrow."

        now = time.time()
        _request_history = [t for t in _request_history if now - t < 30]
        if len(_request_history) >= MAX_CALLS_PER_30S:
            return "⏱️ Too many requests. Try again in a few seconds!"

        _request_history.append(now)
        _calls_today += 1

    try:
        if _SDK == "new":
            cfg = _types.GenerateContentConfig(
                system_instruction=system or "",
                max_output_tokens=1024,
            )
            all_messages = []
            if history:
                for turn in history:
                    role  = turn.get("role", "user")
                    parts = turn.get("parts", [])
                    text  = parts[0].get("text", "") if parts and isinstance(parts[0], dict) else ""
                    if text:
                        all_messages.append(
                            _types.Content(role=role, parts=[_types.Part(text=text)])
                        )
            new_parts = []
            for item in contents:
                if isinstance(item, str):
                    new_parts.append(_types.Part(text=item))
                else:
                    import io as _io
                    buf = _io.BytesIO()
                    item.save(buf, format="PNG")
                    new_parts.append(_types.Part(
                        inline_data=_types.Blob(mime_type="image/png", data=buf.getvalue())
                    ))
            if new_parts:
                all_messages.append(_types.Content(role="user", parts=new_parts))

            response = await asyncio.to_thread(
                _client.models.generate_content,
                model=model_name,
                contents=all_messages,
                config=cfg,
            )

        else:  # legacy
            kwargs = {"model_name": model_name}
            if system:
                kwargs["system_instruction"] = system
            model = _genai_old.GenerativeModel(**kwargs)
            if history:
                chat     = await asyncio.to_thread(model.start_chat, history=history)
                response = await asyncio.to_thread(chat.send_message, contents)
            else:
                response = await asyncio.to_thread(model.generate_content, contents)

        return response.text.strip()

    except Exception as e:
        print(f"❌ Gemini Guard Core Error ({type(e).__name__}): {e}")
        raise e


def get_stats() -> dict:
    _reset_daily_if_needed()
    now = time.time()
    return {
        "calls_today":    _calls_today,
        "calls_this_30s": len([t for t in _request_history if now - t < 30]),
        "daily_limit":    MAX_CALLS_PER_DAY,
        "sdk":            _SDK or "none",
    }
