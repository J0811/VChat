"""In-memory link simulator. No sockets or radios."""
import ctypes as c
import secrets
from collections import deque
from pathlib import Path

lib = c.CDLL(str(Path(__file__).resolve().with_name("libmw.dylib")))
class Cache(c.Structure):
    _fields_ = [('ids', c.c_ubyte * 4096), ('count', c.c_uint), ('next', c.c_uint)]

lib.mw_receive.argtypes = [c.POINTER(Cache), c.c_void_p, c.c_size_t]
lib.mw_pack.argtypes = [c.c_void_p, c.c_char_p, c.c_char_p, c.c_char_p,
                        c.c_uint, c.c_char_p, c.c_size_t]

class MWP:
    @staticmethod
    def encode(sender, body, ttl):
        if not 0 <= ttl <= 7 or len(sender) != 8:
            raise ValueError("TTL 需为 0 到 7，身份需为 8 字节")
        out = c.create_string_buffer(552)
        n = lib.mw_pack(out, secrets.token_bytes(16), sender, bytes(8), ttl, body, len(body))
        if n < 0:
            raise ValueError("正文限 1 到 512 个 UTF-8 字节")
        return out.raw[:n]

    @staticmethod
    def receive(cache, wire):
        buf = c.create_string_buffer(wire)
        status = lib.mw_receive(c.byref(cache), buf, len(wire))
        return status, buf.raw[:len(wire)]

    @staticmethod
    def display(wire):
        return wire[20:28].hex()[:8], wire[40:].decode('utf8', 'replace')

def split(wire):
    capacity = 20
    # Each simulated link serializes one message at a time.
    size = capacity - 2
    count = (len(wire) + size - 1) // size
    if not 1 <= count <= 255:
        raise ValueError("invalid fragment count")
    return [bytes([i, count]) + wire[i*size:(i+1)*size] for i in range(count)]

def join(parts):
    if not 1 <= len(parts) <= 255 or any(
        not 3 <= len(p) <= 20 or p[:2] != bytes([i, len(parts)])
        for i, p in enumerate(parts)):
        raise ValueError("missing or invalid fragments")
    return b''.join(p[2:] for p in parts)

class Mesh:
    def __init__(self, names="ABC", codec=MWP):
        self.codec = codec
        self.ids = {name: secrets.token_bytes(8) for name in names}
        self.cache = {n: Cache() for n in self.ids}
        self.links = {n: set() for n in self.ids}
        self.quiet = set()
        for a, b in zip(names, names[1:]):
            self.link(a, b)

    def link(self, a, b, enable=True):
        if a == b or a not in self.ids or b not in self.ids:
            raise ValueError("请选择两个不同的现有节点")
        for x, y in [(a,b), (b,a)]:
            (self.links[x].add if enable else self.links[x].discard)(y)

    def send(self, src, text, ttl=3):
        wire = self.codec.encode(self.ids[src], text.encode(), ttl)
        self.codec.receive(self.cache[src], wire)  # suppress echoes
        queue = deque([(src, None, wire, 0)])
        hits = {}
        self.frames = 0
        while queue:
            node, prev, msg, hops = queue.popleft()
            for dest in sorted(self.links[node] - {prev}):
                parts = split(msg)
                self.frames += len(parts)
                status, forwarded = self.codec.receive(self.cache[dest], join(parts))
                if status > 0:
                    hits[dest] = (hops+1, *self.codec.display(msg))
                if status == 2 and dest not in self.quiet:
                    queue.append((dest, node, forwarded, hops+1))
        return hits

def main():
    mesh = Mesh()
    ttl = 3
    print("MeshWhisper 0.1  |  本机模拟 · 明文公共频道 · A ↔ B ↔ C")
    print("A 你好  /  C 收到  /  link A C  /  cut A C  /  relay B  /  ttl 0  /  show  /  quit")
    while True:
        try:
            line = input("› ").strip()
            if not line:
                continue
            cmd, *args = line.split()
            if cmd == 'quit':
                break
            if cmd == 'show':
                for n in mesh.ids:
                    print(n, mesh.ids[n].hex()[:8], sorted(mesh.links[n]),
                          '仅接收' if n in mesh.quiet else '可中继')
            elif cmd in ('link', 'cut'):
                a,b = args
                mesh.link(a,b,cmd == 'link')
            elif cmd == 'relay':
                n, = args
                if n not in mesh.ids:
                    raise ValueError("节点不存在")
                mesh.quiet ^= {n}
                print(n, '中继关闭' if n in mesh.quiet else '中继开启')
            elif cmd == 'ttl':
                value, = args
                if not 0 <= int(value) <= 7:
                    raise ValueError("TTL 需为 0 到 7")
                ttl = int(value)
            elif cmd in mesh.ids and args:
                hits = mesh.send(cmd, line.split(None,1)[1], ttl)
                for node, (hops, alias, text) in hits.items():
                    print(f"{node} 收到 · {hops} 跳 · {alias}  {text}")
                print(f"{len(hits)} 个接收节点，{mesh.frames} 个链路分片")
            else:
                print("输入示例  A 你好")
        except ValueError as exc:
            print(exc)
        except (EOFError, KeyboardInterrupt):
            break

if __name__ == '__main__':
    main()
