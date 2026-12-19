"""Room state-machine tests: synthetic accounts, SQLite, no external model."""
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
import time
from unittest import TestCase
from unittest.mock import patch

from accounts import Core, defaults, dumps
from meeting_model import prepare

TOPIC = "请各自想一个线上阅读活动的主题。"
INVITE = "周六晚上七点在星湖书店见面，每人预算40元。请发你的定位。"


class ModelDouble:
    enabled = True

    def __init__(self):
        self.turns = []
        self.summaries = []
        self.generate = lambda p: "我们可以挑选一篇短文。"
        self.ready = False

    def turn(self, payload):
        prepare(payload, minutes=False)
        self.turns.append(payload)
        return {"text": self.generate(payload), "requests": [], "ready": self.ready}

    def minutes(self, payload):
        prepare(payload, minutes=True)
        self.summaries.append(payload)
        return "备选方案为征集短文，下一步确定主题。"


class RoomTests(TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "accounts.sqlite"
        self.model = ModelDouble()
        self.open()
        self.addCleanup(lambda: self.app.close())
        with self.app.lock, self.app.transaction():
            for uid in "abcdefg":
                info = defaults(dict(nick="昵称"+uid, bot="团子"))
                info["profile"]["location"]["value"] = "位置虚构甲"+uid
                info["profile"]["schedule"]["value"] = "样本课程乙"+uid
                info["bio"] = "私密偏好丙"+uid
                self.app.db.execute("INSERT INTO users VALUES(?,?,?,?,?,1,?)",
                                    (uid, "user_"+uid, b"", b"", dumps(info), 1))
                if uid != "a":
                    self.app.db.execute("INSERT INTO contacts VALUES(?,?,?,1,1)", ("a",uid,"a"))

    def open(self):
        self.app = Core(self.path, self.model)
        self.app.daily = 100
        self.room = self.app.rooms
        self.room._interval = 0

    def start(self, users="b", topic=TOPIC, mode="meeting", limit=3):
        opts = dict(users=list(users), topic=topic, mode=mode, limit=limit)
        self.rid = self.room.command("a","start",opts)["id"]
        return self.rid

    def command(self, uid, action, **extra):
        return self.room.command(uid, action, dict(id=self.rid, **extra))

    def view(self, uid="a"):
        return next(r for r in self.room.view(uid) if r["id"] == self.rid)

    def wait(self, status, uid="a"):
        deadline = time.monotonic() + 3
        while True:
            r = self.view(uid)
            if r["status"] == status:
                return r
            if time.monotonic() >= deadline:
                self.fail((status,r["status"],r["reason"],r["turn"]))
            time.sleep(.01)

    def respond(self, uid, card, approve):
        self.command(uid, "decide", ticket=card["id"], approve=approve)

    def update(self, uid, key, value, mode=None):
        with self.app.lock, self.app.transaction():
            data = self.app.user(uid)
            if mode:
                data["profile"][key] = dict(value=value,mode=mode)
            else:
                data[key] = value
            self.app._save(uid, data)

    def test_unanimous_opt_in_and_member_scope(self):
        self.start("bc",mode="group")
        self.assertEqual(self.view()["status"],"inviting")
        self.command("c","accept")
        self.assertEqual(self.view()["status"],"inviting")
        self.assertFalse(self.model.turns)
        for uid, action in (("d","accept"),("b","say"),("b","end"),("a","accept")):
            with self.assertRaises(ValueError):
                self.command(uid,action,text="不能代签")
        self.assertEqual(self.room.view("d"),[])
        self.command("b","decline")
        self.assertEqual(self.view()["status"],"ended")
        self.assertFalse(self.model.turns)
        with self.assertRaises(ValueError):
            self.command("b","accept")

    def test_private_decisions_not_in_peer_state(self):
        self.start("bc",INVITE)
        for uid in "bc":
            self.command(uid,"accept")
        self.wait("waiting")
        cards = {u:self.view(u)["tickets"] for u in "abc"}
        self.assertEqual(len({t["id"] for group in cards.values() for t in group}),9)
        for uid in "abc":
            self.assertEqual([c["kind"] for c in cards[uid]],["pay","meet","location"])
            self.assertFalse(any(c["clarify"] for c in cards[uid]))
            self.assertIn("位置虚构甲"+uid,str(self.view(uid)))
            for other in set("abc")-{uid}:
                self.assertNotIn("位置虚构甲"+other,str(self.view(uid)))
                self.assertNotIn(cards[other][0]["id"],str(self.view(uid)))
        with self.assertRaises(ValueError):
            self.respond("b",cards["a"][0],True)
        with self.assertRaises(ValueError):
            self.respond("a",cards["a"][0],"true")
        for uid in "abc":
            for c in cards[uid]:
                self.assertEqual(len(self.model.turns),1)
                self.respond(uid,c,c["kind"] == "meet" or (c["kind"] == "pay" and uid!="b"))
            with self.assertRaises(ValueError):
                self.respond(uid,cards[uid][0],True)
        self.wait("ended")
        self.assertEqual(self.view("a")["decisions"][0]["status"],"approved")
        self.assertEqual(self.view("b")["decisions"][0]["status"],"rejected")
        self.assertEqual(len(self.model.turns),3)
        self.assertIn("pay",self.model.turns[1]["closed"])
        self.assertIn("pay",self.model.summaries[0]["closed"])
        self.assertNotIn("meet",self.model.summaries[0]["closed"])
        for key in ("样本课程乙","位置虚构甲","昵称","user_","私密偏好丙"):
            self.assertNotIn(key,str(self.model.turns+self.model.summaries))
        self.assertNotIn("位置虚构甲",str(self.view("a")))
        self.assertNotIn("样本课程乙",str(self.view("b")))

    def test_one_member_can_only_publish_own_location(self):
        self.update("b","location","位置虚构甲b","private")
        self.start("b","发一下你的位置。")
        self.command("b","accept")
        card, = self.wait("waiting")["tickets"]
        self.assertFalse(self.view("b")["tickets"])
        self.assertNotIn("位置虚构甲a",str(self.view("b")))
        self.respond("a",card,True)
        self.wait("ended")
        self.assertIn("位置虚构甲a",str(self.view("b")["messages"]))
        self.assertNotIn("位置虚构甲b",str(self.view("a")))
        self.assertNotIn("位置虚构甲",str(self.model.turns + self.model.summaries))
        self.assertFalse(self.view("b")["decisions"])
        self.start("c",topic=TOPIC)
        self.assertNotIn("位置虚构甲",str(self.view("c")))

    def test_clarification_never_approves_a_blank_location(self):
        self.update("a","location","","ask")
        self.start("b","周末见面吧，分享一下定位。")
        self.command("b","accept")
        self.wait("waiting")
        cards = self.view("a")["tickets"]
        self.assertEqual(len(cards),2)
        for card in cards:
            self.assertTrue(card["clarify"])
            self.respond("a",card,True)
        self.assertEqual(["clarified"]*2,[d["status"] for d in self.view()["decisions"]])
        self.command("b","end")
        self.assertFalse(any(m["role"]=="system" for m in self.wait("ended")["messages"]))

    def test_changed_terms_cannot_reuse_spending_approval(self):
        self.model.generate = lambda p: "另提议每人预算60元。" if p["turn"]==2 else "先讨论书目选择。"
        self.start(topic="本次每人预算40元。")
        self.command("b","accept")
        self.wait("waiting")
        cards = {user:self.view(user)["tickets"][0] for user in "ab"}
        for user,card in cards.items():
            self.respond(user,card,True)
        self.wait("waiting")
        for user in "ab":
            card, = self.view(user)["tickets"]
            self.assertIn("60",card["detail"])
            self.assertNotEqual(card["id"],cards[user]["id"])
            self.respond(user,card,False)
        self.assertEqual([d["status"] for d in self.wait("ended")["decisions"]],["approved","rejected"])

    def test_stale_cards_revoked_by_profile_and_block(self):
        self.start(topic=INVITE)
        self.command("b","accept")
        old = self.wait("waiting")["tickets"]
        self.update("b","location","","private")
        for uid in "ab":
            self.assertEqual(self.view(uid)["status"],"paused")
            self.assertFalse(self.view(uid)["tickets"])
            self.assertEqual([d["status"] for d in self.view(uid)["decisions"]],["expired"]*3)
        with self.assertRaises(ValueError):
            self.respond("a",old[0],True)
        with self.app.lock, self.app.transaction():
            self.app._friend("b","block",{"uid":"a"})
        self.assertEqual(self.view()["status"],"ended")
        with self.assertRaises(ValueError):
            self.command("a","resume")
        with self.assertRaises(ValueError):
            self.start()
        self.assertEqual(len(self.model.turns),1)

    def test_expiry_remains_expiry_across_restart(self):
        with patch("rooms.TTL",.4):
            self.start(topic="分享你的位置。")
            self.command("b","accept")
            card, = self.wait("waiting")["tickets"]
            self.app.close()
            self.open()
            self.assertEqual(self.view()["tickets"][0]["id"],card["id"])
            after = self.wait("ended")
            with self.assertRaises(ValueError):
                self.respond("a",card,True)
            self.assertEqual(after["decisions"][0]["status"],"expired")
            self.assertIn("location",self.model.summaries[-1]["closed"])
            self.assertNotIn("位置虚构甲",str(after))
            self.app.close()
            self.open()
            self.assertEqual(self.view(), after)

    def test_block_or_cancel_while_inference_drops_late_draft(self):
        started = threading.Event()
        release = threading.Event()
        self.addCleanup(release.set)
        def slow(payload):
            if not started.is_set():
                started.set()
                release.wait(3)
                return "旧稿应舍弃。"
            return "改用新稿。"
        self.model.generate = slow
        self.start(mode="duo")
        self.command("b","accept")
        self.assertTrue(started.wait(2))
        self.command("a","pause")
        self.command("b","say",text="请给两个简短的题目。")
        self.assertEqual(self.view()["turn"],0)
        self.command("b","resume")
        release.set()
        result = self.wait("ended")
        self.assertNotIn("旧稿",str(result))
        self.assertEqual(result["turn"],3)
        self.assertEqual(len(self.model.turns),4)
        self.assertEqual(self.model.turns[1]["history"][0]["text"],"请给两个简短的题目。")
        self.assertEqual(self.model.turns[-1]["memory"],["改用新稿。"])
        self.assertEqual(self.model.turns[-2]["memory"],[])

    def test_chat_never_calls_deepseek_and_reuses_direct_thread(self):
        self.model.enabled = self.app.enabled = False
        self.start(mode="chat")
        self.assertEqual(self.rid,self.room.command("b","start",{"mode":"chat","users":["a"]})["id"])
        self.update("b","topics",["讨论屏蔽样本"])
        self.update("b","rate",1)
        with self.assertRaises(ValueError):
            self.command("a","say",text="讨论屏蔽样本")
        self.command("a","say",text="样本课程乙a 是我的私人资料")
        self.assertNotIn("样本课程乙a",str(self.view("b")))
        with self.assertRaises(ValueError):
            self.command("a","say",text="超出频率")
        with self.assertRaises(ValueError):
            self.command("c","say",text="陌生人")
        self.assertEqual(self.view("b")["messages"][0]["sender"],"a")
        self.assertFalse(self.model.turns)
        with self.assertRaises(ValueError):
            self.start(mode="duo")

    def test_preserve_chat_punctuation_symbols_and_normalize_for_policy(self):
        self.start(mode="chat")
        for line in ("你好！\n一起读书，怎么样？", "🐬"):
            self.command("a","say",text=line)
            self.assertEqual(self.view("b")["messages"][-1]["text"],line)
        with self.assertRaises(ValueError):
            self.command("a","say",text="联系０００\n０００\n０００００")
        self.start(topic=INVITE)
        self.assertEqual(self.view("b")["topic"],INVITE)

    def test_location_approval_does_not_override_other_privacy_fields(self):
        self.update("a","building","虚构杏花楼","private")
        self.update("a","location","虚构杏花楼东门","ask")
        self.update("b","location","０ ０ ０ ０ ０ ０ ０ ０ ０ ０ ０","ask")
        self.start(topic="你们现在在哪里？")
        self.command("b","accept")
        self.wait("waiting")
        for uid in "ab":
            card, = self.view(uid)["tickets"]
            self.assertTrue(card["clarify"])
            self.respond(uid,card,True)
        result = self.wait("ended")
        self.assertNotIn("虚构杏花楼",str(result))
        self.assertNotIn("０ ０",str(result))
        self.assertNotIn("虚构杏花楼",str(self.model.turns + self.model.summaries))

    def test_end_and_concurrent_vote_do_not_leak_private_tickets_nor_replay(self):
        self.start("bc",topic=INVITE)
        for uid in "bc":
            self.command(uid,"accept")
        card = self.wait("waiting")["tickets"][0]
        outcomes = []
        def decide():
            try:
                self.respond("a",card,True)
                outcomes.append("ok")
            except ValueError:
                outcomes.append("already")
        calls = [threading.Thread(target=decide) for _ in range(2)]
        for t in calls:
            t.start()
        for t in calls:
            t.join()
        self.assertCountEqual(outcomes,["ok","already"])
        self.command("b","end")
        final = self.wait("ended")
        self.assertEqual(len(self.model.turns),1)
        self.assertEqual(len(self.model.summaries),1)
        self.assertEqual(set(self.model.summaries[0]["closed"]),{"pay","meet","location"})
        self.assertEqual([d["status"] for d in final["decisions"]],["approved","expired","expired"])
        for uid in "bc":
            self.assertFalse(self.view(uid)["tickets"])
            self.assertEqual(["expired"]*3,[d["status"] for d in self.view(uid)["decisions"]])
        self.assertNotIn("位置虚构甲",str(final))

    def test_no_fixture_on_bad_model_response_and_retry(self):
        self.model.generate = lambda p: "样本课程乙b" if len(self.model.turns)==1 else "简短的开场。"
        self.start(mode="duo")
        self.command("b","accept")
        bad = self.wait("error")
        self.assertFalse(bad["messages"] or bad["tickets"] or bad["summary"])
        self.command("a","retry")
        self.assertEqual(self.wait("ended")["turn"],3)

    def test_group_has_unique_speaker_names_and_stops_when_ready(self):
        self.model.ready = True
        self.start("bcdef",mode="group",limit=12)
        for user in "bcdef":
            self.command(user,"accept")
        self.assertEqual(self.wait("ended")["turn"],6)
        self.assertEqual(len({p["speaker"]["name"] for p in self.model.turns}),6)
        self.assertEqual(len(self.model.summaries),1)
        self.assertFalse(any("speaker" in p for p in self.model.summaries))

    def test_invalid_memberships_or_bad_inputs(self):
        for users in ("","a","bb","bcdefg","z"):
            with self.assertRaises(ValueError):
                self.start(users)
        with self.assertRaises(ValueError):
            self.start("bc",mode="duo")
        with self.assertRaises(ValueError):
            self.start("b",limit=True)
        with self.assertRaises(ValueError):
            self.start("b",topic="校园贷")
        self.assertFalse(self.model.turns or self.room.view("b"))
