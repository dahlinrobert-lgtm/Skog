"""Bounded offline PE32+ ordinary-import census, not a loader or trust verifier.

Only supplied transient synthetic binary bytes are inspected. No file openings,
DLL resolution/loading, process, network, certificate or signature operation.
Unsupported bound/delay/managed imports and ambiguous mappings fail closed.
"""
if __name__ == "__main__":
    print('{"decision":"HOLD","reason":"inert_dependency_contract"}')
    raise SystemExit(2)

import hashlib
import re
import struct

MAX_BYTES = 4 * 1024 * 1024
MAX_SECTIONS = 96
MAX_DLLS = 32
MAX_THUNKS = 4096
MAX_NAME = 256


# Deliberately finite indicators, not a complete catalogue of network routes.
NETWORK_MODULES = frozenset(b"ws2_32.dll wsock32.dll winhttp.dll wininet.dll urlmon.dll dnsapi.dll iphlpapi.dll netapi32.dll rasapi32.dll".split())
DYNAMIC_SYMBOLS = frozenset(b"GetProcAddress LoadLibraryA LoadLibraryW LoadLibraryExA LoadLibraryExW LdrLoadDll LdrGetProcedureAddress".split())
NETWORK_SYMBOLS = frozenset(b"socket WSASocketA WSASocketW connect WSAConnect send sendto recv recvfrom getaddrinfo GetAddrInfoW WSAStartup WinHttpOpen WinHttpConnect WinHttpSendRequest InternetOpenA InternetOpenW InternetConnectA InternetConnectW HttpSendRequestA HttpSendRequestW DnsQuery_A DnsQuery_W".split())


def _report(reason, digest=None, imports=(), indicators=None):
    return {"decision": "HOLD", "reason": reason, "binary_sha256": digest,
            "ordinary_imports": imports, "ordinary_import_count": sum(n for _, n in imports),
            "static_indicators": indicators,
            "static_indicators_complete_for_layout": indicators is not None,
            "static_indicators_prove_no_egress": False,
            "actual_dependency_provenance_verified": False, "actual_runtime_provenance_verified": False,
            "actual_network_isolation_verified": False, "hard_os_deadline_verified": False,
            "native_binding_authorized": False, "census_authorized": False,
            "listing_authorized": False, "download_authorized": False}


