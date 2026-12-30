"""The round button in the corner and the slot of today's tasks: the right balls in the right order, reordering, finishing, finding on the map."""
from playwright.sync_api import sync_playwright
from common import Screen, check, finish, seed
import json, math

ROWS = [dict(id="g", t="Work", p="", o=0, k="g", c=4), dict(id="a", t="Report", p="g", o=0, s=1), dict(id="b", t="Later", p="g", o=1),
        dict(id="h", t="Home", p="", o=1, k="g", c=3), dict(id="c", t="Dishes", p="h", o=0, s=1), dict(id="i", t="Deep", p="h", o=1, k="g"), dict(id="d", t="Lamp", p="i", o=0, s=1),
        dict(id="e", t="Bread", p="", o=2, s=1), dict(id="f", t="Old", p="", o=3, s=1, d=5)]
ROWS = [dict(dict(d=0, s=0, due="", c=0), **r) for r in ROWS]
MAP = "if(!localStorage.getItem('task-map-local'))localStorage.setItem('task-map-local',%s);localStorage.setItem('task-map-tour','1');" % json.dumps(json.dumps(ROWS))
MANY = "localStorage.setItem('task-map-daytold','1');localStorage.setItem('task-map-local',%s);localStorage.setItem('task-map-tour','1');" % json.dumps(json.dumps([dict(id=f"t{i}", t=f"t{i}", p="", o=i, d=0, s=1, due="", c=0) for i in range(14)]))
# how long after the press the balls keep moving, in ms
WATCH = """()=>{window.STILL=0;let t0=0,was='';const f=t=>{const on=document.querySelector('#dy.on');if(on){t0=t0||t;const now=[...document.querySelectorAll('.dq')].map(e=>{const r=e.getBoundingClientRect();return Math.round(r.x/3)}).join();if(now!==was){was=now;window.STILL=t-t0}}requestAnimationFrame(f)};requestAnimationFrame(f)}"""
REC = '''()=>{window.LOG=[];window.RUN=1;const t0=performance.now();const f=()=>{const d=document.getElementById('dy').getBoundingClientRect(),B=[...document.querySelectorAll('.dq')].map(e=>e.getBoundingClientRect());LOG.push([performance.now()-t0,d.width,B.length?Math.min(...B.map(b=>b.x))-d.x:0,d.height,B.length]);if(window.RUN)requestAnimationFrame(f)};f();document.getElementById('db').click()}'''
DOTS = "[...document.querySelectorAll('#di circle')].map(c=>c.getAttribute('fill')).reverse()"
BALL = """()=>{const o={};for(const e of document.querySelectorAll('.dq')){const r=e.getBoundingClientRect();o[e.title]=[r.x+r.width/2,r.y+r.height/2,r.width/2]}return o}"""
KEPT = "JSON.parse(localStorage.getItem('task-map-local')).filter(n=>n.q).sort((a,b)=>a.q-b.q).map(n=>n.t)"
ORDER = "[...document.querySelectorAll('.dq')].map(e=>{const r=e.getBoundingClientRect();return [Math.round(r.y/40),r.x,e.title]}).sort((a,b)=>a[0]-b[0]||a[1]-b[1]).map(a=>a[2])"


def drag(s, a, b):
    P = s.js(BALL); (x, y, _), (u, v, _) = P[a], P[b]
    s.down(x, y); s.wait(40)
    for i in range(1, 9): s.move(x + (u - x) * i / 8, y + (v - y) * i / 8); s.wait(25)
    s.wait(150); m = s.js(BALL)[a]; s.up(); s.wait(900)
    check(f'the ball stays under the finger ({a})', math.hypot(m[0] - u, m[1] - v) < 12, (m, u, v))


