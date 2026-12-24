import unittest
from sim import Mesh, Cache, MWP, split, join

class Tests(unittest.TestCase):
    def test_100_nodes(self):
        m = Mesh(range(100))
        for i in range(1,100):
            m.link(0,i)
        for i in range(100):
            hits = m.send(i,'你好🌏')
            self.assertEqual(set(hits),set(range(100))-{i})
            self.assertTrue(all(v[2]=='你好🌏' for v in hits.values()))

    def test_relay(self):
        m=Mesh()
        self.assertEqual(m.send('A','hi')['C'][0],2)
        m.quiet.add('B')
        self.assertEqual(set(m.send('A','hi')),{'B'})
        m.link('A','B',False)
        self.assertFalse(m.send('A','hi'))

    def test_ttl(self):
        m=Mesh('ABCDE')
        self.assertEqual(set(m.send('A','hi',0)),{'B'})
        self.assertEqual(set(m.send('A','hi',1)),{'B','C'})

    def test_duplicate(self):
        p=MWP.encode(bytes(8),b'x',3)
        cache=Cache()
        self.assertEqual(MWP.receive(cache,p)[0],2)
        self.assertEqual(MWP.receive(cache,p)[0],0)

    def test_invalid(self):
        p=MWP.encode(bytes(8),b'x',3)
        for bad in (b'',p[:-1],p+b'x',b'B'+p[1:],p[:3]+b'\xff'+p[4:]):
            self.assertEqual(MWP.receive(Cache(),bad)[0],-1)

    def test_fragments(self):
        p=MWP.encode(bytes(8),b'x'*512,7)
        parts=split(p)
        self.assertEqual(join(parts),p)
        self.assertEqual(len(parts),31)
        for bad in (parts[:-1],parts[::-1],[],parts+parts):
            with self.assertRaises(ValueError):
                join(bad)

    def test_limits(self):
        for body in (b'',b'x'*513):
            with self.assertRaises(ValueError):
                MWP.encode(bytes(8),body,3)