def inspect_fixture(image):
    """Return normalized module names, counts, finite indicators and digest, always HOLD.

    This is a conservative layout subset, not a complete PE validity decision.
    Ordinary imports do not capture dynamic loading, forwarders, transitive
    dependencies, API-set resolution, signatures or actual loaded module paths.
    """
    if type(image) is not bytes or not 256 <= len(image) <= MAX_BYTES:
        return _report("image_size_rejected")
    digest = hashlib.sha256(image).hexdigest()
    try:
        def require(condition):
            if not condition:
                raise ValueError("unsupported PE layout")

        def u16(p):
            return struct.unpack_from("<H", image, p)[0]

        def u32(p):
            return struct.unpack_from("<I", image, p)[0]

        require(image[:2] == b"MZ")
        pe = u32(60)
        require(64 <= pe <= len(image) - 24 and image[pe:pe + 4] == b"PE\0\0")
        count, optional_size, flags = u16(pe + 6), u16(pe + 20), u16(pe + 22)
        require(u16(pe + 4) == 0x8664 and 1 <= count <= MAX_SECTIONS and flags & 2 and not flags & 0x2000)
        opt = pe + 24
        table = opt + optional_size
        require(112 + 16 * 8 <= optional_size and table + count * 40 <= len(image) and u16(opt) == 0x20B)
        image_size, headers = u32(opt + 56), u32(opt + 60)
        require(table + count * 40 <= headers <= len(image) and headers < image_size <= 0xFFFFFFFF)
        require(u32(opt + 108) == 16)
        directories = tuple((u32(opt + 112 + i * 8), u32(opt + 116 + i * 8)) for i in range(16))
        require(all(directories[i] == (0, 0) for i in (11, 13, 14)))
        sections = []
        for i in range(count):
            p = table + 40 * i
            virtual_size, rva, raw_size, raw = struct.unpack_from("<IIII", image, p + 8)
            extent = max(virtual_size, raw_size)
            require(extent > 0 and headers <= rva < image_size and extent <= image_size - rva)
            require(raw_size == 0 or headers <= raw <= len(image) - raw_size)
            sections.append((rva, extent, raw, raw_size))
        for i, (va, extent, raw, size) in enumerate(sections):
            for vb, extb, rb, sb in sections[:i]:
                require(va + extent <= vb or vb + extb <= va)
                require(not size or not sb or raw + size <= rb or rb + sb <= raw)

        def location(rva, size):
            require(0 < size and 0 < rva <= 0xFFFFFFFF and size <= 0x100000000 - rva)
            matches = [(raw + rva - va, raw + length) for va, _, raw, length in sections
                       if length and va <= rva and rva - va <= length - size]
            require(len(matches) == 1)
            return matches[0]

        def string(rva, max_len):
            p, end = location(rva, 1)
            nul = image.find(b"\0", p, min(end, p + max_len + 1))
            require(p < nul <= p + max_len)
            return image[p:nul]

        import_rva, import_size = directories[1]
        require(import_size >= 40)
        p, _ = location(import_rva, import_size)
        modules = {}
        total = 0
        indicators = dict(network_module_count=0, network_named_thunk_count=0,
                          dynamic_loader_thunk_count=0, ordinal_thunk_count=0,
                          api_set_module_count=0)
        terminated = False
        for i in range(min(import_size // 20, MAX_DLLS + 1)):
            lookup, stamp, forward, name, iat = struct.unpack_from("<IIIII", image, p + i * 20)
            if (lookup, stamp, forward, name, iat) == (0, 0, 0, 0, 0):
                terminated = True
                break
            require(len(modules) < MAX_DLLS and stamp == 0 and forward in (0, 0xFFFFFFFF) and name and iat)
            dll = string(name, 80).lower()
            require(re.fullmatch(rb"[a-z0-9][a-z0-9_.-]*\.dll", dll) and b".." not in dll)
            require(dll not in modules)
            indicators["network_module_count"] += int(dll in NETWORK_MODULES)
            indicators["api_set_module_count"] += int(dll.startswith((b"api-ms-", b"ext-ms-")))
            lookup = lookup or iat
            n = 0
            while True:
                require(total <= MAX_THUNKS)
                index = n * 8
                a, _ = location(lookup + index, 8)
                b, _ = location(iat + index, 8)
                value = struct.unpack_from("<Q", image, a)[0]
                require(value == struct.unpack_from("<Q", image, b)[0])
                if value == 0:
                    break
                require(total < MAX_THUNKS)
                if value & (1 << 63):
                    require(value & 0x7FFFFFFFFFFF0000 == 0 and value & 0xFFFF != 0)
                    indicators["ordinal_thunk_count"] += 1
                else:
                    require(value <= 0xFFFFFFFD)
                    location(value, 3)  # hint plus first name byte
                    symbol = string(value + 2, MAX_NAME)
                    require(all(32 < c < 127 for c in symbol))
                    indicators["network_named_thunk_count"] += int(symbol in NETWORK_SYMBOLS)
                    indicators["dynamic_loader_thunk_count"] += int(symbol in DYNAMIC_SYMBOLS)
                n += 1
                total += 1
            require(n > 0)
            modules[dll] = n
        require(terminated and modules)
        return _report("ordinary_imports_observed", digest, tuple((name.decode("ascii"), n) for name, n in sorted(modules.items())), indicators)
    except (ValueError, struct.error):
        return _report("unsupported_pe_layout", digest)
