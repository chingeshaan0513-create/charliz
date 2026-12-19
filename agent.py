from datetime import datetime
import json
import os
from pathlib import Path
import subprocess
import time
from typing import Any

from google import genai
from google.genai import types

BASE_DIR = Path(__file__).resolve().parent
MEMORY_FILE = BASE_DIR / "charliz_memory.json"
LOG_FILE = BASE_DIR / "charliz.log"

DEFAULT_MODEL = "gemini-3.5-flash-lite"
FALLBACK_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-2.5-flash",
]

STEAM_PATHS = [
    r"C:\Program Files (x86)\Steam\steam.exe",
    r"C:\Program Files\Steam\steam.exe",
]


def write_log(level: str, message: str) -> None:
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{timestamp}] [{level}] {message}\n"
    try:
        with LOG_FILE.open("a", encoding="utf-8") as f:
            f.write(line)
    except Exception:
        pass


def read_logs(limit: int = 40) -> list[str]:
    if not LOG_FILE.exists():
        return []
    try:
        lines = LOG_FILE.read_text(encoding="utf-8", errors="replace").splitlines()
        return lines[-limit:]
    except Exception:
        return []


def load_memory() -> dict[str, Any]:
    if not MEMORY_FILE.exists():
        default_mem = {
            "user": "Chingis",
            "assistant": "Charliz",
            "notes": [],
        }
        save_memory(default_mem)
        return default_mem
    try:
        data = json.loads(MEMORY_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {"notes": [data]}
    except Exception:
        return {"notes": []}


def save_memory(data: dict[str, Any]) -> None:
    MEMORY_FILE.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def _get_api_key() -> str:
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or ""
    if not api_key:
        env_path = BASE_DIR / ".env"
        if env_path.exists():
            for raw_line in env_path.read_text(encoding="utf-8").splitlines():
                line = raw_line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                if k.strip() in ("GEMINI_API_KEY", "GOOGLE_API_KEY"):
                    api_key = v.strip().strip('"').strip("'")
                    break
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY олдсонгүй. Environment variable эсвэл .env файлд тохируулна уу.")
    return api_key


def build_config() -> types.GenerateContentConfig:
    memory = load_memory()
    memory_preview = json.dumps(memory, ensure_ascii=False)[:1500]
    system_instruction = (
        "Чи бол Чингисийн хувийн AI туслах Charliz. "
        "Хариултаа тодорхой, практик, Монгол хэлээр (хэрэглэгч өөр хэл асуугаагүй бол) өг. "
        f"Хэрэглэгчийн санах ой: {memory_preview}"
    )
    return types.GenerateContentConfig(
        system_instruction=system_instruction,
        temperature=0.7,
    )


def open_steam() -> str:
    if os.name != "nt":
        return "Зөвхөн Windows дээр Steam нээх боломжтой."

    for path in STEAM_PATHS:
        if Path(path).exists():
            subprocess.Popen([path], shell=False)
            return "Steam-ийг нээлээ."

    try:
        os.startfile("steam://open/main")
        return "Steam протоколоор нээх оролдлого хийлээ."
    except Exception as exc:
        return f"Steam нээж чадсангүй: {exc}"


def handle_local_command(message: str) -> str | None:
    text = message.strip().lower()
    triggers = [
        "steam ruu or",
        "steam ryy or",
        "steam or",
        "open steam",
        "steam neeh",
        "steam нээ",
        "steam руу ор",
    ]
    if any(t in text for t in triggers):
        return open_steam()
    return None


def _is_model_not_found(err: Exception) -> bool:
    msg = str(err).lower()
    return "404" in msg or "not_found" in msg or "no longer available" in msg


def _pick_active_model(client: genai.Client) -> str:
    env_model = (os.getenv("CHARLIZ_MODEL") or "").strip()
    candidates = [env_model] if env_model else []
    candidates.extend(m for m in FALLBACK_MODELS if m not in candidates)

    for model_name in candidates:
        try:
            client.models.get(model=model_name)
            return model_name
        except Exception:
            continue
    return env_model or DEFAULT_MODEL


client = genai.Client(api_key=_get_api_key())
active_model = _pick_active_model(client)
config = build_config()
chat = client.chats.create(model=active_model, config=config)


def send_with_retry(message: str, retries: int = 2) -> Any:
    global active_model, config, chat

    last_err: Exception | None = None
    for attempt in range(retries + 1):
        try:
            return chat.send_message(message)
        except Exception as err:
            last_err = err
            if _is_model_not_found(err):
                for fallback in FALLBACK_MODELS:
                    if fallback == active_model:
                        continue
                    try:
                        active_model = fallback
                        config = build_config()
                        chat = client.chats.create(model=active_model, config=config)
                        write_log("WARN", f"Model switched to {active_model}")
                        return chat.send_message(message)
                    except Exception as inner_err:
                        last_err = inner_err
            if attempt < retries:
                time.sleep(0.8 * (attempt + 1))
    raise last_err if last_err else RuntimeError("Хүсэлт амжилтгүй боллоо.")


def web_search(query: str, model_name: str | None = None) -> str:
    target_model = model_name or active_model
    search_config = types.GenerateContentConfig(
        tools=[{"google_search": {}}],
        temperature=0.3,
    )
    response = client.models.generate_content(
        model=target_model,
        contents=f"Дараах асуултад веб хайлтын үр дүнд тулгуурлан товч, тодорхой хариул: {query}",
        config=search_config,
    )
    return response.text or "Хайлтын хариу олдсонгүй."


def run_cli() -> None:
    write_log("START", f"Charliz CLI started with model={active_model}")
    print(f"=== Charliz CLI ({active_model}) ===")
    while True:
        try:
            user_input = input("Чи: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not user_input:
            continue
        if user_input.lower() in ("exit", "quit"):
            break

        local_reply = handle_local_command(user_input)
        if local_reply:
            print(f"Charliz: {local_reply}")
            continue

        try:
            resp = send_with_retry(user_input)
            print(f"Charliz: {resp.text or ''}")
        except Exception as exc:
            print(f"Алдаа: {exc}")


if __name__ == "__main__":
    run_cli()