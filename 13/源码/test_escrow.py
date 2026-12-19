"""Virtual points: transactional, access, expiry and arbitration regressions."""
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from accounts import Core, defaults, dumps
import escrow


class TestEscrow(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "orders.sqlite"
        self.open()
        self.now = 1900000000
        self.data = dict(key="idem:001", title="送书", pickup="图书馆", dropoff="食堂", points=8,
                         deadline=self.now+120)
        with self.c.transaction():
            for user in ("a","b","c","d"):
                self.c.db.execute("INSERT INTO users VALUES(?,?,?,?,?,1,?)",
                    (user, user, b"", b"", dumps(defaults(dict(nick=user))), self.now))
            self.tick()

    def open(self):
        self.c = Core(self.path, SimpleNamespace(enabled=False))
        self.addCleanup(self.c.close)
        escrow.setup(self.c)

    def tick(self):
        with patch.object(escrow, "time", SimpleNamespace(time=lambda: self.now)):
            escrow.tick(self.c)

    def do(self, user, action, change=None, admin=False, **kwargs):
        with self.c.lock, self.c.transaction(), patch.object(
                escrow, "time", SimpleNamespace(time=lambda: self.now)):
            return escrow.act(self.c, user, admin, action, dict(change or {}, **kwargs))

    def view(self, user="a", admin=False):
        with self.c.lock:
            return escrow.view(self.c, user, admin)

    def order(self, phase="open", **kw):
        ref = self.do("a", "create", self.data, **kw)
        if phase=="open":
            return ref
        for u,op in (("b","claim"),("a","accept"),("b","pickup"),("b","arrive"),
                     ("a","receive"),("a","release")):
            ref = self.do(u, op, ref)
            if phase==op:
                return ref
        raise AssertionError

    def test_creation_replay_and_overspend(self):
        self.order(key="base",points=45)
        ref = self.order(points=50)
        self.assertEqual(ref, self.order(points=50))
        self.assertEqual(self.view()['wallet'], {"available":5, "frozen":95})
        for kw in [dict(points=49),dict(key="cap",points=51), dict(key='n',points=6), dict(deadline=self.now,key="x"),
                   dict(points=True,key="x"),dict(title="取件码 0939",key='z')]:
            with self.assertRaises(ValueError):
                self.order(**kw)
        self.assertEqual(len(self.view()['ledger']),3)

    def test_claim_race_and_stale_authorization(self):
        ref = self.order()
        def attempt(user):
            try:
                return self.do(user,'claim',ref)
            except ValueError:
                return None
        with ThreadPoolExecutor(2) as pool:
            responses = list(pool.map(attempt, ('b','c')))
        self.assertEqual(len([r for r in responses if r]),1)
        with self.assertRaises(ValueError):
            self.do('a','accept',ref)
        self.assertEqual(len(self.view()['orders'][0]['events']),2)

    def test_release_self_other_replay_restart(self):
        ref = self.order("arrive")
        with self.assertRaises(ValueError):
            self.do('a','release',ref)
        ref = self.do('a','receive',ref)
        for user in ('b','c'):
            with self.assertRaises(ValueError):
                self.do(user,'release',ref,admin=True)
        self.assertEqual(self.view('b')['wallet']['available'],100)
        self.do('a','release',ref,paid=999)
        with self.assertRaises(ValueError):
            self.do('a','release',ref)
        self.open()
        self.tick()
        self.assertEqual(self.view('b')['wallet']['available'],108)
        self.assertEqual(self.view()['wallet'],dict(available=92,frozen=0))
        self.assertTrue(self.view('d',True)['audit']['ok'])
        self.assertEqual(self.view('c')['orders'],[])
        self.assertIsNone(self.view('c')['audit'])
        self.assertEqual(len(self.view('c')['ledger']),1)

    def test_decline_new_helper_cancel_block(self):
        ref = self.order('claim')
        ref = self.do('a','decline',ref)
        self.assertFalse(self.view('c')['orders'][0]['events'])
        self.c.db.execute("INSERT INTO blocks VALUES('a','b')")
        self.assertEqual(self.view('b')['orders'],[])
        for user in ('a','b'):
            with self.assertRaises(ValueError):
                self.do(user,'claim',ref)
        ref = self.do('c','claim',ref)
        ref = self.do('a','accept',ref)
        self.do('c','cancel',ref)
        self.assertEqual(self.view()['wallet'],dict(available=100,frozen=0))

    def test_expire_picked_escrows(self):
        self.order('pickup')
        self.order('accept',key="agreement")
        self.order(key="open")
        self.now+=escrow.DAY+120
        self.tick()
        self.tick()
        self.assertCountEqual([o['status'] for o in self.view()['orders']],['disputed','expired','expired'])
        self.assertEqual(self.view()['wallet']['frozen'],8)
        self.assertTrue(self.view('d',True)['audit']['ok'])

    def test_dispute_evidence_fault_partial_full_refund(self):
        for paid in (0,4,8):
            ref=self.order('pickup',key=str(paid))
            with self.assertRaises(ValueError):
                self.do('a','cancel',ref)
            ref=self.do('b','dispute',ref,note='争议举证')
            ref=self.do('a','evidence',ref,note='已核对进度')
            self.assertNotIn('争议举证',str(escrow.brief(self.c,'a',False,ref['id'])))
            with self.assertRaises(ValueError):
                escrow.brief(self.c,'c',False,ref['id'])
            for u,a,pay in [('a',True,3),('b',True,2),('d',False,2),('d',True,-1),('d',True,9)]:
                with self.assertRaises(ValueError):
                    self.do(u,'resolve',ref,a,paid=pay,note='举证核对')
            self.do('d','resolve',ref,True,paid=paid,note='举证核对',fault='b')
            self.assertTrue(self.view('d',True)['audit']['ok'])
        self.assertEqual(self.view()['wallet'],dict(available=88,frozen=0))
        self.assertEqual(self.view('b')['wallet'],dict(available=112,frozen=0))
        self.assertEqual({o['fault'] for o in self.view()['orders']},{'b'})

    def test_rollback_torn_transfer_and_immutable_journal(self):
        ref = self.order('receive')
        with patch.object(escrow,'_post',side_effect=RuntimeError('break')):
            with self.assertRaises(RuntimeError):
                self.do('a','release',ref)
        self.assertEqual(self.view()['orders'][0]['status'],'received')
        with self.assertRaises(sqlite3.IntegrityError):
            self.c.db.execute("UPDATE escrow_journal SET amount=1")
        self.assertTrue(self.view('d',True)['audit']['ok'])
        self.do('a','release',ref)
