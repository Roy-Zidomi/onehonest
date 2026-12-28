"""Simulasi logika sengketa OneHonest (bukan kode produksi).

Membuktikan dua sifat pada jaringan fully-connected int8:
  1. Penantang jujur selalu mengalahkan klaim palsu.
  2. Pengklaim jujur selalu mengalahkan penantang yang asal menuduh.

Hash memakai SHA3-256 dari pustaka standar; kontrak nanti memakai keccak256.
Jalankan: python3 simulasi_sengketa.py
"""
import hashlib, random, sys
import numpy as np

ARITY = 16   # jumlah potongan per ronde
LANES = 32   # nilai int8 per daun
H = lambda tag, *b: hashlib.sha3_256(tag + b"".join(b)).digest()


# ---------- Merkle ----------
class Tree:
    def __init__(self, leaves):
        n = 1
        while n < len(leaves): n *= 2
        self.leaves = list(leaves) + [bytes(32)] * (n - len(leaves))
        self.lv = [[H(b"L", x) for x in self.leaves]]
        while len(self.lv[-1]) > 1:
            c = self.lv[-1]
            self.lv.append([H(b"N", c[i], c[i + 1]) for i in range(0, len(c), 2)])
        self.root, self.depth = self.lv[-1][0], len(self.lv) - 1

    def proof(self, i): return [self.lv[d][(i >> d) ^ 1] for d in range(self.depth)]


def fold(leaf_hash, i, proof):
    h = leaf_hash
    for d, s in enumerate(proof):
        h = H(b"N", s, h) if (i >> d) & 1 else H(b"N", h, s)
    return h


def subroot(nodes):
    while len(nodes) > 1:
        nodes = [H(b"N", nodes[i], nodes[i + 1]) for i in range(0, len(nodes), 2)]
    return nodes[0]


def i8_leaves(v):
    v = np.asarray(v, np.int8).ravel()
    v = np.pad(v, (0, -len(v) % LANES))
    return [v[i:i + LANES].tobytes() for i in range(0, len(v), LANES)]


def i32_leaves(v): return [int(x).to_bytes(32, "big", signed=True) for x in v]


# ---------- Model bilangan bulat ----------
def requant(acc, m, s, zp):
    return max(-128, min(127, ((acc * m + (1 << (s - 1))) >> s) + zp))


