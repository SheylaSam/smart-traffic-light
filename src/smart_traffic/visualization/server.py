"""Local browser UI served by the Python simulation, without runtime dependencies."""
import argparse
from collections import OrderedDict, deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
import json
from threading import Lock
from uuid import uuid4

from smart_traffic.agents.fixed_time import FixedTimeAgent
from smart_traffic.simulation.intersection import Intersection, SimulationConfig


def make_run(options):
    rates = options.get("rates", [0.25] * 4)
    seed = options.get("seed", 42)
    green = options.get("green", 15)
    if (not isinstance(rates, list) or len(rates) != 4
            or any(type(p) not in (int, float) or not 0 <= p <= 1 for p in rates)):
        raise ValueError("Vier Ankunftswahrscheinlichkeiten zwischen 0 und 1 erforderlich.")
    if type(seed) is not int or not 0 <= seed <= 2**32 - 1:
        raise ValueError("Seed muss eine ganze Zahl zwischen 0 und 4294967295 sein.")
    if type(green) is not int or not 5 <= green <= 60:
        raise ValueError("Grünzeit muss zwischen 5 und 60 Sekunden liegen.")
    return {"env": Intersection(SimulationConfig(tuple(rates)), seed),
            "agent": FixedTimeAgent(green), "history": deque(maxlen=180)}


class TrafficServer(ThreadingHTTPServer):
    def __init__(self, address):
        super().__init__(address, Handler)
        self.runs = OrderedDict()
        self.lock = Lock()


class Handler(BaseHTTPRequestHandler):
    def send(self, status, data, content_type="application/json; charset=utf-8"):
        body = json.dumps(data, allow_nan=False).encode() if isinstance(data, dict) else data
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        assets = {"/": ("index.html", "text/html; charset=utf-8"),
                  "/app.js": ("app.js", "text/javascript; charset=utf-8"),
                  "/style.css": ("style.css", "text/css; charset=utf-8")}
        if self.path not in assets:
            self.send(404, {"error": "Nicht gefunden."})
            return
        name, mime = assets[self.path]
        self.send(200, files("smart_traffic.visualization").joinpath("static", name).read_bytes(), mime)

    def do_POST(self):
        # Only same-origin browser requests; bind the server to loopback.
        if self.headers.get("Origin") not in (None, "http://" + self.headers.get("Host", "")):
            self.send(403, {"error": "Fremde Herkunft nicht erlaubt."})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 4096:
                raise ValueError("Ungültige Anfragegrösse.")
            options = json.loads(self.rfile.read(length))
            if not isinstance(options, dict):
                raise ValueError("JSON-Objekt erforderlich.")
            with self.server.lock:
                if self.path == "/api/reset":
                    run = make_run(options)
                    identifier = options.get("session")
                    if not isinstance(identifier, str) or identifier not in self.server.runs:
                        identifier = uuid4().hex
                    self.server.runs[identifier] = run
                    self.server.runs.move_to_end(identifier)
                    if len(self.server.runs) > 64:
                        self.server.runs.popitem(last=False)
                elif self.path == "/api/step":
                    identifier = options.get("session")
                    if not isinstance(identifier, str) or identifier not in self.server.runs:
                        self.send(404, {"error": "Sitzung abgelaufen. Bitte neu starten."})
                        return
                    self.server.runs.move_to_end(identifier)
                    run = self.server.runs[identifier]
                    run["env"].step(run["agent"].act(run["env"].observe()))
                    run["history"].append({"time": run["env"].elapsed,
                                            "queues": run["env"].queues})
                else:
                    self.send(404, {"error": "Nicht gefunden."})
                    return
                payload = run["env"].snapshot()
                payload.update(session=identifier, history=list(run["history"]))
            self.send(200, payload)
        except (ValueError, TypeError, UnicodeError) as exc:
            self.send(400, {"error": str(exc)})

    def log_message(self, *_):
        pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    with TrafficServer(("127.0.0.1", args.port)) as server:
        print(f"Smart Traffic Light: http://127.0.0.1:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
