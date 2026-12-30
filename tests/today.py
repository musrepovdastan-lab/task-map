"""The round button in the corner and the slot of today's tasks: the right balls in the right order, reordering, finishing, finding on the map."""
from playwright.sync_api import sync_playwright
from common import Screen, check, finish, seed
import json, math

ROWS = [dict(id="g", t="Work", p="", o=0, k="g", c=4), dict(id="a", t="Report", p="g", o=0, s=1), dict(id="b", t="Later", p="g", o=1),
        dict(id="h", t="Home", p="", o=1, k="g", c=3), dict(id="c", t="Dishes", p="h", o=0, s=1), dict(id="i", t="Deep", p="h", o=1, k="g"), dict(id="d", t="Lamp", p="i", o=0, s=1),
        dict(id="e", t="Bread", p="", o=2, s=1), dict(id="f", t="Old", p="", o=3, s=1, d=5)]
ROWS = [dict(dict(d=0, s=0, due="", c=0), **r) for r in ROWS]
MAP = "if(!localStorage.getItem('task-map-local'))localStorage.setItem('task-map-local',%s);localStorage.setItem('task-map-tour','1');" % json.dumps(json.dumps(ROWS))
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
            q, d = s.g.locator("#qf").bounding_box(), s.g.locator("#db").bounding_box()
            check(f"{w}: the button does not cover the input", q["x"] + q["width"] <= d["x"] - 3, (q, d))
            s.press("#db"); s.wait(1500); P = s.js(BALL); box = s.g.locator("#dy").bounding_box()
            check(f"{w}: the slot holds exactly today", s.js(ORDER) == ["Report", "Dishes", "Lamp", "Bread"], s.js(ORDER))
            check(f"{w}: every ball is inside the slot", all(box["x"] < x - r and x + r < box["x"] + box["width"] and box["y"] < y - r and y + r < box["y"] + box["height"] for x, y, r in P.values()) and box["x"] >= 0, (P, box))
            drag(s, "Bread", "Report")
            check(f"{w}: dragging changes the order, the button and the saved copy follow", s.js(ORDER) == ["Bread", "Report", "Dishes", "Lamp"] and s.js(DOTS)[0] == "var(--ink)" and s.js(KEPT) == ["Bread", "Report", "Dishes", "Lamp"], (s.js(ORDER), s.js(DOTS), s.js(KEPT)))
            check(f"{w}: the order of the map itself did not change", s.js("[...T.N.values()].map(n=>n.o)") == [r["o"] for r in ROWS])
            x, y, r = s.js(BALL)["Dishes"]; s.down(x, y); s.wait(700); big = s.js(BALL); s.up(); s.wait(900)
            gap = min(((big[t][0] - big["Dishes"][0])**2 + (big[t][1] - big["Dishes"][1])**2)**.5 - big[t][2] - big["Dishes"][2] for t in big if t != "Dishes")
            check(f"{w}: a held ball grows and pushes the others, released early it stays", big["Dishes"][2] > r * 1.08 and gap > -3 and len(s.js(BALL)) == 4 and s.g.locator("#dy.on").count() == 1, (r, big, gap))
            x, y, r = s.js(BALL)["Dishes"]; s.down(x, y); s.wait(1500); s.up(); s.wait(900)
            check(f"{w}: held to the end it is done and leaves", s.js(ORDER) == ["Bread", "Report", "Lamp"] and s.js("T.N.get('c').d>0") and len(s.js(DOTS)) == 3, s.js(ORDER))
            x, y, r = s.js(BALL)["Lamp"]; s.tap(x, y); s.wait(1500)
            check(f"{w}: a tap finds the ball on the map, even deep inside", s.g.locator("#dy.on").count() == 0 and s.g.input_value("#ct") == "Lamp" and s.js(DOTS)[2] == "#9468ff" and "Deep" in s.g.get_attribute("#field", "aria-label"), s.g.get_attribute("#field", "aria-label"))
            s.press("[data-a=day]"); s.wait(400); check(f"{w}: taken off today", len(s.js(DOTS)) == 2); s.press("[data-a=day]"); s.wait(400)
            check(f"{w}: and back at the end", s.js("T.N.get('d').q") > s.js("Math.max(T.N.get('e').q,T.N.get('a').q)"))
            s.press("[data-a=close]"); s.wait(300); s.press("#db"); s.wait(900); s.tap(s.size[0] - 60, 330 if phone else 200); s.wait(700)
            check(f"{w}: a touch outside only closes it", s.g.locator("#dy.on").count() == 0 and not s.g.is_visible("#card") and s.g.locator(".dq").count() == 0)
            s.press("#db"); s.wait(700); s.press("#db"); s.wait(60); s.press("#db"); s.wait(1200); check(f"{w}: quick closing and opening", len(s.js(BALL)) == 3 and s.js(ORDER) == ["Bread", "Report", "Lamp"], s.js(ORDER))
            s.wait(500); s.g.reload(); s.wait(3500); check(f"{w}: the order survives a reload", s.js(DOTS) == ["var(--ink)", "#17a85a", "#9468ff"], s.js(DOTS))
            s.press("#db"); s.wait(800)
            for t in ("Bread", "Report", "Lamp"):
                x, y, r = s.js(BALL)[t]; s.down(x, y); s.wait(1500); s.up(); s.wait(700)
            check(f"{w}: all done", "All done" in s.g.inner_text("#dt") and s.js("[...T.N.values()].filter(n=>n.d).length") == 5, s.g.inner_text("#dt"))
        b.close()
    finish()
