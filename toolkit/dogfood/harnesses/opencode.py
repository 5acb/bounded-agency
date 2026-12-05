"""Run-scoped opencode config and sandbox requirements."""
import json
from pathlib import Path

def prepare(workdir, run_dir):
    data = Path(run_dir) / "opencode-data"
    config_home = Path(run_dir) / "opencode-config"
    home = Path(run_dir) / "opencode-home"
    data.mkdir(parents=True, exist_ok=True)
    config_home.mkdir(parents=True, exist_ok=True)
    home.mkdir(parents=True, exist_ok=True)
    config = Path(run_dir) / "opencode.json"
    config.write_text(json.dumps({
        "$schema": "https://opencode.ai/config.json",
        "plugins": [str(Path(__file__).resolve().parents[1] / "opencode-plugin")],
        "provider": {"deepinfra": {"npm": "@ai-sdk/openai-compatible", "name": "DeepInfra",
            "models": {"deepseek-ai/DeepSeek-V4.1-Flash-1017": {"name": "DeepSeek V4.1 Flash"}},
            "options": {"baseURL": "https://api.deepinfra.com/v1/openai",
                         "apiKey": "{env:DEEPINFRA_API_KEY}"}}},
        "permission": {"*": "allow", "webfetch": "allow", "websearch": "allow"}
    }, indent=2))
    return {"env": {"OPENCODE_CONFIG": str(config), "HOME": str(home),
                     "XDG_DATA_HOME": str(data),
                     "XDG_CONFIG_HOME": str(config_home),
                     "OPENCODE_DISABLE_MODELS_FETCH": "1", "OPENCODE_DISABLE_AUTOUPDATE": "1"},
            "allow": ["api.deepinfra.com:443"],
            "model_hosts": ["api.deepinfra.com"],
            "writable": [str(data), str(config_home), str(home)],
            "profile_extra": '(allow network-inbound (remote ip "localhost:*"))\n(allow network-outbound (remote ip "localhost:*"))'}
