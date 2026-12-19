"""No live data or network needed."""
from datetime import datetime, timedelta
import json
import sqlite3
from types import SimpleNamespace
from threading import RLock
from unittest.mock import Mock
from unittest import TestCase
from unittest.mock import patch

import diary
from accounts import defaults
import escrow


class JournalTests(TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("CREATE TABLE users(id TEXT PRIMARY KEY)")
        self.db.executemany("INSERT INTO users VALUES(?)", [("a",),("b",)])
        self.me = dict(defaults(dict(nick="小雨")), id="a", version=1)
        self.me["profile"]["dorm"]["value"]="月亮阁"
        self.c = SimpleNamespace(db=self.db, user=lambda uid:self.me, enabled=True,
                                 lock=RLock(), transaction=lambda:self.db, quota=Mock(),
                                 model=SimpleNamespace(generate=Mock(side_effect=self.fake)))
        escrow.setup(self.c)
        diary.setup(self.c)
        self.now=datetime(2026,12,18,20,tzinfo=diary.TZ)
        self.clock=patch.object(diary,"_now",side_effect=lambda:self.now)
        self.clock.start()
        self.addCleanup(self.clock.stop)
        self.day=diary._today()

    def fake(self, system, data, parse, *, max_tokens):
        self.assertFalse(self.c.lock._is_owned())
        self.assertFalse(self.db.in_transaction)
        for secret in ("私密笔记", "月亮阁", "小雨", "不可外传", "Q1", "私人称呼", "私下口头禅"):
            self.assertNotIn(secret, data)
        self.assertEqual(json.loads(data)["note"], "")
        return parse(json.dumps(dict(title="夜读",entry="我和主人一起读了一页书。")))

    def state(self, uid="a", admin=False):
        return diary.view(self.c, uid, admin)

    def do(self, action, uid="a", **kwargs):
        return diary.act(self.c,uid,False,action,kwargs)

    def profile(self, **kwargs):
        self.do("profile",**dict(self.state()["profile"],**kwargs))

    def order(self, id="Q1", owner="a", helper="b", status="settled"):
        t=int(self.now.timestamp())
        self.db.execute("""INSERT INTO escrow_orders(id,owner,helper,title,detail,pickup,dropoff,points,
            status,created,updated,deadline,closed,paid,request)
            VALUES(?,?,?,'名称不可外传','描述不可外传','月亮阁','宿舍楼',9,?,?,?,?,?,?,?)""",
            (id,owner,helper,status,t,t,t,t,7,id))

    def test_auto_after_restart_preserves_manual_and_deletion(self):
        self.profile(auto=True,cloudAuto=True,hour=21,nickname="私人称呼",saying="私下口头禅")
        self.do("play",kind="read",day=self.day,rev=0)
        diary.tick(self.c)
        diary.generate_due(self.c)
        self.assertEqual(self.state()["entries"],0)
        self.now+=timedelta(days=2,hours=2)
        diary.tick(self.c)
        diary.generate_due(self.c)
        once=self.state()
        diary.tick(self.c)
        diary.generate_due(self.c)
        self.assertEqual(once,self.state())
        self.assertEqual(once["entries"],1)
        self.assertIn("读了一页书",once["days"][1]["entry"])
        self.assertEqual(once["days"][1]["origin"],"DeepSeek 自动手记")
        self.assertEqual(self.c.model.generate.call_count, 1)
        self.do("delete",day=self.day,rev=2)
        self.db.execute("UPDATE dy_profile SET next=?", (self.day,))
        diary.tick(self.c)
        diary.generate_due(self.c)
        self.assertEqual(self.state()["entries"],0)
        self.do("save",day=diary._today(),title="我的",mood="晴朗",entry="留下",rev=0)
        self.db.execute("UPDATE dy_profile SET next=?", (self.day,))
        diary.tick(self.c)
        diary.generate_due(self.c)
        self.assertEqual(self.state()["days"][0]["entry"],"留下")

    def test_old_auto_does_not_grant_cloud_access(self):
        old=dict(self.state()["profile"], auto=True)
        del old["cloudAuto"]
        self.db.execute("INSERT INTO dy_profile VALUES(?,?,?,?)",("a",json.dumps(old),1,self.day))
        self.do("play",kind="read",day=self.day,rev=0)
        self.now+=timedelta(days=1)
        self.assertFalse(self.state()["profile"]["auto"])
        with self.assertRaises(ValueError):
            self.profile(auto=True)
        diary.tick(self.c)
        diary.generate_due(self.c)
        self.profile(auto=True,cloudAuto=True)
        self.now+=timedelta(hours=3)
        diary.tick(self.c)
        diary.generate_due(self.c)
        self.c.model.generate.assert_not_called()
        self.assertEqual(self.state()["entries"],0)

    def schedule(self):
        self.profile(auto=True,cloudAuto=True,nickname="私人称呼",saying="私下口头禅")
        self.order()
        self.do("play",kind="read",day=self.day,rev=0)
        row=diary._day(self.c,"a",self.day)
        row["note"]="私密笔记"
        diary._save(self.c,"a",row)
        self.now+=timedelta(hours=2)
        diary.tick(self.c)
        self.c.model.generate.assert_not_called()

    def test_offline_is_bounded_without_generated_text(self):
        self.schedule()
        self.c.model.generate.side_effect=OSError("offline")
        for seconds in (0,1,15*60,3600,3600,3600):
            self.now+=timedelta(seconds=seconds)
            diary.generate_due(self.c)
        self.assertEqual(self.c.model.generate.call_count,3)
        self.assertEqual(self.c.quota.call_count,3)
        self.assertEqual(self.state()["entries"],0)

    def test_consent_revoked_in_flight(self):
        self.schedule()
        def withdraw(*args, **kwargs):
            raw=self.fake(*args,**kwargs)
            self.profile(auto=False)
            return raw
        self.c.model.generate.side_effect=withdraw
        diary.generate_due(self.c)
        self.assertEqual(self.state()["entries"],0)
        self.assertEqual(self.db.execute("SELECT count(*) FROM dy_cloud_jobs").fetchone()[0],0)

    def test_user_settings_changed_in_flight(self):
        self.schedule()
        def change(*args, **kwargs):
            raw=self.fake(*args,**kwargs)
            self.me["version"]+=1
            return raw
        self.c.model.generate.side_effect=change
        diary.generate_due(self.c)
        self.assertEqual(self.state()["entries"],0)

    def test_material_changed_in_flight(self):
        self.schedule()
        def change(*args, **kwargs):
            raw=self.fake(*args,**kwargs)
            self.do("mood",day=self.day,mood="平静",rev=2)
            return raw
        self.c.model.generate.side_effect=change
        diary.generate_due(self.c)
        self.assertEqual(self.state()["entries"],0)

    def test_auto_excludes_notes_and_preserves_orders(self):
        self.schedule()
        diary.generate_due(self.c)
        self.assertEqual(self.c.model.generate.call_count,1)
        row=self.state()["days"][0]
        self.assertEqual(row["note"],"私密笔记")
        self.assertEqual(row["orders"][0]["id"],"Q1")
        self.assertEqual(row["title"],"夜读")
        self.assertEqual(row["origin"],"DeepSeek 自动手记")

    def test_daily_play_revision_conflicts_and_edit(self):
        self.do("play",day=self.day,kind="feed",rev=0)
        with self.assertRaises(ValueError):
            self.do("play",day=self.day,kind="feed",rev=1)
        self.do("mood",day=self.day,mood="平静",rev=1)
        self.do("save",day=self.day,title="周五",mood="晴朗",entry="今天",rev=2)
        self.do("favorite",day=self.day,favorite=True,rev=3)
        self.assertEqual(self.state()["xp"],4)
        with self.assertRaises(ValueError):
            self.do("delete",day=self.day,rev=3)
        self.do("save",day=self.day,title="新",mood="晴朗",entry="修改",rev=4)
        self.assertTrue(self.state()["days"][0]["favorite"])
        self.assertEqual(self.state()["days"][0]["entry"],"修改")

    def test_no_admin_override_or_early_letter(self):
        self.do("letter",text="明年见",opens="2027-01-01")
        self.assertNotIn("明年见", str(self.state()))
        self.do("save",day=self.day,title="私密",entry="小心情",mood="平静",rev=0)
        self.do("remember",text="吃面",consent=False)
        for secret in ("小心情", "吃面", "明年见"):
            self.assertNotIn(secret,str(self.state("b",True)))
        for action in ("shred","forget","consent"):
            with self.assertRaises(ValueError):
                diary.act(self.c,"b",True,action,dict(id=1,consent=True))
        self.now+=timedelta(days=14)
        self.assertIn("明年见",str(self.state()))
        self.do("shred",id=1)
        self.assertFalse(self.state()["letters"])

    def test_private_voice_and_revocable_memory(self):
        self.do("remember",text="爱吃辣",consent=False)
        self.assertNotIn("爱吃辣",str(diary.context(self.c,"a",self.me)))
        self.do("consent",id=1,consent=True)
        self.profile(style="幽默",saying="下潜！")
        brief=diary.context(self.c,"a",self.me)
        self.assertIn("幽默",brief["style"])
        self.assertIn("爱吃辣",brief["bio"])
        self.assertNotIn("爱吃辣",str(self.me))
        self.do("consent",id=1,consent=False)
        self.assertNotIn("爱吃辣",str(diary.context(self.c,"a",self.me)))
        self.do("forget",id=1)
        self.assertFalse(self.state()["memories"])

    def test_quotes_require_consent_and_exclude_others(self):
        self.db.execute("CREATE TABLE private_thread(seq INTEGER PRIMARY KEY,uid,role,text,time)")
        self.db.executemany("INSERT INTO private_thread VALUES(?,?,?,?,?)",
                            [(1,"a","me","mine","10:00"), (2,"a","ai","reply","10:00"),
                             (3,"b","me","other","10:01")])
        with self.assertRaises(ValueError):
            self.do("quotes",confirm=False)
        self.assertEqual(self.do("quotes",confirm=True)["quotes"],[dict(text="mine",time="10:00")])
        self.assertNotIn("mine",str(self.state()))

    def test_order_link_and_minimal_ai_data(self):
        with self.assertRaises(ValueError):
            self.do("draft",day=self.day,rev=0)
        self.order()
        self.order("Q2","b","a")
        self.order("Q3",status="disputed")
        with self.assertRaises(ValueError):
            self.do("draft",day=self.day,rev=0)
        payload=dict(day=self.day,rev=0)
        _,info,context=diary.prepare(self.c,"a",payload)
        self.assertEqual(len(json.loads(info)["facts"]),2)
        self.assertIn("收到",info)
        self.assertIn("付出",info)
        self.profile(style="幽默")
        self.assertNotEqual(context,diary.prepare(self.c,"a",payload)[2])
        self.assertEqual(json.loads(diary.prepare(self.c,"a",payload)[1])["style"],"幽默")
        b=dict(day=self.day,rev=0,note="去月亮阁看书")
        system,data,guard=diary.prepare(self.c,"a",b)
        for secret in ("月亮阁","Q1","Q2","Q3","不可外传","宿舍楼","小雨"):
            self.assertNotIn(secret,data)
        raw=json.dumps(dict(title="今天",entry="我今天很开心"))
        self.assertEqual(diary.finish(self.c,"a",b,guard,raw)["title"],"今天")
        self.assertEqual(self.state()["entries"],0)
        with self.assertRaises(ValueError):
            diary.finish(self.c,"a",b,guard,json.dumps(dict(title="今天",entry="月亮阁")))
        self.do("mood",mood="低落",day=self.day,rev=0)
        with self.assertRaises(ValueError):
            diary.finish(self.c,"a",b,guard,raw)

    def test_editor_receipt_is_private_scoped_and_preserves_assistance(self):
        body = dict(day=self.day, rev=0, mood="晴朗")
        _, _, context = diary.prepare(self.c, "a", body)
        draft = diary.finish(self.c, "a", body, context,
                             json.dumps(dict(title="今天", entry="一起读书。")))
        receipt = draft["draftReceipt"]
        self.assertNotIn(receipt, str(self.state()))
        self.assertEqual(self.state()["entries"], 0)
        content = dict(body, title="今天", entry="我补充了一句。", draftReceipt=receipt)
        self.do("save", uid="b", **content)
        self.assertEqual(self.state("b")["days"][0]["origin"], "主人确认")
        self.do("save", **content)
        self.assertIn("AI 辅助", self.state()["days"][0]["origin"])
        self.assertNotIn(receipt, str(self.state()))
        self.do("save", **dict(body, rev=1, title="今天", entry="再次编辑"))
        self.assertIn("AI 辅助", self.state()["days"][0]["origin"])
        self.do("delete", day=self.day, rev=2)
        self.do("save", **dict(content, rev=3))
        self.assertEqual(self.state()["days"][0]["origin"], "主人确认")

    def test_invalid_input_and_seed(self):
        for key,val in (("style","xxx"),("hour",24),("energy",False),("auto","y"),("theme","pink")):
            with self.assertRaises(ValueError):
                self.profile(**{key:val})
        diary.seed(self.c,"a")
        diary.seed(self.c,"a")
        self.assertEqual(self.state()["entries"],5)
        self.assertEqual(self.state("b",True)["entries"],0)

    def collaborative_order(self, *, agreed=True):
        """Exercise the actual dispatcher and independent A2A/credit stores."""
        import credit
        import dispatch
        credit.setup(self.c)
        dispatch.setup(self.c)
        self.db.execute("INSERT INTO users VALUES('z')")
        self.order(status="agreed" if agreed else "claimed")
        self.db.execute("INSERT INTO one_job(id) VALUES('Q1')")
        messages = [("a","b","invite"), ("b","a","screen"), ("b","a","counter")]
        if agreed:
            messages.append(("a","b","agree"))
        for i, (u,v,k) in enumerate(messages):
            dispatch.say(self.c,"Q1",u,v,k,int(self.now.timestamp())+i,"原话不可外传",
                         changes=["积分","时间"],dropoff="月亮阁",points=7,deadline=int(self.now.timestamp())+800)

    def grant(self,uid="a"):
        item = self.state(uid)["stories"][0]
        return dict(id=item["id"], rev=item["rev"], source=item["source"], confirm=True)

    def test_unauthorized_unconfirmed_and_admin_cannot_read(self):
        self.collaborative_order(agreed=False)
        for uid in ("a", "b", "z"):
            self.assertEqual(self.state(uid,True)["stories"],[])
            with self.assertRaises(ValueError):
                diary.act(self.c,uid,True,"story",dict(id="Q1",confirm=True,rev=0))

    def test_order_diary_consent_each_party_and_card_allowlist(self):
        self.profile(style="元气",nickname="小雨",saying="不要出现在卡片上")
        self.collaborative_order()
        grant = self.grant()
        self.assertIsNone(self.state()["stories"][0]["chapter"])
        with self.assertRaises(ValueError):
            self.do("story",**dict(grant,confirm=False))
        with self.assertRaises(ValueError):
            diary.act(self.c,"z",True,"story",grant)
        with self.assertRaises(ValueError):
            self.do("story",uid="b",**grant)
        self.do("story",**grant)
        self.assertIsNone(self.state("b")["stories"][0]["chapter"])
        self.assertEqual(self.state("z",True)["stories"],[])
        self.do("story",uid="b",**self.grant("b"))
        owner,helper = (self.state(u)["stories"][0]["chapter"] for u in "ab")
        self.assertEqual([step["kind"] for step in owner["steps"]],["invite","screen","counter","agree"])
        self.assertEqual([step["side"] for step in owner["steps"]],["me","peer","peer","me"])
        self.assertEqual([step["side"] for step in helper["steps"]],["peer","me","me","peer"])
        self.assertEqual(owner["card"]["style"],"元气")
        self.assertEqual(helper["card"]["style"],"温柔")
        self.assertIn("计划有变",owner["card"]["body"])
        self.assertNotIn("已经结清",owner["card"]["body"])
        self.assertIn("元气",self.db.execute(
            "SELECT body FROM one_msg WHERE sender='a' ORDER BY seq LIMIT 1").fetchone()[0])
        for secret in ("小雨","月亮阁","原话不可外传","不要出现在卡片上","不可外传","Q1"):
            self.assertNotIn(secret,str(owner))
        self.assertEqual(set(owner["card"]),{"title","style","lead","body","end","example"})
        self.assertNotIn(owner["steps"][0]["text"],str(owner["card"]))
        self.assertNotIn(owner["steps"][0]["text"],diary.prepare(
            self.c,"a",dict(day=self.day,rev=0,note="本地测试"))[1])

    def test_new_events_require_reauthorization_and_revoke_is_sticky(self):
        import dispatch
        self.collaborative_order()
        old=self.grant()
        self.do("story",**old)
        old=self.grant()
        dispatch.say(self.c,"Q1","b","a","picked",int(self.now.timestamp())+120,"取件私密原话")
        self.db.execute("UPDATE escrow_orders SET status='picked'")
        item=self.state()["stories"][0]
        self.assertTrue(item["changed"])
        self.assertEqual(item["chapter"]["status"],"agreed")
        with self.assertRaises(ValueError):
            self.do("story",**old)
        self.profile(style="理性")
        self.do("story",**self.grant())
        fresh=self.state()["stories"][0]["chapter"]
        self.assertEqual(fresh["card"]["style"],"理性")
        self.assertEqual(fresh["steps"][-1]["kind"],"picked")
        grant=self.grant()
        self.do("unstory",**grant)
        diary.tick(self.c)
        diary.generate_due(self.c)
        self.assertIsNone(self.state()["stories"][0]["chapter"])
        with self.assertRaises(ValueError):
            self.do("story",**grant)
        self.assertIsNone(self.db.execute("SELECT snapshot FROM dy_stories").fetchone()[0])

    def test_fictional_samples_do_not_count_and_share_no_details(self):
        state=self.state()
        self.assertEqual((state["xp"],state["entries"],state["stories"]),(0,0,[]))
        chapters=[item["chapter"] for item in state["samples"]]
        self.assertEqual([c["card"]["style"] for c in chapters],["温柔","元气","理性"])
        self.assertEqual(len({c["card"]["lead"] for c in chapters}),3)
        self.assertIn("退回",chapters[-1]["card"]["body"])
        for chapter in chapters:
            self.assertTrue(chapter["card"]["example"])
            self.assertNotRegex(str(chapter["card"]),r"\d|半小时|归还一本书|午饭|讲义")
            self.assertEqual(chapter["steps"][-1]["at"],chapter["at"])
