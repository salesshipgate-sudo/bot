import os
from flask import Flask
from threading import Thread

app = Flask(__name__)

@app.route('/')
def ping():
    return "PONG !, HELLO FROM MTC"

def run():
    port = int(os.environ.get("PORT", 8080))
    app.run(host='0.0.0.0', port=port)

def server():
    t = Thread(target=run, daemon=True)
    t.start()

