"""Build preview.html: the README the way GitHub shows it, with dark, light, desktop and phone buttons.

    python generator/tools/preview.py

Needs internet, because GitHub converts the Markdown. The profile itself never uses this file.
"""
import json
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
CSS = "https://cdn.jsdelivr.net/npm/github-markdown-css@5/github-markdown-{}.css"
PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Profile preview</title>
<style id="css-dark">%s</style><style id="css-light">%s</style>
<style>
body{margin:0;font:14px/1.4 system-ui,sans-serif;background:#0d1117;color:#f0f6fc}
body.light{background:#fff;color:#1f2328}
nav{display:flex;gap:24px;justify-content:center;padding:12px;border-bottom:1px solid #8886}
button{font:inherit;color:inherit;background:none;border:1px solid #8886;border-radius:6px;padding:6px 12px;cursor:pointer}
button[aria-pressed=true]{background:#1f6feb;border-color:#1f6feb;color:#fff}
main{box-sizing:border-box;max-width:896px;margin:24px auto;padding:24px;border:1px solid #8886;border-radius:6px}
main.phone{max-width:390px;padding:16px}
</style></head><body><nav><div id="mode"></div><div id="size"></div></nav><main><article class="markdown-body">%s</article></main>
<script>
const state={mode:"dark",size:"desktop"},options={mode:["dark","light"],size:["desktop","phone"]};
for(const pair of location.hash.slice(1).split("&")){const[k,v]=pair.split("=");if(options[k]?.includes(v))state[k]=v}
document.querySelectorAll('source[media*="dark"]').forEach(s=>s.dataset.dark="1");
function apply(){
  for(const[key,list]of Object.entries(options))document.getElementById(key).replaceChildren(...list.map(id=>{const b=document.createElement("button");b.textContent=id;b.setAttribute("aria-pressed",state[key]===id);b.onclick=()=>{state[key]=id;apply()};return b}));
  document.querySelectorAll("source[data-dark]").forEach(s=>s.media=state.mode==="dark"?"all":"not all");
  for(const m of["dark","light"])document.getElementById("css-"+m).media=m===state.mode?"all":"not all";
  document.body.className=state.mode;document.querySelector("main").className=state.size;
}
apply();
</script></body></html>
"""


def request(url, data=None):
    headers = {"User-Agent": "profile-readme-generator", "Content-Type": "application/json"}
    with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=headers), timeout=60) as response:
        return response.read().decode()


def main():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    html = request("https://api.github.com/markdown", json.dumps({"text": text, "mode": "gfm"}).encode())
    parts = PAGE.split("%s")
    page = parts[0] + request(CSS.format("dark")) + parts[1] + request(CSS.format("light")) + parts[2] + html + parts[3]
    (ROOT / "preview.html").write_text(page, encoding="utf-8", newline="\n")
    print("Open preview.html in a browser.")


if __name__ == "__main__":
    main()