if __name__ == "__main__":
    with sync_playwright() as p:
        b = p.chromium.launch()
        for phone in (False, True):
            w = "phone" if phone else "laptop"; s = Screen(b, phone, MAP, wait=4000)
            check(f"{w}: the button shows the balls of today in the colors of their groups", s.js(DOTS) == ["#17a85a", "#9468ff", "#9468ff", "var(--ink)"], s.js(DOTS))
            s.press("#db"); s.wait(700); P = s.js(BALL); box = s.g.locator("#dy").bounding_box()
            check(f"{w}: the slot holds exactly today", s.js(ORDER) == ["Report", "Dishes", "Lamp", "Bread"], s.js(ORDER))
            check(f"{w}: the row is a strip at the top and leaves the map free", box["height"] <= 90 and box["y"] + box["height"] - s.g.locator("#field").bounding_box()["y"] <= 101, box)
            check(f"{w}: it does not cover the other buttons", phone or box["x"] > s.g.locator("#se").bounding_box()["x"] + 44, box)
            check(f"{w}: every ball is inside the row", all(box["x"] < x - r and x + r < box["x"] + box["width"] and box["y"] < y - r and y + r < box["y"] + box["height"] for x, y, r in P.values()) and box["x"] >= 0, (P, box))
            drag(s, "Bread", "Report")
            check(f"{w}: dragging changes the order, the button and the saved copy follow", s.js(ORDER) == ["Bread", "Report", "Dishes", "Lamp"] and s.js(DOTS)[0] == "var(--ink)" and s.js(KEPT) == ["Bread", "Report", "Dishes", "Lamp"], (s.js(ORDER), s.js(DOTS), s.js(KEPT)))
            check(f"{w}: the order of the map itself did not change", s.js("[...T.N.values()].map(n=>n.o)") == [r["o"] for r in ROWS])
            x, y, r = s.js(BALL)["Dishes"]; s.down(x, y); s.wait(700); big = s.js(BALL); s.up(); s.wait(900)
            gap = min(((big[t][0] - big["Dishes"][0])**2 + (big[t][1] - big["Dishes"][1])**2)**.5 - big[t][2] - big["Dishes"][2] for t in big if t != "Dishes")
            check(f"{w}: a held ball grows and pushes the others, released early it stays", big["Dishes"][2] > r * 1.08 and gap > -3 and len(s.js(BALL)) == 4 and s.g.locator("#dy.on").count() == 1, (r, big, gap))
            x, y, r = s.js(BALL)["Dishes"]; s.down(x, y); s.wait(1500); s.up(); s.wait(900)
            check(f"{w}: held to the end it is done and leaves", s.js(ORDER) == ["Bread", "Report", "Lamp"] and s.js("T.N.get('c').d>0") and len(s.js(DOTS)) == 3, s.js(ORDER))
            x, y, r = s.js(BALL)["Lamp"]; s.tap(x, y); s.wait(1500)
            check(f"{w}: a tap finds the ball on the map, even deep inside; the row stays if there is room", s.g.locator("#dy.on").count() == (0 if phone else 1) and s.g.input_value("#ct") == "Lamp" and  "Deep" in s.g.get_attribute("#field", "aria-label"), s.g.get_attribute("#field", "aria-label"))
            s.press("[data-a=day]"); s.wait(400); check(f"{w}: taken off today", len(s.js(DOTS)) == 2); s.press("[data-a=day]"); s.wait(400)
            check(f"{w}: and back at the end", s.js("T.N.get('d').q") > s.js("Math.max(T.N.get('e').q,T.N.get('a').q)"))
            s.press("[data-a=close]"); s.wait(300)
            if not phone: s.press("#db"); s.wait(500)
            check(f"{w}: closed, nothing is left of the row", s.g.locator("#dy.on").count() == 0 and s.g.locator(".dq").count() == 0 and s.g.locator("#dy").bounding_box()["width"] == s.g.locator("#dy").bounding_box()["height"])
            s.press("#db"); s.wait(700); s.press("#db"); s.wait(60); s.press("#db"); s.wait(1200); check(f"{w}: quick closing and opening", len(s.js(BALL)) == 3 and s.js(ORDER) == ["Bread", "Report", "Lamp"], s.js(ORDER))
            s.wait(500); s.g.reload(); s.wait(3500); check(f"{w}: the order survives a reload", s.js(DOTS) == ["var(--ink)", "#17a85a", "#9468ff"], s.js(DOTS))
            s.press("#db"); s.wait(800)
            for t in ("Bread", "Report", "Lamp"):
                x, y, r = s.js(BALL)[t]; s.down(x, y); s.wait(1500); s.up(); s.wait(700)
            check(f"{w}: all done", "All done" in s.g.inner_text("#dt") and s.js("[...T.N.values()].filter(n=>n.d).length") == 5, s.g.inner_text("#dt"))
            # opening and closing: one clock for everything, whatever the frame rate
            s = Screen(b, phone, MANY if phone else MAP, wait=4000); c = s.g.context.new_cdp_session(s.g); times = []; high = s.g.locator("#dy").bounding_box()["height"]
            for rate in (1, 6):
                c.send("Emulation.setCPUThrottlingRate", {"rate": rate})
                for k in range(4):
                    s.js(REC); s.wait(900); s.js("window.RUN=0"); s.wait(60); L = s.js("LOG"); last = L[-1]; times.append(max([q[0] for q in L if abs(q[1] - last[1]) > 1], default=0))
                    check(f"{w}, cpu/{rate}: the row and the button are equally high, the balls stay inside and leave with it", all(abs(q[3] - high) < .5 for q in L) and min(q[2] for q in L) >= -1 and (k % 2 == 0 or not last[4]), [q for q in L if q[2] < -1][:3])
            check(f"{w}: it takes the same time on a slow computer", max(times) < 330 and max(times) - min(times) < 130, times); c.send("Emulation.setCPUThrottlingRate", {"rate": 1})
            s.press("#db"); s.wait(70); s.press("#db"); s.wait(50); s.press("#db"); s.wait(700); check(f"{w}: turned back halfway it still ends well", s.g.locator("#dy.on").count() == 1 and s.js("Math.min(...[...document.querySelectorAll('.dq:not(.in)')].map(e=>e.getBoundingClientRect().width))") > 48)
            # the ball is under the finger from the first pixels
            t = "t1" if phone else "Dishes"; x, y, _ = s.js(BALL)[t]; s.down(x, y); s.wait(60); lag = []
            for k in range(1, 9): s.move(x + k * 6, y); s.wait(34); lag.append(round(x + k * 6 - s.js(BALL)[t][0], 1))
            s.up(); check(f"{w}: a dragged ball does not lag", max(lag[3:]) < 3, lag); s.wait(300)
            # more balls than places
            s = Screen(b, phone, MANY, wait=4000); s.js(WATCH); s.press("#db"); s.wait(1200); fast = s.js("window.STILL")
            check(f"{w}: the row is out in under 0.4 s", 0 < fast < 400, fast)
            seen = "[...document.querySelectorAll('.dq:not(.in)')].sort((a,b)=>a.getBoundingClientRect().x-b.getBoundingClientRect().x).map(e=>+e.title.slice(1))"
            A = s.js(seen); n = len(A); check(f"{w}: the first ones are out, the rest wait in the button", A == list(range(n)) and 3 <= n < 14 and s.g.locator(".dq.in").count() == 14 - n and s.g.locator("#dp.on").count() == 0, A)
            r = s.g.locator("#dr").bounding_box(); s.down(r["x"] + 20, r["y"] + r["height"] / 2); s.wait(40); s.move(r["x"] + r["width"] * .55, r["y"] + 8); s.wait(60); s.up(); s.wait(500); B = s.js(seen)
            check(f"{w}: the slider brings the next ones out", len(B) == n and B[0] > 0 and B == list(range(B[0], B[0] + n)) and s.g.inner_text("#dp") == f"+{B[0]}", (B, s.g.inner_text("#dp")))
            s.press("#dp"); s.wait(500); C = s.js(seen); check(f"{w}: the yellow one brings them back", C[0] == max(0, B[0] - n), C)
            for _ in range(9): s.press("#dp") if s.g.locator("#dp.on").count() else None; s.wait(200)
            if not phone: s.g.mouse.move(r["x"] + 60, r["y"] - 30); s.g.mouse.wheel(0, 2000); s.wait(600); check(f"{w}: the wheel turns it to the end", s.js(seen)[-1] == 13 and s.g.locator(".dq.in").count() == 14 - n); s.g.mouse.wheel(0, -3000); s.wait(600)
            x, y, _ = s.js(BALL)["t0"]; s.down(x, y); s.wait(30); box = s.g.locator("#dy").bounding_box()
            for k in range(8): s.move(x + (box["x"] + box["width"] - 70 - x) * k / 7, y); s.wait(25)
            s.wait(3200); s.up(); s.wait(600); check(f"{w}: a ball held at the edge travels to the very end", s.js("T.N.get('t0').q") == 14, s.js("T.N.get('t0').q"))
            s.press("#db"); s.wait(500); s.press("#se"); s.wait(300); s.js("document.getElementById('dv').scrollIntoView({block:'center'})"); q = s.g.locator("#dv").bounding_box(); s.tap(q["x"] + 4, q["y"] + q["height"] / 2); s.wait(200)
            check(f"{w}: the speed is set in Settings", s.js("[document.getElementById('dv').value,localStorage.getItem('task-map-dayv')]") == ["50", "50"]); s.press("#sx"); s.wait(200)
            s.js(WATCH); s.press("#db"); s.wait(1800); slow = s.js("window.STILL"); check(f"{w}: and it changes the speed", slow > fast * 1.5, (fast, slow))
        b.close()
    finish()
