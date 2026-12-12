"""Tiny EVM assembler with a symbolic stack model (top = end of list)."""
OP = {'STOP':0,'ADD':1,'MUL':2,'SUB':3,'DIV':4,'MOD':6,'ADDMOD':8,'MULMOD':9,'LT':0x10,'GT':0x11,'EQ':0x14,
      'ISZERO':0x15,'AND':0x16,'OR':0x17,'XOR':0x18,'NOT':0x19,'SHL':0x1b,'SHR':0x1c,'CALLVALUE':0x34,
      'CALLDATALOAD':0x35,'CALLDATASIZE':0x36,'CODECOPY':0x39,'POP':0x50,'MLOAD':0x51,'MSTORE':0x52,
      'JUMP':0x56,'JUMPI':0x57,'JUMPDEST':0x5b,'PUSH0':0x5f,'RETURN':0xf3,'REVERT':0xfd}
ARITY = {'ADD':(2,1),'MUL':(2,1),'SUB':(2,1),'DIV':(2,1),'MOD':(2,1),'ADDMOD':(3,1),'MULMOD':(3,1),'LT':(2,1),
         'GT':(2,1),'EQ':(2,1),'ISZERO':(1,1),'AND':(2,1),'OR':(2,1),'XOR':(2,1),'NOT':(1,1),'SHL':(2,1),
         'SHR':(2,1),'CALLVALUE':(0,1),'CALLDATALOAD':(1,1),'CALLDATASIZE':(0,1),'CODECOPY':(3,0),'POP':(1,0),
         'MLOAD':(1,1),'MSTORE':(2,0),'JUMP':(1,0),'JUMPI':(2,0),'JUMPDEST':(0,0),'RETURN':(2,0),'REVERT':(2,0),
         'STOP':(0,0)}


class Asm:
    def __init__(self):
        self.items = []      # ('b', bytes) | ('lab', name) | ('ref', name)
        self.st = []
        self.listing = []

    # ---- raw emission
    def _emit(self, b, text):
        self.items.append(('b', bytes(b)))
        self.listing.append(text)

    def op(self, name, out=None):
        i, o = ARITY[name]
        assert len(self.st) >= i, (name, self.st)
        for _ in range(i):
            self.st.pop()
        if o:
            self.st.append(out)
        self._emit([OP[name]], name)

    def push(self, v, name=None):
        if v == 0:
            self._emit([0x5f], 'PUSH0')
        else:
            n = (v.bit_length() + 7) // 8
            self._emit([0x5f + n] + list(v.to_bytes(n, 'big')), f'PUSH{n} {hex(v)}')
        self.st.append(name)

    def pushlab(self, lab, name=None):
        self.items.append(('ref', lab))
        self.listing.append(f'PUSH2 @{lab}')
        self.st.append(name)

    def label(self, lab):
        self.items.append(('lab', lab))
        self.listing.append(f'@{lab}')
        self._emit([0x5b], 'JUMPDEST')

    def depth(self, name):
        for k in range(len(self.st) - 1, -1, -1):
            if self.st[k] == name:
                return len(self.st) - 1 - k
        raise KeyError((name, self.st[-14:]))

    def dup(self, name, newname=None):
        d = self.depth(name)
        assert d < 16, ("dup too deep", name, self.st[-20:])
        self._emit([0x80 + d], f'DUP{d + 1} ({name})')
        self.st.append(newname if newname is not None else name + "'")

    def dupi(self, d, newname=None):
        self._emit([0x80 + d], f'DUP{d + 1}')
        self.st.append(newname)

    def swap(self, d):
        assert 1 <= d <= 16
        self._emit([0x8f + d], f'SWAP{d}')
        self.st[-1], self.st[-1 - d] = self.st[-1 - d], self.st[-1]

    def replace(self, name):
        """Top value replaces slot `name` (the old value is popped). Top takes the name."""
        d = self.depth(name)
        top = self.st[-1]
        self.swap(d)
        self.op('POP')
        self.st[len(self.st) - d] = name if False else self.st[len(self.st) - d]
        # rename the moved value
        k = len(self.st) - d
        self.st[k] = name

    def rename(self, old, new):
        self.st[len(self.st) - 1 - self.depth(old)] = new

    def setstack(self, names):
        self.st = list(names)

    def assemble(self):
        pos = {}
        pc = 0
        for kind, val in self.items:
            if kind == 'b':
                pc += len(val)
            elif kind == 'ref':
                pc += 3
            else:
                pos[val] = pc
        out = bytearray()
        for kind, val in self.items:
            if kind == 'b':
                out += val
            elif kind == 'ref':
                out += bytes([0x61]) + pos[val].to_bytes(2, 'big')
        return bytes(out), pos
