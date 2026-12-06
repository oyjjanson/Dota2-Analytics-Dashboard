# %%
import config

from pathlib import Path
current_dir = Path(__file__).resolve().parent

config_path = current_dir / "config.py"

print(config_path)

def start_change():
    with open(f"{config_path}", "r") as file:
        content = file.read()

    search_for = config.START_TIME_
    replace_with = search_for + config.OFFSET

    print(f"replacing {search_for} with: {replace_with}")

    content = content.replace(f"START_TIME_ = {search_for}", f"START_TIME_ = {replace_with}")

    with open(f"{config_path}", "w") as file:
        file.write(content)

    print(content)


# %%