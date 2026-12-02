"""Windows API(GetLogicalProcessorInformation)로 이 PC의 캐시 구성을 읽는다."""
import ctypes
from ctypes import wintypes

class CACHE_DESCRIPTOR(ctypes.Structure):
    _fields_ = [("Level", ctypes.c_ubyte), ("Associativity", ctypes.c_ubyte),
                ("LineSize", wintypes.WORD), ("Size", wintypes.DWORD), ("Type", ctypes.c_int)]

class _U(ctypes.Union):
    _fields_ = [("Cache", CACHE_DESCRIPTOR), ("Reserved", ctypes.c_ulonglong * 2)]

class SLPI(ctypes.Structure):
    _fields_ = [("ProcessorMask", ctypes.c_size_t), ("Relationship", ctypes.c_int), ("u", _U)]

TYPES = {0: "Unified", 1: "Instruction", 2: "Data", 3: "Trace"}
size = wintypes.DWORD(0)
ctypes.windll.kernel32.GetLogicalProcessorInformation(None, ctypes.byref(size))
buf = (SLPI * (size.value // ctypes.sizeof(SLPI)))()
ctypes.windll.kernel32.GetLogicalProcessorInformation(buf, ctypes.byref(size))
seen = {}
for e in buf:
    if e.Relationship == 2:  # RelationCache
        c = e.u.Cache
        key = (c.Level, TYPES.get(c.Type, c.Type), c.Size, c.LineSize, c.Associativity)
        seen[key] = seen.get(key, 0) + 1
for (lvl, typ, sz, line, assoc), n in sorted(seen.items()):
    print(f"L{lvl} {typ:<11} {sz//1024:>6} KB  line {line} B  {assoc}-way  x{n}")
