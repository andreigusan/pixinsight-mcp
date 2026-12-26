"""Server local. Pornire: python app.py"""
import json
import os
import sys
import threading
import traceback
import uuid
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from dotenv import load_dotenv

import core

HERE = Path(__file__).resolve().parent
load_dotenv(HERE / ".env")
for name in ("ANTHROPIC_API_KEY", "GROQ_API_KEY", "OPENAI_API_KEY"):
    if not os.getenv(name):
        os.environ.pop(name, None)  # o valoare goală ar bloca alte metode de autentificare

PORT = int(os.getenv("PORT") or 8765)
JOBS = {}
LOCK = threading.Lock()  # un singur clip odată


def public(job):
    return {k: v for k, v in job.items() if not k.startswith("_")}


def run(job, summary_only=False):
    def progress(text):
        job["step"] = text

    with LOCK:
        try:
            if not summary_only:
                info, segments, source = core.get_transcript(job["url"], job["_browser"], progress)
                job.update(_info=info, title=info.get("title") or "Clip", source=source,
                           transcript=core.format_transcript(segments))
                job["file"] = str(core.save(HERE / "rezultate", job["url"], info, source, job["transcript"], ""))
            progress("Generare sumar")
            job["summary"] = core.summarize(job["_info"], job["transcript"], job["_lang"])
            core.save(HERE / "rezultate", job["url"], job["_info"], job["source"], job["transcript"], job["summary"])
        except core.AppError as e:
            job["error"] = str(e)
        except Exception as e:
            traceback.print_exc()
            job["error"] = f"Eroare neașteptată ({type(e).__name__}). Detaliile sunt în terminal."
        finally:
            job["done"] = True


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def local(self):
        # respinge cererile trimise de alte site-uri deschise în browser (DNS rebinding)
        if self.headers.get("Host") in (f"127.0.0.1:{PORT}", f"localhost:{PORT}"):
            return True
        self.reply(403, {"error": "Acces permis doar local."})
        return False

    def do_GET(self):
        if not self.local():
            return
        if self.path == "/":
            return self.reply(200, (HERE / "index.html").read_bytes(), "text/html")
        job = JOBS.get(self.path.removeprefix("/api/jobs/"))
        self.reply(200, public(job)) if job else self.reply(404, {"error": "Clipul nu mai este în memorie."})

    def do_POST(self):
        if not self.local():
            return
        # JSON obligatoriu: un formular de pe alt site nu poate trimite acest tip fără CORS
        if self.headers.get_content_type() != "application/json":
            return self.reply(415, {"error": "Cererea trebuie să fie JSON."})
        try:
            data = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)))
            if self.path == "/api/jobs":
                browser = data.get("browser") or None
                if browser and browser not in core.BROWSERS:
                    raise core.AppError("Browser necunoscut.")
                job = {"id": uuid.uuid4().hex, "url": core.check_url(data.get("url")), "done": False,
                       "step": "În așteptare", "_browser": browser, "_lang": data.get("lang")}
                JOBS[job["id"]] = job
                args = (job,)
            elif self.path == "/api/summary":
                job = JOBS.get(data.get("id"))
                if not job or not job["done"] or not job.get("transcript"):
                    raise core.AppError("Nu există un transcript pentru acest clip.")
                job.pop("error", None)
                job.update(done=False, step="În așteptare", _lang=data.get("lang"))
                args = (job, True)
            else:
                return self.reply(404, {"error": "Adresă inexistentă."})
        except core.AppError as e:
            return self.reply(400, {"error": str(e)})
        except (ValueError, AttributeError):
            return self.reply(400, {"error": "Cerere invalidă."})
        threading.Thread(target=run, args=args, daemon=True).start()
        self.reply(202, public(job))

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    address = f"http://127.0.0.1:{PORT}"
    print(f"Aplicația rulează la {address} (Ctrl+C pentru oprire)")
    if "--no-browser" not in sys.argv:
        webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
