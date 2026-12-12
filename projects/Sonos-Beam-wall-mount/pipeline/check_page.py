"""Drive options.html in headless Chrome over the DevTools protocol: console, behaviour, screenshots.

Run from the vault root; the results print as JSON and the screenshots go to OUT (default: a folder in the temp dir):
  .venv/bin/python projects/Sonos-Beam-wall-mount/pipeline/check_page.py > /tmp/beam-page-check.json
"""
import asyncio, base64, json, os, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path
import websockets

SCRATCH = Path(os.environ.get("OUT", Path(tempfile.gettempdir()) / "beam-mount-page-check"))
SCRATCH.mkdir(parents=True, exist_ok=True)
PAGE = Path(os.environ.get("PAGE", Path(__file__).resolve().parents[1] / "options.html")).resolve()   # PAGE=... checks another copy
PORT = 9377
EXTRA = sys.argv[1:]


class CDP:
    def __init__(self, ws):
        self.ws, self.n, self.events, self.pending = ws, 0, [], {}

    async def pump(self):
        async for raw in self.ws:
            m = json.loads(raw)
            if "id" in m:
                f = self.pending.pop(m["id"], None)
                if f and not f.done():
                    f.set_result(m)
            else:
                self.events.append(m)

    async def call(self, method, **params):
        self.n += 1
        f = asyncio.get_running_loop().create_future()
        self.pending[self.n] = f
        await self.ws.send(json.dumps({"id": self.n, "method": method, "params": params}))
        m = await asyncio.wait_for(f, 40)
        if "error" in m:
            raise RuntimeError(f"{method}: {m['error']}")
        return m["result"]

    async def js(self, expr):
        r = await self.call("Runtime.evaluate", expression=expr, returnByValue=True, awaitPromise=True)
        if "exceptionDetails" in r:
            raise RuntimeError(json.dumps(r["exceptionDetails"])[:600])
        return r["result"].get("value")

    async def shot(self, name, full=False):
        p = {"format": "png"}
        if full:
            m = await self.call("Page.getLayoutMetrics")
            s = m["cssContentSize"]
            p.update(captureBeyondViewport=True, clip={"x": 0, "y": 0, "width": s["width"], "height": s["height"], "scale": 1})
        r = await self.call("Page.captureScreenshot", **p)
        (SCRATCH / name).write_bytes(base64.b64decode(r["data"]))
        return str(SCRATCH / name)

    async def show(self, sel, block="start"):
        await self.js(f"document.querySelector({sel!r}).scrollIntoView({{block: {block!r}}}); 0")
        await asyncio.sleep(0.25)

    async def click(self, sel):
        await self.show(sel, "center")
        x, y = await self.js(f"(function(){{var r=document.querySelector({sel!r}).getBoundingClientRect(); return [r.left+r.width/2, r.top+r.height/2];}})()")
        for kind in ("mousePressed", "mouseReleased"):
            await self.call("Input.dispatchMouseEvent", type=kind, x=x, y=y, button="left", clickCount=1)
        await asyncio.sleep(0.15)

    async def key(self, key, code):
        for kind in ("keyDown", "keyUp"):
            await self.call("Input.dispatchKeyEvent", type=kind, key=key, code=key, windowsVirtualKeyCode=code, nativeVirtualKeyCode=code)
        await asyncio.sleep(0.05)

    async def set(self, sel, value):                      # a slider moved to a value, with the event a drag fires
        await self.js(f"(function(){{var e=document.querySelector({sel!r}); e.value={value!r}; e.dispatchEvent(new Event('input',{{bubbles:true}}));}})()")

    async def load(self, width, height, mobile=False, scale=1, scripts=True, dark=False):
        await self.call("Emulation.setDeviceMetricsOverride", width=width, height=height, deviceScaleFactor=scale, mobile=mobile)
        await self.call("Emulation.setScriptExecutionDisabled", value=not scripts)
        await self.call("Emulation.setEmulatedMedia", features=[{"name": "prefers-color-scheme", "value": "dark" if dark else "light"}])
        await self.call("Page.navigate", url=PAGE.as_uri())
        for _ in range(100):
            await asyncio.sleep(0.1)
            if any(e["method"] == "Page.loadEventFired" for e in self.events[-40:]):
                break
        await asyncio.sleep(0.6)


FIT = "document.getElementById('fit').textContent"
OUT = "document.getElementById('out').value"
ARM = "document.querySelector('#live path').getAttribute('d')"


