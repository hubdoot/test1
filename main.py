"""Telegram bot (long polling, no external dependencies). Token comes from the BOT_TOKEN environment variable."""
import json, os, signal, sys, time, urllib.error, urllib.parse, urllib.request

TOKEN = os.environ.get("BOT_TOKEN") or os.environ.get("TOKEN")
if not TOKEN:
    sys.exit("BOT_TOKEN is not set: add it in the app's environment variables.")
API = f"https://api.telegram.org/bot{TOKEN}/"
running = True

def stop(*_):
    global running
    running = False

signal.signal(signal.SIGTERM, stop)
signal.signal(signal.SIGINT, stop)

def call(method, **params):
    data = urllib.parse.urlencode(params).encode()
    with urllib.request.urlopen(urllib.request.Request(API + method, data), timeout=60) as r:
        return json.load(r)["result"]

def reply(msg, text):
    call("sendMessage", chat_id=msg["chat"]["id"], text=text, reply_to_message_id=msg["message_id"])

def handle(msg):
    text = (msg.get("text") or "").strip()
    name = msg.get("from", {}).get("first_name", "")
    cmd = text.split()[0].split("@")[0].lower() if text.startswith("/") else None
    if cmd == "/start":
        reply(msg, f"أهلاً {name}! 👋\nالبوت شغّال على منصة الاستضافة.\n/ping للتأكد، /id لمعرّفك.")
    elif cmd == "/ping":
        reply(msg, "pong 🏓")
    elif cmd == "/id":
        reply(msg, f"user id: {msg['from']['id']}\nchat id: {msg['chat']['id']}")
    elif text and cmd is None:
        reply(msg, text)  # echo: replace with your own logic

def main():
    me = call("getMe")
    print(f"started as @{me['username']}", flush=True)
    offset, delay = None, 1
    while running:
        try:
            params = {"timeout": 25, "allowed_updates": json.dumps(["message"])}
            if offset:
                params["offset"] = offset
            for u in call("getUpdates", **params):
                offset = u["update_id"] + 1
                if "message" in u:
                    try:
                        handle(u["message"])
                    except Exception as e:
                        print("handler error:", repr(e), flush=True)
            delay = 1
        except urllib.error.HTTPError as e:
            if e.code in (401, 404):
                sys.exit("Invalid BOT_TOKEN.")
            print("http error:", e.code, flush=True); time.sleep(delay); delay = min(delay * 2, 30)
        except Exception as e:
            print("poll error:", repr(e), flush=True); time.sleep(delay); delay = min(delay * 2, 30)
    print("stopped", flush=True)

if __name__ == "__main__":
    main()