class Model:
    """Rantai lapisan FC. Setiap bobot baris diratakan ke kelipatan 32."""
    def __init__(self, dims, seed):
        r = np.random.default_rng(seed)
        self.dims, self.ops = dims, []
        for K, R in zip(dims, dims[1:]):
            Kp = -(-K // LANES) * LANES
            W = np.zeros((R, Kp), np.int8); W[:, :K] = r.integers(-127, 128, (R, K))
            b = r.integers(-5000, 5000, R)
            self.ops.append(dict(W=W, b=b, zx=-3, m=1 << 14, s=26 + int(np.log2(K) / 2), zy=-3, Wt=Tree(i8_leaves(W)), bt=Tree(i32_leaves(b))))
        self.n = len(self.ops)

    def accs(self, op, x, r):
        xp = np.zeros(op["W"].shape[1], np.int64) + op["zx"]; xp[:len(x)] = x
        seg = ((xp - op["zx"]) * op["W"][r].astype(np.int64)).reshape(-1, LANES).sum(1)
        return [int(op["b"][r])] + [int(v) for v in op["b"][r] + np.cumsum(seg)]

    def run(self, x, tamper=None):
        """tamper=(lapisan, elemen, selisih): ubah satu keluaran lalu lanjut seolah benar."""
        # elemen >= panjang keluaran berarti hanya padding yang dipalsukan
        vals = [np.asarray(x, np.int8)]
        for i, op in enumerate(self.ops):
            xi = vals[-1].astype(np.int64) - op["zx"]
            acc = op["W"][:, :len(xi)].astype(np.int64) @ xi + op["b"]
            assert abs(acc).max() < 2**31
            y = np.array([requant(int(a), op["m"], op["s"], op["zy"]) for a in acc], np.int8)
            if tamper and tamper[0] == i and tamper[1] < len(y):
                y = y.copy(); y[tamper[1]] = np.int8(((int(y[tamper[1]]) + tamper[2] + 128) % 256) - 128)
            vals.append(y)
        return Trace(self, vals, tamper)


class Trace:
    """Status S_i = akar Merkle dari tabel akar tensor setelah operasi ke-i."""
    def __init__(self, model, vals, tamper=None):
        self.vals, self.tt = vals, []
        for i, v in enumerate(vals):
            lv = i8_leaves(self.pad(model, i, v))
            if tamper and tamper[0] + 1 == i and tamper[1] >= len(v):
                j = tamper[1] % (len(lv) * LANES); j = j if j >= len(v) else len(lv) * LANES - 1
                b = bytearray(lv[j // LANES]); b[j % LANES] ^= 1; lv[j // LANES] = bytes(b)
            self.tt.append(Tree(lv))
        self.tables, slots = [], [self.tt[0].root] + [bytes(32)] * model.n
        self.tables.append(Tree(slots))
        for i in range(model.n):
            slots = list(slots); slots[i + 1] = self.tt[i + 1].root
            self.tables.append(Tree(slots))
        self.S = [t.root for t in self.tables]

    @staticmethod
    def pad(model, i, v):   # nilai pengisi = zero point, supaya sumbangannya nol
        if i == model.n: return v
        out = np.full(-(-len(v) // LANES) * LANES, model.ops[i]["zx"], np.int8); out[:len(v)] = v
        return out


# ---------- Permainan sengketa ----------
def splits(lo, hi):
    n = hi - lo
    if n <= ARITY: return list(range(lo + 1, hi + 1))
    return sorted({lo + (n * j) // ARITY for j in range(1, ARITY + 1)})


def play(model, claim, view, rng, honest_challenger):
    """Mengembalikan (pemenang, statistik). `view` = jejak yang dihitung penantang."""
    st = dict(rounds=0, moves=0, data=0)
    def say(n): st["moves"] += 1; st["data"] += n
    pick = lambda opts, bad: next((j for j, o in enumerate(opts) if bad(o)), None) if honest_challenger else rng.randrange(len(opts))

    # Fase A: cari operasi pertama yang keliru
    lo, hi = 0, model.n
    while hi - lo > 1:
        pts = splits(lo, hi); say(32 * (len(pts) - 1))
        j = pick(pts, lambda k: claim.S[k] != view.S[k]); say(32); st["rounds"] += 1
        lo, hi = (pts[j - 1] if j else lo), pts[j]
    i, op = lo, model.ops[lo]
    # Transisi: S_lo -> S_hi hanya boleh mengubah satu slot
    out = claim.tt[i + 1]; pr = claim.tables[i].proof(i + 1); say(32 * (len(pr) + 1))
    if fold(H(b"L", bytes(32)), i + 1, pr) != claim.S[lo] or fold(H(b"L", out.root), i + 1, pr) != claim.S[hi]:
        return "penantang", st

    # Fase B: turun di pohon keluaran sampai satu daun
    d, idx = out.depth, 0
    while d > 0:
        step = min(4, d); nd = d - step
        kids = [out.lv[nd][(idx << step) + k] for k in range(1 << step)]; say(32 * len(kids))
        if subroot(kids) != out.lv[d][idx]: return "penantang", st
        j = pick(range(len(kids)), lambda k: kids[k] != view.tt[i + 1].lv[nd][(idx << step) + k]); say(32); st["rounds"] += 1
        d, idx = nd, (idx << step) + j
    leaf = np.frombuffer(out.leaves[idx], np.int8); say(32)
    R = model.dims[i + 1]; lanes = list(range(LANES))
    vleaf = np.frombuffer(view.tt[i + 1].leaves[idx], np.int8)
    ln = lanes[pick(lanes, lambda k: leaf[k] != vleaf[k])]; r = idx * LANES + ln
    if r >= R:   # padding: tidak ada hitungan, nilainya wajib kanonik
        used = -(-R // LANES) * LANES
        canon = model.ops[i + 1]["zx"] if i + 1 < model.n and r < used else 0
        return ("pengklaim" if leaf[ln] == canon else "penantang"), st

    # Fase C: persempit penjumlahan. Pengklaim curang memilih kebohongan terbaiknya.
    true = model.accs(op, claim.vals[i], r); acc = list(true)
    if requant(acc[-1], op["m"], op["s"], op["zy"]) != leaf[ln]:
        want = next((a for a in range(-2**31, 2**31, 1 << (op["s"] - 15)) if requant(a, op["m"], op["s"], op["zy"]) == leaf[ln]), None)
        if want is None: return "penantang", st
        cut = rng.randrange(len(acc)); acc = acc[:cut] + [a + want - true[-1] for a in acc[cut:]]
    ref = model.accs(op, view.vals[i], r)
    lo, hi, first = 0, len(acc) - 1, True
    while first or hi - lo > 1:
        pts = ([0] if first else []) + splits(lo, hi); say(4 * len(pts))
        if first and requant(acc[-1], op["m"], op["s"], op["zy"]) != leaf[ln]: return "penantang", st
        j = pick(pts, lambda k: acc[k] != ref[k]); say(32); st["rounds"] += 1
        if first and pts[j] == 0:   # nilai awal harus sama dengan bias
            bp = op["bt"].proof(r); say(32 * (len(bp) + 1))
            ok = fold(H(b"L", acc[0].to_bytes(32, "big", signed=True)), r, bp) == op["bt"].root
            return ("pengklaim" if ok else "penantang"), st
        lo, hi, first = (pts[j - 1] if j else lo), pts[j], False

    # Langkah akhir di kontrak: 32 perkalian dengan dua daun yang dibuka
    xt, wi = claim.tt[i], r * (op["W"].shape[1] // LANES) + lo
    px, pw = xt.proof(lo), op["Wt"].proof(wi); pt = claim.tables[i].proof(i)
    say(32 * (2 + len(px) + len(pw) + len(pt) + 1))
    assert fold(H(b"L", xt.leaves[lo]), lo, px) == xt.root and fold(H(b"L", op["Wt"].leaves[wi]), wi, pw) == op["Wt"].root
    assert fold(H(b"L", xt.root), i, pt) == claim.S[i]
    xs, ws = (np.frombuffer(b, np.int8).astype(int) for b in (xt.leaves[lo], op["Wt"].leaves[wi]))
    ok = acc[lo] + int(((xs - op["zx"]) * ws).sum()) == acc[hi]
    return ("pengklaim" if ok else "penantang"), st


def main(trials=400):
    rng = random.Random(7)
    for name, dims in [("MLP MVP 784-128-10", [784, 128, 10]), ("Rantai 40 lapisan", [96] * 41), ("Tidak rata 64-1500-10", [64, 1500, 10])]:
        m = Model(dims, 1); win = [0, 0]; mx = dict(rounds=0, moves=0, data=0)
        for _ in range(trials):
            x = np.random.default_rng(rng.randrange(1 << 30)).integers(-128, 128, dims[0])
            good = m.run(x)
            l = rng.randrange(m.n); size = dims[l + 1]; e = size if size % LANES and rng.random() < .2 else rng.randrange(size)
            bad = m.run(x, (l, e, rng.choice([1, -1, 7, 100])))
            assert bad.S[-1] != good.S[-1]
            w, s = play(m, bad, good, rng, True);  win[0] += w == "penantang"
            mx = {k: max(mx[k], s[k]) for k in mx}
            w, s = play(m, good, good, rng, False); win[1] += w == "pengklaim"
        print(f"{name:22s} klaim palsu tertangkap {win[0]}/{trials} | klaim benar bertahan {win[1]}/{trials} | "
              f"maks {mx['rounds']} ronde, {mx['moves']} giliran, {mx['data']} byte")
        if win != [trials, trials]: sys.exit(1)


if __name__ == "__main__":
    main()
