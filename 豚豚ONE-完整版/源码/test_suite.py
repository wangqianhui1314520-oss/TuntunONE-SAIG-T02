"""Test boundaries between identity, virtual points, trust and personal AI."""
from contextlib import ExitStack
from pathlib import Path
import json
import time
import sqlite3
import secrets
from tempfile import TemporaryDirectory
from unittest import TestCase

from fastapi.testclient import TestClient
from server import create_app
from manage import manage
from user_model import UserModel

ORIGIN="http://127.0.0.1:8160"


class Integration(TestCase):
    def setUp(self):
        self.temp=TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name)/"plus.sqlite3"
        self.pw=secrets.token_urlsafe(12)
        self.sent=[]
        def fake(key,data,system,**kw):
            self.sent.append(json.loads(data))
            if "title" in system:
                return json.dumps(dict(title="日记草稿",entry="今天主人帮了伙伴的忙。"))
            return json.dumps(dict(reply="请关注确认记录。"))
        self.model=UserModel(key="test-only",transport=fake)
        self.stack=ExitStack()
        self.addCleanup(self.stack.close)
        self.start()

    def start(self,demo=False):
        self.app=create_app(self.path,self.model,origin=ORIGIN,demo=demo)
        self.a=self.stack.enter_context(TestClient(self.app,base_url=ORIGIN))
        self.b=TestClient(self.app,base_url=ORIGIN)
        self.stack.callback(self.b.close)

    def view(self,p):
        res=p.get("/api/plus")
        self.assertEqual(res.status_code,200)
        return res.json()

    def register(self,p,h):
        self.assertEqual(p.post("/api/register",json=dict(handle=h,nick=h,password=self.pw,
            admin=True,role="admin")).status_code,200)
        self.assertFalse(self.view(p)["admin"])
        return self.view(p)["me"]["id"]

    def post(self,p,key,data,code=200):
        uid=self.view(p)["me"]["id"]
        res=p.post("/api/"+key,headers={"X-Tuntun-User":uid},json=data)
        self.assertEqual(res.status_code,code,res.text)
        return res.json()

    def test_account_privilege_and_backups(self):
        self.register(self.a,"moon")
        self.post(self.a,"demo",{"handle":"yun"},400)
        self.post(self.a,"credit/resolve",{"seq":1,"result":"void","admin":True},400)
        self.assertNotIn("ops",self.view(self.a))
        self.assertIn("grant",manage(self.path,"grant","moon"))
        self.assertIsNone(self.view(self.a)["me"])
        self.assertTrue(self.a.post("/api/login",json=dict(handle="moon",password=self.pw)).json()["ok"])
        self.assertTrue(self.view(self.a)["admin"])
        self.assertIn("difference=0",manage(self.path,"audit"))
        backup=Path(manage(self.path,"backup"))
        self.assertIn("moon",manage(backup,"admins"))
        db=sqlite3.connect(backup)
        self.assertEqual(db.execute("SELECT count(*) FROM sessions").fetchone()[0],0)
        db.close()
        self.assertTrue(self.view(self.a)["admin"])
        manage(self.path,"revoke","moon")
        self.assertIsNone(self.view(self.a)["me"])
        self.assertNotIn("moon",manage(self.path,"admins"))

    def test_actor_bound_transactions(self):
        a=self.register(self.a,"river")
        b=self.register(self.b,"boat")
        self.post(self.b,"dispatch/prefs",dict(available=True,minimum=1,building="商店"))
        terms=dict(title="带饭",detail="一份鸡腿饭",pickup="商店",dropoff="图书馆",
                   deadline=int(time.time())+3000,points=19,key="test",spend=True,share=True)
        entry=self.post(self.a,"escrow/create",terms)
        for uid in [b,""]:
            r=self.a.post("/api/escrow/cancel",json=entry,headers={"X-Tuntun-User":uid})
            self.assertEqual(r.status_code,409)
        entry=self.post(self.b,"escrow/claim",dict(entry,wave=1,meet=True,share=True))
        self.post(self.b,"escrow/accept",dict(entry,owner=b),400)
        for key,p in (("accept",self.a),("pickup",self.b),("arrive",self.b),("receive",self.a)):
            entry=self.post(p,"escrow/"+key,dict(entry,meet=True,spend=True,share=True))
        self.post(self.a,"escrow/release",dict(entry,spend=True))
        self.post(self.a,"escrow/release",entry,400)
        self.assertEqual(self.view(self.b)["escrow"]["wallet"]["available"],119)
        self.assertEqual(self.view(self.a)["escrow"]["wallet"]["available"],81)
        vote=dict(id=entry["id"],stars=[5]*4,text="仅揭晓可见")
        self.post(self.a,"credit/rate",vote)
        self.assertNotIn("仅揭晓可见",str(self.view(self.b)))
        self.assertEqual(self.view(self.b)["credit"]["score"],80)
        self.post(self.b,"credit/rate",vote)
        self.assertEqual(self.view(self.b)["credit"]["score"],83)
        self.assertIn("仅揭晓可见",str(self.view(self.b)["credit"]))
        self.assertNotIn("仅揭晓可见",str(self.view(self.b)["diary"]))
        self.stack.close()
        self.start()
        self.a.post("/api/login",json=dict(handle="river",password=self.pw))
        state=self.view(self.a)
        self.assertEqual(state["me"]["id"],a)
        self.assertEqual(state["escrow"]["wallet"]["available"],81)
        self.assertEqual(state["credit"]["score"],82)

    def test_private_model_requests(self):
        self.register(self.a,"river")
        self.register(self.b,"boat")
        terms=dict(title="不可外传",pickup="秘密地点",dropoff="图书馆",
                   deadline=int(time.time())+3000,points=19,key="test",spend=True,share=True)
        entry=self.post(self.a,"escrow/create",terms)
        self.post(self.a,"insight/escrow",entry)
        self.post(self.a,"insight/credit",{},400)
        self.assertEqual(len(self.sent),1)
        self.assertNotIn("不可外传",str(self.sent))
        self.assertNotIn("秘密地点",str(self.sent))
        d=self.view(self.a)["diary"]
        payload=dict(day=d["today"],rev=0,note="今天读书",mood="期待")
        val=self.post(self.a,"insight/diary",payload)
        self.assertEqual(val["insight"]["title"],"日记草稿")
        self.assertEqual(self.view(self.a)["diary"]["entries"],0)
        self.post(self.a,"diary/save",dict(payload,**val["insight"]))
        self.assertNotIn("日记草稿",str(self.view(self.b)))
        self.post(self.a,"diary/remember",dict(text="喜欢短诗",consent=False))
        self.post(self.a,"assistant",dict(text="今天读什么"))
        self.assertNotIn("喜欢短诗",str(self.sent[-1]))
        mid=self.view(self.a)["diary"]["memories"][0]["id"]
        self.post(self.a,"diary/consent",dict(id=mid,consent=True))
        self.post(self.a,"assistant",dict(text="今天读什么"))
        self.assertIn("喜欢短诗",str(self.sent[-1]))
        self.post(self.a,"diary/forget",dict(id=mid))
        self.post(self.a,"assistant",dict(text="今天读什么"))
        self.assertNotIn("喜欢短诗",str(self.sent[-1]))

    def test_local_demo_isolation(self):
        self.stack.close()
        with self.assertRaises(ValueError):
            create_app(self.path,self.model,origin="https://example.test",demo=True)
        with self.assertRaises(ValueError):
            with TestClient(create_app(self.path,self.model,origin=ORIGIN,demo=True),base_url=ORIGIN):
                pass
        self.path=self.path.with_name("demo.sqlite3")
        self.start(True)
        self.assertEqual(self.a.post("/api/register",json={}).status_code,400)
        self.a.post("/api/demo",json=dict(handle="xiaoman"))
        self.b.post("/api/demo",json=dict(handle="yun"))
        self.assertTrue(self.view(self.b)["escrow"]["audit"]["ok"])
        self.assertGreater(len(self.view(self.b)["credit"]["queue"]),0)
        self.assertIsNone(self.view(self.a)["escrow"]["audit"])
        self.assertNotIn("ops",self.view(self.a))
        self.assertEqual(len(self.sent),0)
        self.assertFalse(any(self.a.get("/"+name).is_success for name in
                             ("manage.py","app.db","../.env","scenarios.py","demo.sqlite3","README.md")))

