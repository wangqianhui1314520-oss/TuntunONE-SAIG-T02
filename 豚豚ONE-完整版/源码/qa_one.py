"""Isolated three-window UI walk-through with a mock DeepSeek transport."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright, expect
from qa_plus import site
from qa_users import wait_until


def run(out):
    errors=[]
    shots=set()
    with TemporaryDirectory() as tmp, sync_playwright() as pw, site(tmp) as origin:
        choices=[Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")]
        browser=pw.chromium.launch(executable_path=next((str(f) for f in choices if f.is_file()),None))
        def new(handle="xiaoman",width=1440):
            p=browser.new_page(viewport=dict(width=width,height=970),locale="zh-CN")
            p.set_default_timeout(7200)
            p.on("pageerror",lambda e: errors.append(str(e)))
            p.on("dialog",lambda d:d.accept())
            login(p,handle)
            return p

        def login(p,h):
            assert p.request.post(origin+"/api/demo",data={"handle":h}).ok

        def see(p,route):
            p.goto(origin+"/#"+route)
            p.reload()
            p.wait_for_selector("#tt-page")
            p.wait_for_function("!!document.querySelector('#tt-page')?.childElementCount")
            if route=="credit/lab/ring":
                p.wait_for_selector(".cr-example[open]")
            if route.startswith("diary/story/sample"):
                p.wait_for_selector("[data-dy=card]:enabled")

        def state(p):
            return p.request.get(origin+"/api/plus").json()

        def snap(p,num):
            p.wait_for_timeout(180)
            assert not errors, errors
            assert p.evaluate("document.body.scrollWidth<=innerWidth+1"), (num,p.url,p.evaluate("document.body.scrollWidth"))
            shots.add(num)
            if out:
                dst=out/(num+".png")
                dst.parent.mkdir(parents=True,exist_ok=True)
                p.mouse.move(0,0)
                p.screenshot(path=dst,animations="disabled",full_page=True,style="#tt-toast {display:none!important}")
                assert dst.read_bytes()[:4]==b"\x89PNG"

        def post(p,path,sel):
            with p.expect_response("**/api/"+path) as res:
                p.locator(sel).first.click()
            assert res.value.ok, (path,res.value.text())
            p.wait_for_timeout(120)
            return res.value.json()

        def approve(p,sel):
            for item in p.locator(sel+" input[type=checkbox][required]").all():
                item.check()

        a,b,c,z=new(),new("ahe"),new("yuanli"),new("yun")
        see(a,"judge")
        snap(a,"qa/judge")
        see(a,"home")
        snap(a,"11/01")
        see(a,"lab/roster")
        snap(a,"15/01")
        see(a,"guard/settings")
        snap(a,"12/01")
        see(b,"guard/probes")
        b.click('[data-one=probe]')
        r=post(b,"guard/send","[data-form=send] [type=submit]")
        assert "保护" in r["answer"]
        snap(b,"12/02")
        b.click("[data-one=tri]")
        snap(b,"12/03")
        post(b,"guard/send","[data-form=send] [type=submit]")
        see(a,"guard")
        expect(a.locator("[data-one=yes]")).to_have_count(3)
        snap(a,"12/04")
        for k in ("no","yes","no"):
            post(a,"guard/decide","[data-one="+k+"]")
        see(b,"guard")
        snap(b,"12/05")
        replies=state(b)['guard']['requests'][0]['replies']
        assert "见面" in replies[1] and all("未同意" in replies[i] for i in [0,2])
        print("PASS visitor deny / 3 approvals independently decided",flush=True)
        see(a,"lab")
        a.click("[data-one=cases]")
        snap(a,"15/02")
        dispatch=post(a,"dispatch/run","[data-form=run] [type=submit]")
        a.wait_for_selector(".one-kpis")
        snap(a,"15/03")
        assert dispatch['maxContacts']<=3 and len(dispatch['results'])==10
        print("LAB ten fictional requests / solved=%d mean=%s max=%d"%(dispatch["solved"],dispatch["avg"],dispatch["maxContacts"]),flush=True)

        def create(short=False):
            see(a,"escrow/new")
            a.click("[data-one=example]")
            r=post(a,"dispatch/parse","[data-form=parse] [type=submit]")
            assert r["points"]==6 and not r["missing"],r
            managed=state(a)["pilot"]
            assert managed["managed"] and managed["configured"] and managed["mode"]=="online"
            assert r["source"]=="online" and r["model"]==managed["model"]
            expect(a.locator("#parse-hint[data-state=ready]")).to_contain_text("DeepSeek")
            if short:
                a.check("[name=short]")
            approve(a,"[data-kind=create]")
            if not short:
                snap(a,"11/02")
            oid=post(a,"escrow/create","[data-kind=create] button")["id"]
            a.wait_for_selector(".es-detail")
            return oid
        before=state(a)["escrow"]["wallet"]
        expiry=create(True)
        oid=create()
        def order(p,id=oid):
            return next(o for o in state(p)["escrow"]["orders"] if o["id"]==id)
        sends=order(a)["a2a"]["sends"]
        eligible=[u for u in sends if u['state']=='waiting']
        assert 2<=len(eligible)<=3, sends
        login(b,eligible[0]['handle'])
        login(c,eligible[1]['handle'])
        url="escrow/"+oid
        see(a,url)
        snap(a,"11/03")
        see(c,url)
        snap(c,"15/04")
        see(b,url)
        def do(p,k,shot="",edit=None):
            see(p,url)
            p.click("[data-es="+k+"]")
            form=".es-confirm"
            if edit:
                edit(p)
            approve(p,form)
            if shot:
                snap(p,shot)
            return post(p,"escrow/"+k,form+" button:first-child")
        do(b,"claim","11/04",lambda p:p.fill(".es-confirm input[name=points]","8"))
        assert oid not in [o["id"] for o in state(c)["escrow"]["orders"]]
        see(a,url)
        snap(a,"15/05")
        do(a,"accept","11/05")
        assert order(a)["points"]==8
        do(b,"pickup")
        do(b,"arrive")
        do(a,"receive")
        do(a,"release","13/01")
        print("PASS 3 live sessions / 6 -> 8 / acceptance stops others / explicit release",flush=True)
        for i,p in enumerate([a,b]):
            see(p,"credit/rate/"+oid)
            for idx in range(4):
                p.locator('[name=star'+str(idx)+'][value="5"]').locator('..').click()
            p.fill("textarea[name=text]",["交接很顺利，多谢啦。","沟通清楚，安排合理。"][i])
            if i==0:
                snap(p,"14/01")
            else:
                assert "交接很顺利" not in str(state(p))
            post(p,"credit/rate","form[data-cr=rate] button[type=submit]")
        for i,route in enumerate(["history","log","rules","lab/ring"],start=2):
            see(a,"credit/"+route)
            snap(a,"14/%02d"%i)
        assert state(a)['credit']['lab']['total']==500
        for i,route in enumerate(["pet","story","story/sample-1","story/sample-2"],start=1):
            see(a,"diary/"+route)
            snap(a,"16/%02d"%i)
        see(a,"diary/story/"+oid)
        post(a,"diary/story","[data-dy=story]")
        a.wait_for_selector("[data-dy=card]:enabled")
        snap(a,"16/05")
        assert a.locator(".dy-track li").count()==9
        with a.expect_download() as dl:
            a.click("[data-dy=card]")
        assert dl.value.path().read_bytes()[:4]==b"\x89PNG"
        print("PASS blind mutual review / 500 simulation / 9 real diary steps / PNG",flush=True)
        wait_until(lambda:order(a,expiry)["status"]=="expired",timeout=21)
        see(a,"escrow/"+expiry)
        snap(a,"13/02")
        see(a,"escrow/wallet")
        snap(a,"13/03")
        assert state(a)["escrow"]["wallet"]==dict(available=before["available"]-8,frozen=before["frozen"])
        dispute=next(o for o in state(z)["escrow"]["orders"] if o["status"]=="disputed")
        see(z,"escrow/"+dispute["id"])
        z.click("[data-es=resolve]")
        z.fill("[name=paid]","2")
        z.fill("[name=note]","核对双方记录后，按已确认的实际交接情况分配。")
        snap(z,"13/04")
        post(z,"escrow/resolve",".es-confirm button:first-child")
        see(z,"escrow/admin")
        snap(z,"13/05")
        assert state(z)["escrow"]["audit"]["ok"]
        print("PASS 15s expiry / split mediation / audit difference=0",flush=True)
        for route in ("judge","escrow/new",url,"guard/settings","guard","lab","lab/roster","diary/story/"+oid,"escrow/wallet","credit/lab/ring"):
            a.set_viewport_size(dict(width=390,height=844))
            see(a,route)
            snap(a,"qa/mobile-"+route.partition("/")[0]+"-"+route.split('/')[-1][:5].replace(oid[:5],"done"))
        assert not errors,errors
        for n in range(11,17):
            assert sum(i.startswith(str(n)+"/") for i in shots)==5
        print("PASS 6 x 5 desktop captures + 10 mobile routes / console errors=0")
        browser.close()

if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--capture",type=Path)
    run(cli.parse_args().capture)