async def main():
    chrome = subprocess.Popen(["google-chrome", "--headless=new", f"--remote-debugging-port={PORT}", f"--user-data-dir={SCRATCH / 'profile'}",
                               "--no-first-run", "--no-default-browser-check", "--disable-gpu", "--hide-scrollbars", *EXTRA, "about:blank"],
                              stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    res = {}
    try:
        target = None
        for _ in range(80):
            try:
                tabs = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/list", timeout=1))
                target = next(t for t in tabs if t["type"] == "page")
                break
            except Exception:
                time.sleep(0.25)
        if not target:
            raise SystemExit("chrome did not start: " + chrome.stderr.read1(3000).decode(errors="replace"))
        res["browser"] = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version"))["Browser"]
        async with websockets.connect(target["webSocketDebuggerUrl"], max_size=None) as ws:
            c = CDP(ws)
            pump = asyncio.create_task(c.pump())
            for d in ("Page", "Runtime", "Log", "Network"):
                await c.call(f"{d}.enable")

            # ---- desktop
            await c.load(1280, 900)
            res["js_class"] = await c.js("document.documentElement.classList.contains('js')")
            res["fit_start"] = await c.js(FIT)
            res["chips_start"] = await c.js("[].map.call(document.querySelectorAll('.chip'), function(e){return e.textContent})")
            res["out_start"] = await c.js(OUT)
            res["overflow_desktop"] = await c.js("[document.documentElement.scrollWidth, window.innerWidth]")
            res["duplicate_ids"] = await c.js("(function(){var seen={}, dup=[]; [].forEach.call(document.querySelectorAll('[id]'), function(e){ if (seen[e.id]) { dup.push(e.id); } seen[e.id]=1; }); return dup;})()")
            (SCRATCH / "page-text.txt").write_text(await c.js("document.querySelector('main').innerText"))
            shots = [await c.shot("d-top.png")]
            await c.show("#length"); shots.append(await c.shot("d-length.png"))
            await c.show("#design"); shots.append(await c.shot("d-design.png"))
            await c.show("#c1"); shots.append(await c.shot("d-choice1.png"))
            await c.show("#try-h"); shots.append(await c.shot("d-try-default.png"))

            # the gap slider moved with real key presses: the drawing follows
            arm0 = await c.js(ARM)
            await c.js("document.getElementById('s-gap').focus(); 0")
            for _ in range(8):
                await c.key("ArrowLeft", 37)
            res["keys_gap_value"] = await c.js("document.getElementById('s-gap').value")
            res["keys_moved_drawing"] = (await c.js(ARM)) != arm0
            res["keys_custom_note"] = await c.js("(function(){var e=document.getElementById('gap-custom'); return [e.hidden, e.textContent];})()")
            res["keys_gap_radios"] = await c.js("[].map.call(document.querySelectorAll('input[name=gap]'), function(e){return e.checked})")
            res["keys_out"] = await c.js(OUT)
            await c.show("#c1"); shots.append(await c.shot("d-choice1-custom.png"))

            # the slim card, clicked with the mouse: the slider follows, the ordinary cable no longer fits
            await c.click(".opt:has(#gap-30) img")                      # anywhere on the card, here its picture
            res["slim_card_gap_slider"] = await c.js("document.getElementById('s-gap').value")
            res["fit_gap30_same_cable"] = await c.js(FIT)
            await c.show("#try-h"); shots.append(await c.shot("d-try-slim-short.png"))
            await c.set("#s-plug", "28"); await c.set("#s-cable", "4")
            res["fit_gap30_plug28_cable4"] = await c.js(FIT)
            res["chips_slim"] = await c.js("[].map.call(document.querySelectorAll('.chip'), function(e){return e.textContent})")
            shots.append(await c.shot("d-try-slim-fit.png"))
            await c.set("#s-plug", "45"); await c.set("#s-cable", "6")
            await c.click("label[for='gap-50']")
            res["fit_back_to_50"] = await c.js(FIT)
            # the extremes draw without error
            for g, p_, t in (("22", "60", "8"), ("60", "25", "4"), ("23", "45", "6")):
                await c.set("#s-gap", g); await c.set("#s-plug", p_); await c.set("#s-cable", t)
                res[f"fit_{g}_{p_}_{t}"] = await c.js(FIT)
            await c.show("#try-h"); shots.append(await c.shot("d-try-sonos-23.png"))
            await c.set("#s-gap", "50")

            # the picks sentence follows the cards and the inputs
            await c.click("label[for='print-standing']")
            await c.click("label[for='material-asa']")
            for key, text in (("spacing", "151.5"), ("rear", "50"), ("plug", "38")):
                await c.js(f"document.getElementById('m-{key}').focus(); 0")
                await c.call("Input.insertText", text=text)
            await c.js("document.getElementById('m-thread').focus(); 0")
            await c.key("ArrowDown", 40)
            res["out_changed"] = await c.js(OUT)
            res["cards_on"] = await c.js("[].map.call(document.querySelectorAll('.opt.on label'), function(e){return e.textContent})")
            await c.show("#c2"); shots.append(await c.shot("d-choice2.png"))
            await c.show("#material"); shots.append(await c.shot("d-material.png"))
            # keyboard: arrow keys move between the cards of one choice
            await c.js("document.getElementById('print-standing').focus(); 0")
            await c.key("ArrowLeft", 37)
            res["keyboard_print"] = await c.js("document.querySelector('input[name=print]:checked').value")
            # copy: the browser's answer, then a refusal
            await c.click("#copy")
            await asyncio.sleep(0.4)
            res["copy_first"] = await c.js("document.getElementById('copied').textContent")
            await c.js("navigator.clipboard.writeText = function(){ return Promise.reject(new Error('refused')); }; 0")
            await c.click("#copy")
            await asyncio.sleep(0.4)
            res["copy_refused"] = await c.js("(function(){var o=document.getElementById('out'); return [document.getElementById('copied').textContent, o.selectionStart, o.selectionEnd, o.value.length, document.activeElement===o];})()")
            await c.show("#picks"); shots.append(await c.shot("d-picks.png"))
            shots.append(await c.shot("d-full.png", full=True))
            res["head"] = await c.js("(function(){var h=document.head.children; return [document.doctype&&document.doctype.name, h[1].tagName, h[2].getAttribute('name'), h[2].getAttribute('content').length, h[3].getAttribute('content')];})()")
            res["external_tags"] = await c.js("[].filter.call(document.querySelectorAll('[src],[href]'), function(e){var u=e.getAttribute('src')||e.getAttribute('href'); return !/^data:|^#/.test(u)}).length")

            # ---- dark
            await c.load(1280, 900, dark=True)
            await c.show("#c1"); shots.append(await c.shot("d-dark-choice1.png"))

            # ---- phone
            await c.load(390, 844, mobile=True, scale=2)
            res["overflow_phone"] = await c.js("[document.documentElement.scrollWidth, window.innerWidth]")
            res["phone_fit"] = await c.js(FIT)
            res["phone_slider_width"] = await c.js("[document.getElementById('s-gap').getBoundingClientRect().width, document.querySelector('.controls').getBoundingClientRect().width]")
            res["phone_card_columns"] = await c.js("getComputedStyle(document.querySelector('.cards')).gridTemplateColumns")
            res["phone_wide_elements"] = await c.js("[].filter.call(document.querySelectorAll('main *'), function(e){return e.getBoundingClientRect().right > window.innerWidth + 1 && !e.closest('.tablewrap')}).map(function(e){return e.tagName + '.' + e.className}).slice(0, 8)")
            shots.append(await c.shot("m-top.png"))
            await c.show("#length"); shots.append(await c.shot("m-length.png"))
            await c.show("#c1"); shots.append(await c.shot("m-choice1.png"))
            await c.show("#try-h"); shots.append(await c.shot("m-try-controls.png"))
            await c.show("#s-cable", "center"); shots.append(await c.shot("m-try-drawing.png"))
            await c.show("#material"); shots.append(await c.shot("m-material.png"))
            await c.show("#picks"); shots.append(await c.shot("m-picks.png"))
            shots.append(await c.shot("m-full.png", full=True))

            # ---- scripts off
            await c.load(1280, 900, scripts=False)
            res["noscript"] = await c.js("(function(){function vis(s){var e=document.querySelector(s); return !!(e && e.offsetParent);} return {js: document.documentElement.classList.contains('js'), fallback_note: vis('p.nojs'), sliders: vis('#s-gap'), cards: document.querySelectorAll('.opt img').length, card_pictures_visible: vis('.opt img'), picks_note: vis('.picks .nojs'), textarea: vis('#out')};})()")
            await c.show("#try-h"); shots.append(await c.shot("ns-try.png"))
            await c.show("#picks"); shots.append(await c.shot("ns-picks.png"))

            bad = []
            for e in c.events:
                m, p = e["method"], e.get("params", {})
                if m == "Runtime.exceptionThrown":
                    bad.append("exception: " + json.dumps(p["exceptionDetails"])[:300])
                elif m == "Runtime.consoleAPICalled" and p["type"] in ("error", "warning", "assert"):
                    bad.append("console." + p["type"] + ": " + json.dumps(p["args"])[:300])
                elif m == "Log.entryAdded" and p["entry"]["level"] in ("error", "warning"):
                    bad.append("log: " + p["entry"]["text"][:300])
            res["console_problems"] = bad
            res["console_messages_seen"] = sum(e["method"] in ("Runtime.consoleAPICalled", "Log.entryAdded") for e in c.events)
            urls = [e["params"]["request"]["url"] for e in c.events if e["method"] == "Network.requestWillBeSent"]
            res["requests_not_local"] = sorted({u[:80] for u in urls if not u.startswith(("file://", "data:"))})
            res["requests_total"] = len(urls)
            res["shots"] = shots
            pump.cancel()
    finally:
        chrome.terminate()
        try:
            chrome.wait(5)
        except Exception:
            chrome.kill()
    print(json.dumps(res, indent=1))


asyncio.run(main())
