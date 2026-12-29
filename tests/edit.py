"""The text of a task is edited in its card on the field: the ball, the list and the saved copy follow; nothing is lost by accident."""
from playwright.sync_api import sync_playwright
from common import Screen, check, finish, seed

MAP = seed(("g", "Essay", "", 1), ("a", "Books", "g", 0), ("x", "Bread", "", 0), ("y", "Milk", "", 0))
TEXT = "id=>T.N.get(id).t"
KEPT = "id=>JSON.parse(localStorage.getItem('task-map-local')).find(n=>n.id===id).t"
FOCUS = "document.activeElement&&document.activeElement.id"

if __name__ == "__main__":
    with sync_playwright() as p:
        b = p.chromium.launch()
        for phone in (False, True):
            w = "phone" if phone else "laptop"; s = Screen(b, phone, MAP, wait=4000)
            x, y, r = s.spot("Bread"); s.tap(x, y); s.wait(500)
            check(f"{w}: a tap opens the card and does not start typing", s.g.is_visible("#ct") and s.g.input_value("#ct") == "Bread" and s.js(FOCUS) != "ct")
            s.press("#ct"); s.g.keyboard.press("End"); s.g.keyboard.type(" and butter"); s.wait(700)
            check(f"{w}: the ball, the list and the saved copy follow", s.js(TEXT, "x") == "Bread and butter" and s.js(KEPT, "x") == "Bread and butter" and s.js("[...document.querySelectorAll('#rows textarea')].some(a=>a.value==='Bread and butter')"))
            s.g.screenshot(path=f"/tmp/edit_{w}.png")
            s.g.keyboard.press("Enter"); s.wait(200); check(f"{w}: Enter finishes, the card stays", s.js(FOCUS) != "ct" and s.g.is_visible("#ct") and "\n" not in s.js(TEXT, "x"))
            s.press("#ct"); s.g.keyboard.press("ControlOrMeta+a"); s.g.keyboard.press("Backspace"); s.wait(600); s.g.keyboard.press("Escape"); s.wait(700)
            check(f"{w}: an emptied text comes back", s.js(TEXT, "x") == "Bread and butter" and s.js(KEPT, "x") == "Bread and butter")
            s.press("#un"); s.wait(700); check(f"{w}: one undo returns the old text", s.js(TEXT, "x") == "Bread", s.js(TEXT, "x"))
            x, y, r = s.spot("Bread")
            if not s.g.is_visible("#ct"): s.tap(x, y); s.wait(500)
            s.press("#ct"); s.g.keyboard.press("End"); s.g.keyboard.type("!"); s.press("[data-a=day]"); s.wait(700)
            check(f"{w}: a button right after typing keeps the text", s.js(TEXT, "x") == "Bread!" and s.js("T.N.get('x').s") == 1)
            s.press("#ct"); s.g.keyboard.press("ControlOrMeta+a"); s.g.keyboard.type("Tea"); x, y, r = s.spot("Milk"); s.tap(x, y); s.wait(700)
            check(f"{w}: another ball while typing", s.js(TEXT, "x") == "Tea" and s.g.input_value("#ct") == "Milk" and s.js(TEXT, "y") == "Milk")
            s.press("[data-a=close]"); s.wait(700); x, y, r = s.spot("Milk"); s.tap(x, y); s.wait(90); s.tap(x, y); s.wait(300)
            check(f"{w}: two quick taps go straight to the text", s.js(FOCUS) == "ct" and s.js("!T.N.get('y').d")); s.g.keyboard.type(" 2"); s.wait(700)
            check(f"{w}: typing goes to the end", s.js(TEXT, "y") == "Milk 2"); s.g.keyboard.press("Enter")
            s.wait(500); x, y, r = s.spot("Milk 2"); s.tap(x, y); s.wait(400); check(f"{w}: a slow second tap closes the card", not s.g.is_visible("#card"))
            long = "A very long text of a task that does not fit into one line of the card while it is being edited, " * 2
            s.tap(*s.spot("Milk 2")[:2]); s.wait(400); s.g.fill("#ct", long); s.wait(300)
            check(f"{w}: a long text gets several lines", s.js("(()=>{const a=document.getElementById('ct');return a.clientHeight})()") > 90)
            s.g.screenshot(path=f"/tmp/long_{w}.png"); s.g.fill("#ct", "Milk"); s.wait(700)
            s.g.reload(); s.wait(3000); check(f"{w}: still there after a reload", s.js(TEXT, "x") == "Tea" and s.js(TEXT, "y") == "Milk")
        b.close()
    finish()
