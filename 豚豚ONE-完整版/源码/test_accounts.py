"""Real FastAPI application with separate clients, throwaway SQLite and fake model."""
from contextlib import ExitStack
from pathlib import Path
import secrets
from tempfile import TemporaryDirectory
import threading
import time
from unittest import TestCase

from fastapi.testclient import TestClient
from server import create_app

ORIGIN = "http://127.0.0.1:8130"
INVITE = "周六晚上七点在星湖书店见面，每人预算40元，讨论如何安排读书分享会。再发个定位。"


class Rehearsal:
    enabled = True

    def __init__(self):
        self.calls = []
        self.wait = threading.Event()
        self.signal = threading.Event()
        self.wait.set()

    def turn(self, data):
        self.calls.append(data)
        return {"text":"可以先交换书单，再轮流分享一段读书心得。", "requests":[], "ready":False}

    def minutes(self, data):
        self.calls.append(data)
        return "备选流程：先交换书单，再轮流分享心得。"

    def assistant(self, text, history, me):
        self.signal.set()
        self.wait.wait(3)
        return "已将爱好和楼栋设为保密。", ["hobby","building"]


class Accounts(TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.pw = secrets.token_urlsafe(18)
        self.path = Path(self.temp.name)/"users.sqlite"
        self.model = Rehearsal()
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.boot()

    def boot(self, invite=""):
        self.app = create_app(self.path,self.model,invite=invite)
        self.a = self.stack.enter_context(TestClient(self.app,base_url=ORIGIN))
        self.b = self.another()
        self.app.state.core.rooms._interval = .01

    def another(self):
        client = TestClient(self.app,base_url=ORIGIN)
        self.stack.callback(client.close)
        return client

    def call(self, client, action, status=200, **data):
        res = client.post("/api/"+action,json=data)
        self.assertEqual(res.status_code,status,(action,res.text))
        if status==200:
            self.assertTrue(res.json()["ok"])
        return res.json()

    def state(self, client):
        return client.get("/api/state").json()

    def signup(self, client, name, **more):
        self.call(client,"register",handle=name,nick=name,bot="同名同伴",password=self.pw,**more)
        return self.state(client)["me"]["id"]

    def pair(self):
        a = self.signup(self.a,"first")
        b = self.signup(self.b,"second")
        self.call(self.a,"friend/request",handle="SECOND")
        self.call(self.b,"friend/accept",uid=a)
        return a,b

    def test_site_and_origin(self):
        for asset in ["server.py","model_key.py","accounts.sqlite","api/docs",".env","openapi.json"]:
            self.assertEqual(self.a.get("/"+asset).status_code,404)
        for headers in [{"Origin":"https://unrelated.invalid"},{"Host":"other.invalid"},
                        {"Sec-Fetch-Site":"cross-site"}]:
            self.assertEqual(self.a.get("/api/state",headers=headers).status_code,403)
        self.assertEqual(self.a.post("/api/login",content="{}").status_code,415)
        self.assertEqual(self.a.post("/api/login",json=dict(body="x"*17000)).status_code,413)
        self.call(self.a,"room/start",401,users=["unknown"])
        self.assertIsNone(self.state(self.a)["me"])

    def test_https_invitation_gate_and_host_cookie(self):
        self.stack.close()
        origin = "https://tuntun.example.invalid"
        app = create_app(self.path, self.model, origin=origin, invite="local-only-test")
        with TestClient(app, base_url=origin) as site:
            self.assertTrue(self.state(site)["inviteRequired"])
            response = site.post("/api/register",json=dict(
                invite="local-only-test",handle="river",nick="白帆",password=self.pw))
            self.assertEqual(response.status_code,200)
            cookie=response.headers["set-cookie"].lower()
            self.assertTrue(cookie.startswith("__host-tuntun=") and "secure" in cookie)
            self.assertEqual(self.state(site)["me"]["handle"],"river")
            self.assertNotIn("local-only-test",str(self.state(site)))

    def test_unconfigured_model_no_fake_chat_or_privacy_changes(self):
        self.signup(self.a,"first")
        self.app.state.core.enabled=False
        before=self.state(self.a)
        self.call(self.a,"assistant",400,text="请隐藏所有信息。")
        self.assertEqual(before,self.state(self.a))
        self.assertFalse(self.model.signal.is_set())

    def test_quota_survives_restart(self):
        self.signup(self.a,"first")
        self.app.state.core.daily=1
        self.call(self.a,"assistant",text="把爱好和楼栋隐藏")
        self.stack.close()
        self.boot()
        self.app.state.core.daily=1
        self.call(self.a,"login",handle="first",password=self.pw)
        self.call(self.a,"assistant",429,text="再提问一次")
        self.assertEqual(len(self.state(self.a)["assistant"]),2)

    def test_invitation_and_logout(self):
        self.stack.close()
        self.boot("joinonly")
        self.assertTrue(self.state(self.a)["inviteRequired"])
        self.call(self.a,"register",400,handle="first",nick="first",password=self.pw)
        res = self.a.post("/api/register",json=dict(handle="first",nick="first",password=self.pw,invite="joinonly"))
        self.assertEqual(res.status_code,200)
        for flag in ("httponly","samesite=strict"):
            self.assertIn(flag,res.headers["set-cookie"].lower())
        me = self.state(self.a)["me"]
        self.assertNotIn(self.pw,str(me))
        self.assertNotIn("salt",me)
        self.assertNotIn("digest",me)
        self.call(self.b,"register",400,handle="FIRST",nick="first",password=self.pw,invite="joinonly")
        self.call(self.a,"logout")
        self.assertIsNone(self.state(self.a)["me"])
        self.call(self.a,"login",400,handle="first",password="wrong-password")
        self.call(self.a,"login",handle="FIRST",password=self.pw)
        self.assertEqual(self.state(self.a)["me"],me)

    def test_password_rotation_invalidates_other_clients_and_old_password(self):
        self.signup(self.a,"first")
        self.call(self.b,"login",handle="first",password=self.pw)
        newpw=secrets.token_urlsafe(18)
        self.call(self.a,"password",oldPassword=self.pw,newPassword=newpw)
        self.assertIsNone(self.state(self.b)["me"])
        self.assertIsNotNone(self.state(self.a)["me"])
        self.call(self.b,"login",400,handle="first",password=self.pw)
        self.call(self.b,"login",handle="first",password=newpw)

    def test_private_data_and_assistant_do_not_cross_accounts(self):
        a=self.signup(self.a,"first")
        b=self.signup(self.b,"second")
        owner=self.state(self.a)["me"]
        owner["profile"]["hobby"].update(mode="public",value="折纸")
        owner["profile"]["building"].update(mode="ask",value="星光苑")
        owner["profile"]["phone"]["value"]="私有标识甲"
        self.call(self.a,"settings",**owner)
        self.call(self.a,"settings",409,**owner)
        self.call(self.a,"friend/request",handle="second")
        self.assertEqual(self.state(self.b)["friends"][0]["public"],{})
        self.call(self.a,"friend/accept",400,uid=b)
        self.call(self.b,"friend/accept",uid=a)
        self.assertEqual(self.state(self.b)["friends"][0]["public"],dict(hobby="折纸"))
        forged=self.state(self.a)["me"]
        forged["profile"]["phone"]["mode"]="public"
        self.call(self.a,"settings",400,**forged)
        self.call(self.a,"assistant",text="把爱好和楼栋都隐藏")
        other=self.state(self.b)
        self.assertNotIn("私有标识甲",str(other))
        self.assertFalse(other["friends"][0]["public"] or other["assistant"])
        self.assertEqual(len(self.state(self.a)["assistant"]),2)
        self.call(self.a,"assistant/clear")
        self.assertEqual(self.state(self.a)["assistant"],[])

    def test_personal_chat_persists_after_restart_and_unfriend(self):
        a,b=self.pair()
        rid=self.call(self.a,"room/start",mode="chat",users=[b])["id"]
        self.assertEqual(self.call(self.b,"room/start",mode="chat",users=[a])["id"],rid)
        self.call(self.a,"room/say",id=rid,text="想一起看这本书吗？")
        self.assertEqual(self.state(self.b)["rooms"][0]["messages"][0]["sender"],a)
        self.stack.close()
        self.boot()
        self.call(self.b,"login",handle="second",password=self.pw)
        self.call(self.a,"login",handle="first",password=self.pw)
        self.assertEqual(self.state(self.b)["rooms"][0]["messages"][0]["text"],"想一起看这本书吗？")
        self.call(self.b,"friend/block",uid=a)
        self.call(self.a,"room/say",400,id=rid,text="后来呢")
        self.call(self.a,"friend/request",400,handle="second")
        self.call(self.b,"friend/unblock",uid=a)
        self.assertFalse(self.state(self.a)["friends"])
        self.assertEqual(self.state(self.b)["rooms"][0]["status"],"ended")
        self.assertFalse(self.model.calls)

    def test_unauthorized_user_and_forged_identity(self):
        a,b=self.pair()
        c=self.another()
        outsider=self.signup(c,"third")
        res=self.a.post("/api/friend/block",json={"uid":b},headers={"X-Tuntun-User":outsider})
        self.assertEqual(res.status_code,409)
        rid=self.call(self.a,"room/start",mode="meeting",topic=INVITE,users=[b],limit=3)["id"]
        for action in ("accept","pause","say","end","retry","decide"):
            self.call(c,"room/"+action,400,id=rid,uid=b,sender=b,approve=True,text="插话")
        self.assertEqual(self.state(c)["rooms"],[])
        self.assertEqual(self.state(self.b)["rooms"][0]["status"],"inviting")
        self.assertFalse(self.model.calls)
        self.call(self.b,"room/decline",id=rid)
        self.assertEqual(self.state(self.a)["rooms"][0]["turn"],0)

    def test_owner_approvals_are_not_transferable(self):
        a,b=self.pair()
        rid=self.call(self.a,"room/start",mode="meeting",topic=INVITE,users=[b],limit=3)["id"]
        self.call(self.b,"room/accept",id=rid)
        def until(status):
            for _ in range(100):
                row=self.state(self.a)["rooms"][0]
                if row["status"]==status:
                    return row
                time.sleep(.015)
            self.fail(row["status"])
        one=until("waiting")["tickets"]
        two=self.state(self.b)["rooms"][0]["tickets"]
        self.assertEqual({t["kind"] for t in one},{"pay","meet","location"})
        self.assertEqual(len(two),3)
        self.assertNotIn(two[0]["id"],str(self.state(self.a)))
        self.call(self.a,"room/decide",400,id=rid,ticket=two[0]["id"],approve=True,uid=b)
        for t in one:
            self.call(self.a,"room/decide",id=rid,ticket=t["id"],approve=t["kind"]=="meet")
        self.assertEqual(self.state(self.b)["rooms"][0]["decisions"],[])
        self.assertEqual(until("waiting")["turn"],1)
        for t in two:
            self.call(self.b,"room/decide",id=rid,ticket=t["id"],approve=t["kind"]!="location")
        self.assertTrue(until("ended")["summary"])
        self.assertIn("pay",self.model.calls[-1]["closed"])
        self.assertNotIn("first",str(self.model.calls))
        self.assertNotIn("second",str(self.model.calls))

    def test_message_limit_and_sensitive_topics(self):
        a,b=self.pair()
        me=self.state(self.b)["me"]
        me.update(rate=1,topics=["敏感示例"])
        self.call(self.b,"settings",**me)
        rid=self.call(self.a,"room/start",mode="chat",users=[b])["id"]
        self.call(self.a,"room/say",400,id=rid,text="敏感示例")
        self.call(self.a,"room/say",id=rid,text="今天读书吗")
        self.call(self.a,"room/say",429,id=rid,text="再来一条")
        self.assertEqual(len(self.state(self.b)["rooms"][0]["messages"]),1)

    def test_stale_model_cannot_overwrite_new_settings(self):
        uid=self.signup(self.a,"first")
        me=self.state(self.a)["me"]
        me["profile"]["hobby"].update(mode="public",value="画画")
        self.call(self.a,"settings",**me)
        self.model.wait.clear()
        other=self.another()
        self.call(other,"login",handle="first",password=self.pw)
        result=[]
        worker=threading.Thread(target=lambda:result.append(other.post("/api/assistant",json={"text":"隐藏爱好"}).status_code))
        worker.start()
        try:
            self.assertTrue(self.model.signal.wait(2))
            now=self.state(self.a)["me"]
            now["style"]="热情好客"
            self.call(self.a,"settings",**now)
        finally:
            self.model.wait.set()
            worker.join(3)
        self.assertEqual(result,[409])
        self.assertFalse(self.state(self.a)["assistant"])
        self.assertEqual(self.state(self.a)["me"]["profile"]["hobby"]["mode"],"public")
