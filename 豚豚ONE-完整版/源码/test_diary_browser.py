"""Optional end-to-end #16 check. Run directly; never uses the live database."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import secrets
import struct
import time


def verify(out=None):
    from playwright.sync_api import sync_playwright
    from qa_plus import site

    errors = []
    with TemporaryDirectory() as tmp, site(tmp, demo=False) as origin, sync_playwright() as pw:
        paths = [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                 r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"]
        browser = pw.chromium.launch(executable_path=next((x for x in paths if Path(x).is_file()), None))

        def state(p):
            return p.request.get(origin+"/api/plus").json()

        def post(p, action, **payload):
            uid = (state(p).get("me") or {}).get("id", "")
            r = p.request.post(origin+"/api/"+action, headers={"X-Tuntun-User":uid}, data=payload)
            assert r.ok, (action, r.text())
            return r.json()

        def signup(name):
            p = browser.new_page(viewport=dict(width=1280, height=920), locale="zh-CN")
            p.on("pageerror", lambda e: errors.append(str(e)))
            p.on("dialog", lambda d: d.accept())
            p.set_default_timeout(8500)
            post(p, "register", handle=name, nick=name, password=secrets.token_urlsafe(18))
            return p

        def png(p, example=None):
            with p.expect_download() as dl:
                p.click("[data-dy=card]")
            file = dl.value.path()
            if out and example:
                out.mkdir(parents=True, exist_ok=True)
                file = out / (f"日记样例{example:02}-" + dl.value.suggested_filename)
                dl.value.save_as(file)
            raw = file.read_bytes()
            assert raw.startswith(b"\x89PNG") and struct.unpack(">II",raw[16:24]) == (1080,1440)

        a, b, other = map(signup, ["river", "boat", "sunshine"])
        post(b, "dispatch/prefs", building="商店", available=True, minimum=1)
        deadline = int(time.time()) + 3600
        entry = post(a, "escrow/create", title="带饭", detail="一份鸡腿饭", pickup="商店",
                     dropoff="图书馆", deadline=deadline, points=7, key="test", spend=True, share=True)
        oid = entry["id"]
        entry = post(b, "escrow/claim", id=oid, rev=entry["rev"], wave=1, points=8,
                     deadline=deadline+120, dropoff="体育馆", meet=True, share=True)
        assert state(a)["diary"]["stories"] == []
        for action, p in [("accept",a),("pickup",b),("arrive",b),("receive",a),("release",a)]:
            entry = post(p, "escrow/"+action, id=oid, rev=entry["rev"], meet=True, spend=True, share=True)
        for p in (a, b):
            assert not state(p)["diary"]["stories"][0]["chapter"]
            p.goto(origin+"/#diary/story/"+oid)
            p.click("[data-dy=story]")
            p.wait_for_selector("[data-dy=card]:enabled")
            assert "提出调整积分、时间、交接点" in p.locator(".dy-track").inner_text()
            assert p.locator(".dy-track li").count() == 8
        png(a)
        assert "我的豚豚 · 调整提议" in b.locator(".dy-track").inner_text()
        assert state(other)["diary"]["stories"] == []
        print("PASS order / three changed terms / consent / both perspectives / PNG / access")

        post(a, "credit/rate", id=oid, stars=[5,4,5,5], text="互评私密文字")
        assert not state(a)["diary"]["stories"][0]["changed"]
        post(b, "credit/rate", id=oid, stars=[5,5,5,5], text="互评另一方私密文字")
        assert state(a)["diary"]["stories"][0]["changed"]
        a.reload()
        a.wait_for_selector(".dy-changed")
        a.click("[data-dy=renew]")
        a.wait_for_function("()=>document.querySelectorAll('.dy-track li').length===9")
        for secret in ["互评私密文字","互评另一方私密文字","体育馆","鸡腿饭","图书馆","商店"]:
            assert secret not in a.locator(".dy-spread").inner_text()
        a.click("[data-dy=unstory]")
        a.wait_for_selector(".dy-samples")
        assert not state(a)["diary"]["stories"][0]["chapter"] and state(b)["diary"]["stories"][0]["chapter"]
        print("PASS blind review / publication / refresh consent / independent removal")

        for i in (1,2,3):
            a.goto(origin+"/#diary/story/sample-"+str(i))
            a.wait_for_selector("[data-dy=card]:enabled")
            assert a.locator(".dy-track li").count() >= 8
            png(a, i)
        print("PASS three anonymous sample cards (1080 x 1440 PNG)")
        for width in [1440,390,320]:
            a.set_viewport_size(dict(width=width, height=860))
            for route, sel in [("diary",".dy-logbook"),("diary/pet","[data-scene]"),
                               ("diary/story",".dy-samples"),("diary/story/sample-2","[data-dy=card]:enabled")]:
                a.goto(origin+"/#"+route)
                a.wait_for_selector(sel)
                assert a.evaluate("document.body.scrollWidth<=innerWidth+1"), (route, width)
        assert not errors, errors
        browser.close()
        print("PASS widths 1440 / 390 / 320, no page errors")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export", type=Path, help="Save all three PNG examples here")
    verify(parser.parse_args().export)
