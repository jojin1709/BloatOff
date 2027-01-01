"""ADB engine: detect phone, batch-list packages+sizes, disable/restore. Fast by design:
few adb calls, each returning bulk output that we parse locally."""
import ipaddress
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
import zipfile

from classifier import BloatDB, brand_key_from, classify
from models import AppItem


class AdbError(Exception):
    pass


def find_adb() -> str:
    here = os.path.dirname(os.path.abspath(__file__))
    candidates = []
    env = os.environ.get("BLOAT_ADB")
    if env:
        candidates.append(env)
    exe = "adb.exe" if os.name == "nt" else "adb"
    base = getattr(sys, "_MEIPASS", here)
    candidates += [
        os.path.join(base, "platform-tools", exe),
        os.path.join(here, "platform-tools", exe),
        os.path.join(os.getcwd(), "platform-tools", exe),
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "BloatOff", "platform-tools", exe),
    ]
    if getattr(sys, "frozen", False):
        # Bundled adb sits NEXT TO BloatOff.exe (onedir layout), which is
        # neither _MEIPASS/_internal nor necessarily the cwd.
        candidates.insert(0, os.path.join(os.path.dirname(sys.executable), "platform-tools", exe))
    for c in candidates:
        if c and os.path.isfile(c):
            return c
    found = shutil.which("adb")
    if found:
        return found
    raise AdbError(
        "adb not found. Run download_adb.py once (fetches Google platform-tools), "
        "or install Android platform-tools and add it to PATH."
    )


def ensure_adb(on_log=None):
    """Find adb, or download official Google platform-tools once (no manual PATH setup)."""
    try:
        return find_adb()
    except AdbError:
        pass
    log = on_log or (lambda m: None)
    here = os.path.dirname(os.path.abspath(__file__))
    if getattr(sys, "frozen", False):
        base = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "BloatOff")
    else:
        base = here
    dest = os.path.join(base, "platform-tools")
    os.makedirs(dest, exist_ok=True)
    archive_name = "platform-tools-latest-windows.zip" if os.name == "nt" else "platform-tools-latest-linux.zip"
    wanted = {"adb.exe", "AdbWinApi.dll", "AdbWinUsbApi.dll"} if os.name == "nt" else {"adb"}
    try:
        log("adb not found — downloading Google platform-tools (one time)…")
        archive = os.path.join(dest, "platform-tools.zip")
        urllib.request.urlretrieve(f"https://dl.google.com/android/repository/{archive_name}", archive, timeout=180)
        with zipfile.ZipFile(archive) as z:
            for name in z.namelist():
                if os.path.basename(name) in wanted:
                    with z.open(name) as src, open(os.path.join(dest, os.path.basename(name)), "wb") as out:
                        shutil.copyfileobj(src, out)
        os.remove(archive)
        log("adb installed locally. Detecting phone…")
        return find_adb()
    except Exception as e:
        raise AdbError(
            f"adb not found and auto-download failed ({e}). "
            "Run download_adb.py once, or install Android platform-tools and add it to PATH."
        )


_run = None  # set per-device serial


def _last_wifi_path():
    if getattr(sys, "frozen", False):
        return os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")),
                            "BloatOff", "last_wifi.json")
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "last_wifi.json")


def _save_last_wifi(ip, port):
    try:
        path = _last_wifi_path()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump({"ip": ip, "port": int(port or 0)}, fh)
    except (OSError, ValueError):
        pass


def _load_last_wifi():
    try:
        with open(_last_wifi_path(), encoding="utf-8") as fh:
            data = json.load(fh)
            return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


class AdbEngine:
    def __init__(self, adb_path=None, on_log=None):
        self.adb = adb_path or ensure_adb(on_log)
        self.on_log = on_log or (lambda msg: None)
        self.serial = None
        self.last_action_output = ""
        self.last_action_effective = ""

    # ---- low level -----------------------------------------------------
    _HOST_CMDS = ("devices", "pair", "connect", "disconnect", "version", "kill-server", "start-server")

    def _run(self, args, timeout=120):
        cmd = [self.adb]
        if self.serial and args and args[0] not in self._HOST_CMDS:
            cmd += ["-s", self.serial]
        cmd += args
        try:
            # CREATE_NO_WINDOW: never flash a terminal window on the user's screen.
            flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
            r = subprocess.run(cmd, capture_output=True, text=True,
                               timeout=timeout, encoding="utf-8", errors="replace",
                               creationflags=flags)
        except subprocess.TimeoutExpired:
            raise AdbError(f"Timed out running: {' '.join(args)}")
        except OSError as e:
            raise AdbError(str(e))
        out = (r.stdout or "") + (r.stderr or "")
        return out

    def _shell(self, command, timeout=300):
        return self._run(["shell", command], timeout=timeout)

    def kill_server(self):
        """Stop the ADB server completely (called when BloatOff closes, so
        nothing keeps running in the background). Best-effort, never raises."""
        try:
            self._stop_discovery()
        except Exception:
            pass
        try:
            flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
            subprocess.run([self.adb, "kill-server"], capture_output=True,
                           timeout=10, creationflags=flags)
        except Exception:
            pass

    # ---- device --------------------------------------------------------
    def devices(self):
        out = self._run(["devices"])
        devs = []
        for line in out.splitlines()[1:]:
            parts = line.split()
            if len(parts) >= 2 and parts[1] == "device":
                devs.append(parts[0])
        return devs

    @staticmethod
    def choose_device(devs):
        """Prefer a real/Wi-Fi device over an emulator when several are attached."""
        for d in devs:
            if "." in d:  # tcpip serial like 192.168.1.5:5555
                return d
        for d in devs:
            if not d.startswith("emulator-"):
                return d
        return devs[0] if devs else None

    @staticmethod
    def valid_ipv4(text):
        try:
            ipaddress.IPv4Address((text or "").strip())
            return True
        except Exception:
            return False

    @staticmethod
    def split_hostport(text):
        """Parse '192.168.1.5:5555' -> ('192.168.1.5', 5555); bare IP -> (ip, None); invalid -> None."""
        t = (text or "").strip()
        if ":" in t:
            host, _, port = t.rpartition(":")
            if AdbEngine.valid_ipv4(host) and port.isdigit() and 1 <= int(port) <= 65535:
                return host, int(port)
            return None
        if AdbEngine.valid_ipv4(t):
            return t, None
        return None

    @staticmethod
    def pair_ok(out):
        low = (out or "").lower()
        return "successfully paired" in low or ("paired" in low and "fail" not in low and "error" not in low)

    @staticmethod
    def connect_ok(out):
        low = (out or "").lower()
        return "connected to" in low or "already connected" in low

    def pair(self, ip, pairing_port, code):
        """Android 11+ wireless pairing: adb pair <ip>:<pairing_port> <6-digit code>"""
        out = self._run(["pair", f"{ip}:{pairing_port}", str(code)], timeout=30)
        return self.pair_ok(out), out.strip()

    def connect(self, ip, port):
        out = self._run(["connect", f"{ip}:{port}"], timeout=30)
        ok = self.connect_ok(out)
        if ok:
            self.serial = f"{ip}:{port}"
            _save_last_wifi(ip, port)
        return ok, out.strip()

    def disconnect(self, ip, port):
        addr = f"{ip}:{port}"
        out = self._run(["disconnect", addr], timeout=30)
        if self.serial == addr:
            self.serial = None
        return ("disconnected" in out.lower()), out.strip()

    @staticmethod
    def parse_wifi_qr(payload):
        """Parse Android pairing QR payload 'WIFI:T:WPA;S:adb-XXX;P:password;;' -> dict."""
        fields = {}
        if not payload or not payload.startswith("WIFI:"):
            return fields
        parts, cur, esc = [], "", False
        for ch in payload[5:]:
            if esc:
                cur += ch
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == ";":
                parts.append(cur)
                cur = ""
            else:
                cur += ch
        if cur:
            parts.append(cur)
        for part in parts:
            if ":" in part:
                k, v = part.split(":", 1)
                fields[k.strip().upper()] = v.strip()
        return fields

    @staticmethod
    def parse_adb_mdns(text):
        """Parse `adb mdns services` output -> [{name, kind(pairing|connect), ip, port}]"""
        out = []
        for line in (text or "").splitlines():
            m = re.match(r"^\s*(\S+)\s+(_adb-tls-(pairing|connect)\._tcp)\s+(\S+?):(\d+)\s*$", line.strip())
            if m:
                out.append({"name": m.group(1), "kind": m.group(3),
                            "ip": m.group(4), "port": int(m.group(5))})
        return out

    def _preferred_ipv4(self):
        """Local LAN IPv4 on the route toward the phone (or default route)."""
        import socket
        target = (_load_last_wifi().get("ip") or "8.8.8.8")
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            try:
                s.connect((target, 80))
                return s.getsockname()[0]
            finally:
                s.close()
        except Exception:
            return None

    def _zeroconf_discover(self, timeout_s=6):
        """Discover _adb-tls-connect/_adb-tls-pairing services via Zeroconf (works on Windows
        without Bonjour, unlike `adb mdns services` which returns empty there)."""
        import ipaddress
        import time
        from zeroconf import ServiceBrowser, ServiceListener, Zeroconf

        found = []

        class _Listener(ServiceListener):
            def add_service(self, zc, typ, name):
                try:
                    info = zc.get_service_info(typ, name, timeout=1500)
                except Exception:
                    info = None
                if not info:
                    return
                addrs = info.parsed_addresses()
                if not addrs:
                    return
                inst = name.split("._adb")[0] if "._adb" in name else name
                found.append({
                    "name": inst,
                    "kind": "pairing" if "pairing" in typ else "connect",
                    "ip": addrs[0],
                    "port": int(info.port),
                })

            def remove_service(self, zc, typ, name):
                pass

            def update_service(self, zc, typ, name):
                self.add_service(zc, typ, name)

        pref = self._preferred_ipv4()
        try:
            zc = Zeroconf(interfaces=[ipaddress.IPv4Address(pref)]) if pref else Zeroconf()
        except Exception:
            zc = Zeroconf()
        try:
            browsers = [
                ServiceBrowser(zc, "_adb-tls-connect._tcp.local.", _Listener()),
                ServiceBrowser(zc, "_adb-tls-pairing._tcp.local.", _Listener()),
            ]
            deadline = time.time() + timeout_s
            while time.time() < deadline:
                time.sleep(0.25)
        finally:
            try:
                zc.close()
            except Exception:
                pass
        return found

    # ---- raw mDNS (unicast query to a known phone IP) -------------------
    @staticmethod
    def _dns_name(data, offset):
        """Read a (possibly compressed) DNS name. Returns (name_without_trailing_dot, next_offset)."""
        labels, jumped, next_off = [], False, offset
        hops = 0
        while offset < len(data) and hops < 20:
            hops += 1
            ln = data[offset]
            if ln == 0:
                if not jumped:
                    next_off = offset + 1
                break
            if ln & 0xC0 == 0xC0:
                if offset + 1 >= len(data):
                    break
                ptr = ((ln & 0x3F) << 8) | data[offset + 1]
                if not jumped:
                    next_off = offset + 2
                offset = ptr
                jumped = True
                continue
            labels.append(data[offset + 1:offset + 1 + ln].decode("utf-8", "replace"))
            offset += 1 + ln
        return ".".join(labels), next_off

    @staticmethod
    def build_mdns_query():
        """DNS query packet: PTR for both adb TLS service types, QU bit set (unicast reply)."""
        import random
        import struct

        def qname(name):
            out = b""
            for part in name.rstrip(".").split("."):
                out += bytes([len(part)]) + part.encode()
            return out + b"\x00"

        qid = random.randint(0, 65535)
        header = struct.pack(">HHHHHH", qid, 0, 0, 2, 0, 0)
        questions = b""
        for svc in ("_adb-tls-connect._tcp.local", "_adb-tls-pairing._tcp.local"):
            questions += qname(svc) + struct.pack(">HH", 12, 0x8001)  # PTR, QU+IN
        return header + questions

    @staticmethod
    def parse_mdns_response(data):
        """Parse an mDNS response packet -> [{name, kind, ip, port}]."""
        import struct
        if len(data) < 12:
            return []
        try:
            _qid, _flags, qd, an, _ns, _ar = struct.unpack(">HHHHHH", data[:12])
        except struct.error:
            return []
        off = 12
        for _ in range(qd):
            _n, off = AdbEngine._dns_name(data, off)
            off += 4
        records = []
        for _ in range(an):
            name, off = AdbEngine._dns_name(data, off)
            if off + 10 > len(data):
                break
            rtype, _rclass, _ttl, rdlen = struct.unpack(">HHIH", data[off:off + 10])
            off += 10
            rdata_start = off
            rdata = data[off:off + rdlen]
            off += rdlen
            records.append((name, rtype, rdata_start, rdata))
        # PTR: service type -> instance. SRV: instance -> port+target. A: target -> ip.
        instances = {}  # instance_fqdn -> kind
        for name, rtype, rdata_start, _rdata in records:
            if rtype == 12:  # PTR
                target, _ = AdbEngine._dns_name(data, rdata_start)
                low = name.lower()
                if "_adb-tls-connect" in low:
                    instances[target.lower()] = "connect"
                elif "_adb-tls-pairing" in low:
                    instances[target.lower()] = "pairing"
        ips = {}
        for name, rtype, _rs, rdata in records:
            if rtype == 1 and len(rdata) == 4:
                ips[name.lower()] = ".".join(str(b) for b in rdata)
        services = []
        for name, rtype, rdata_start, rdata in records:
            if rtype != 33 or name.lower() not in instances:  # SRV
                continue
            if len(rdata) < 7:
                continue
            _prio, _weight, port = struct.unpack(">HHH", rdata[:6])
            target, _ = AdbEngine._dns_name(data, rdata_start + 6)
            ip = ips.get(target.lower(), "")
            if not ip:
                continue
            inst_name = name.split(".")[0]
            services.append({"name": inst_name, "kind": instances[name.lower()],
                             "ip": ip, "port": int(port)})
        return services

    def _unicast_discover(self, ip, timeout_s=1.2):
        """Ask the phone directly (unicast mDNS to <ip>:5353) what adb services it advertises.
        Works even when multicast discovery / Bonjour fails. Returns [] on any error."""
        if not self.valid_ipv4(ip):
            return []
        import socket
        import time
        found, seen_keys = [], set()
        query = self.build_mdns_query()
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            try:
                pref = self._preferred_ipv4()
                if pref:
                    sock.bind((pref, 0))
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                sock.settimeout(0.4)
                sock.sendto(query, (ip, 5353))
                try:
                    sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_IF,
                                    socket.inet_aton(pref))
                except Exception:
                    pass
                sock.sendto(query, ("224.0.0.251", 5353))
                deadline = time.time() + timeout_s
                sends = 1
                while time.time() < deadline:
                    try:
                        data, _addr = sock.recvfrom(65536)
                    except socket.timeout:
                        if sends < 3:
                            sends += 1
                            sock.sendto(query, (ip, 5353))
                        continue
                    except OSError:
                        break
                    for s in self.parse_mdns_response(data):
                        key = (s["name"], s["kind"], s["ip"], s["port"])
                        if key not in seen_keys:
                            seen_keys.add(key)
                            found.append(s)
            finally:
                sock.close()
        except Exception:
            pass
        return found

    # ---- port-scan fallback (last resort, no mDNS needed) ---------------
    @staticmethod
    def find_open_ports(ip, should_cancel=lambda: False, connector=None, first=30000, last=61000, on_found=None):
        """TCP-connect scan of an IPv4 phone IP. `connector(ip, port, timeout)->bool` is
        injectable for tests. `on_found(port)` runs as each open port is discovered and
        may return True to stop scanning early (the fast path for scan_and_connect).
        Returns sorted list of accepting ports found."""
        import concurrent.futures
        import socket

        def _probe(port):
            if connector is not None:
                try:
                    return port if connector(ip, port, 0.2) else None
                except Exception:
                    return None
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(0.2)
            try:
                return port if s.connect_ex((ip, port)) == 0 else None
            except OSError:
                return None
            finally:
                s.close()

        open_ports = []
        ex = concurrent.futures.ThreadPoolExecutor(max_workers=512)
        try:
            futures = [ex.submit(_probe, p) for p in range(first, last + 1)]
            for fut in concurrent.futures.as_completed(futures):
                if should_cancel():
                    break
                r = fut.result()
                if r:
                    open_ports.append(r)
                    if on_found is not None and on_found(r):
                        break  # caller already connected — stop scanning NOW
        finally:
            ex.shutdown(wait=False, cancel_futures=True)
        return sorted(open_ports)

    def scan_and_connect(self, ip, on_log=None, should_cancel=lambda: False):
        """Port-scan the phone IP and `adb connect` each accepting port the moment it is
        found, stopping at the first that works. adb itself is the oracle: only the real
        wireless-debugging port connects. Early-exit keeps this to a few seconds."""
        log = on_log or (lambda m: None)
        if not self.valid_ipv4(ip):
            return False, ""
        log(f"Scanning {ip} ports to find your phone's connect port…")
        hit = {}

        def _try(port):
            if should_cancel():
                return True
            log(f"Open port {port} on your phone — connecting…")
            ok, _msg = self.connect(ip, port)
            if ok:
                hit["addr"] = f"{ip}:{port}"
                return True
            return False

        self.find_open_ports(ip, should_cancel=should_cancel, on_found=_try)
        return (True, hit["addr"]) if "addr" in hit else (False, "")

    # ---- persistent discovery session (fast polling) ---------------------
    def _start_discovery(self):
        """Open ONE Zeroconf browser for the whole pairing wait. Services found by
        the phone's announcements accumulate in a cache that mdns_services() reads
        instantly — instead of re-discovering from scratch (6s) on every poll."""
        if getattr(self, "_disc_zc", None) is not None:
            return
        try:
            import ipaddress as _ipa
            from zeroconf import ServiceBrowser, ServiceListener, Zeroconf

            self._disc_found = []
            found = self._disc_found

            class _SessionListener(ServiceListener):
                def add_service(self, zc, typ, name):
                    try:
                        info = zc.get_service_info(typ, name, timeout=1500)
                    except Exception:
                        info = None
                    if not info:
                        return
                    addrs = info.parsed_addresses()
                    if not addrs:
                        return
                    inst = name.split("._adb")[0] if "._adb" in name else name
                    found.append({
                        "name": inst,
                        "kind": "pairing" if "pairing" in typ else "connect",
                        "ip": addrs[0],
                        "port": int(info.port),
                    })

                def remove_service(self, zc, typ, name):
                    pass

                def update_service(self, zc, typ, name):
                    self.add_service(zc, typ, name)

            pref = self._preferred_ipv4()
            try:
                zc = Zeroconf(interfaces=[_ipa.IPv4Address(pref)]) if pref else Zeroconf()
            except Exception:
                zc = Zeroconf()
            self._disc_browsers = [
                ServiceBrowser(zc, "_adb-tls-connect._tcp.local.", _SessionListener()),
                ServiceBrowser(zc, "_adb-tls-pairing._tcp.local.", _SessionListener()),
            ]
            self._disc_zc = zc
        except Exception:
            self._disc_zc = None

    def _stop_discovery(self):
        zc = getattr(self, "_disc_zc", None)
        self._disc_zc = None
        self._disc_browsers = []
        if zc is not None:
            try:
                zc.close()
            except Exception:
                pass

    def mdns_services(self):
        services = []
        if getattr(self, "_disc_zc", None) is not None:
            services += list(getattr(self, "_disc_found", []))  # instant cache snapshot
        else:
            try:
                services += self._zeroconf_discover(timeout_s=2.5)
            except Exception:
                pass
        try:
            out = self._run(["mdns", "services"], timeout=30)
            services += self.parse_adb_mdns(out)
        except Exception:
            out = ""
        seen = set()
        deduped = []
        for s in services:
            key = (s["name"], s["kind"], s["ip"], s["port"])
            if key not in seen:
                seen.add(key)
                deduped.append(s)
        return deduped, out.strip()

    def pair_with_qr(self, payload, on_log=None):
        """Full QR flow: payload -> mDNS pairing service -> pair -> mDNS connect service -> connect.
        Returns (connected: bool, message: str)."""
        log = on_log or (lambda m: None)
        fields = self.parse_wifi_qr(payload)
        ssid = fields.get("S", "")
        password = fields.get("P", "")
        if not password:
            return False, "QR has no pairing password. Scan the QR from the phone's 'Pair device with QR code' screen."
        log("QR read. Looking for your phone on Wi-Fi (mDNS)…")
        services, _raw = self.mdns_services()
        pairing = [s for s in services if s["kind"] == "pairing"]
        match = [s for s in pairing if ssid and s["name"] == ssid] or pairing
        if not match:
            return False, ("Phone pairing service not found. Keep the QR screen OPEN on your phone, "
                           "same Wi-Fi for phone and PC, then try again.")
        svc = match[0]
        log(f"Found pairing service {svc['name']} at {svc['ip']}:{svc['port']}. Pairing…")
        ok, msg = self.pair(svc["ip"], svc["port"], password)
        if not ok:
            return False, f"Pairing failed: {msg}"
        log("Paired! Finding connect service…")
        services, _raw = self.mdns_services()
        connects = [s for s in services if s["kind"] == "connect"]
        exact = [s for s in connects if ssid and s["name"] == ssid]
        same_ip = [s for s in connects if s["ip"] == svc["ip"]]
        chosen = (exact or same_ip or connects or [None])[0]
        if chosen is None:
            return False, "Paired! Now read the Connect address on the phone's main Wireless debugging screen and press Connect Only."
        ok, msg = self.connect(chosen["ip"], chosen["port"])
        if ok:
            return True, f"Connected to {chosen['ip']}:{chosen['port']}"
        return False, f"Paired, but connect failed: {msg}. Try Connect Only with the address from the phone."

    @staticmethod
    def generate_qr_payload():
        """Android-Studio-style host QR payload: WIFI:T:ADB;S:studio-<rand10>;P:<rand16>;;"""
        import secrets
        import string
        alphabet = string.ascii_letters + string.digits
        service = "studio-" + "".join(secrets.choice(alphabet) for _ in range(10))
        password = "".join(secrets.choice(alphabet) for _ in range(16))
        return f"WIFI:T:ADB;S:{service};P:{password};;", service, password

    def pair_with_generated_qr(self, payload, on_log=None, should_cancel=lambda: False, timeout_s=180, scan_after_s=15):
        """Poll mDNS for the pairing service named in our generated QR, pair, then connect.
        One persistent discovery session for the whole wait = fast polls.
        Returns (connected: bool, message: str)."""
        self._start_discovery()
        try:
            return self._pair_generated_inner(payload, on_log, should_cancel, timeout_s, scan_after_s)
        finally:
            self._stop_discovery()

    def _pair_generated_inner(self, payload, on_log, should_cancel, timeout_s, scan_after_s):
        import time
        log = on_log or (lambda m: None)
        fields = self.parse_wifi_qr(payload)
        service_name = fields.get("S", "")
        password = fields.get("P", "")
        if not service_name or not password:
            return False, "Invalid generated QR payload."
        log("QR shown — waiting for your phone to scan it…")
        start = time.time()
        svc = None
        while time.time() - start < timeout_s:
            if should_cancel():
                return False, "Cancelled."
            try:
                services, _ = self.mdns_services()
            except Exception:
                services = []
            for s in services:
                if s["kind"] == "pairing" and s["name"] == service_name:
                    svc = s
                    break
            if svc:
                break
            for _ in range(5):
                if should_cancel():
                    return False, "Cancelled."
                time.sleep(0.2)
        if svc is None:
            return False, ("Phone did not appear after scanning. Keep THIS QR on screen, phone on same Wi-Fi, "
                           "and scan again with Wireless debugging → Pair device with QR code.")
        log(f"Phone found at {svc['ip']}:{svc['port']}. Pairing…")
        ok, msg = self.pair(svc["ip"], svc["port"], password)
        if not ok:
            return False, f"Pairing failed: {msg}"
        _save_last_wifi(svc["ip"], 0)
        log("Paired! Connecting… keep the main Wireless debugging screen open on your phone.")
        start = time.time()
        last_log = start
        next_scan = start + scan_after_s  # if mDNS finds nothing quickly, port-scan the known phone IP
        while time.time() - start < 120:
            if should_cancel():
                return False, "Paired, but cancelled before connect. Press Connect Only with the address from the phone."
            try:
                services, _ = self.mdns_services()
            except Exception:
                services = []
            if not any(s["kind"] == "connect" for s in services):
                try:
                    services += self._unicast_discover(svc["ip"])
                except Exception:
                    pass
            connects = [s for s in services if s["kind"] == "connect"]
            chosen = None
            for s in connects:
                if s["name"] == service_name or s["ip"] == svc["ip"]:
                    chosen = s
                    break
            if chosen is None and len(connects) == 1:
                chosen = connects[0]  # only one connect service on the network: it is this phone
            if chosen is not None:
                ok2, msg2 = self.connect(chosen["ip"], chosen["port"])
                if ok2:
                    return True, f"Connected to {chosen['ip']}:{chosen['port']}"
                return False, f"Paired, but connect failed: {msg2}"
            if time.time() >= next_scan:
                next_scan = time.time() + 25
                ok3, addr3 = self.scan_and_connect(svc["ip"], on_log=log, should_cancel=should_cancel)
                if ok3:
                    return True, f"Connected to {addr3}"
                if should_cancel():
                    return False, "Paired, but cancelled before connect. Press Connect Only with the address from the phone."
            if time.time() - last_log > 10:
                last_log = time.time()
                seen_str = ", ".join(f"{s['kind']} {s['name']}@{s['ip']}:{s['port']}" for s in services) or "no services seen yet"
                log(f"Still waiting for your phone's connect service… ({seen_str}) Keep the main Wireless debugging screen open on the phone.")
            for _ in range(5):
                if should_cancel():
                    return False, "Paired, but cancelled before connect."
                time.sleep(0.2)
        return False, "Paired! Press Connect Only with the Connect address from the phone's main Wireless debugging screen."

    def discover_and_connect(self, on_log=None):
        """Find a paired phone on Wi-Fi via mDNS (or last known address) and adb-connect it."""
        import time
        log = on_log or (lambda m: None)
        last = _load_last_wifi()
        for attempt in range(3):
            try:
                services, _ = self.mdns_services()
            except Exception:
                services = []
            candidates = []
            if last.get("ip") and last.get("port"):
                candidates.append((last["ip"], int(last["port"])))
            for s in services:
                if s["kind"] == "connect":
                    candidates.append((s["ip"], s["port"]))
            seen = set()
            for ip, port in candidates:
                if (ip, port) in seen or not port:
                    continue
                seen.add((ip, port))
                log(f"Found your phone at {ip}:{port} — connecting…")
                ok, _msg = self.connect(ip, port)
                if ok:
                    return True, f"{ip}:{port}"
            # mDNS found nothing usable: ask the known phone IP directly, then port-scan it.
            phone_ip = (last.get("ip") or "")
            if phone_ip and self.valid_ipv4(phone_ip):
                for s in self._unicast_discover(phone_ip):
                    if s["kind"] == "connect":
                        log(f"Found your phone at {s['ip']}:{s['port']} — connecting…")
                        ok, _msg = self.connect(s["ip"], s["port"])
                        if ok:
                            return True, f"{s['ip']}:{s['port']}"
                if attempt == 1:  # scan once, mid-way through the retries
                    ok, addr = self.scan_and_connect(phone_ip, on_log=log)
                    if ok:
                        return True, addr
            if attempt < 2:
                time.sleep(1.5)
        return False, ""

    def require_device(self):
        devs = self.devices()
        if not devs:
            raise AdbError(
                "No phone detected. USB: plug cable + allow USB debugging. "
                "Or Wi-Fi: tap 'Connect via Wi-Fi' and enter the IP/port shown on your phone "
                "(Developer Options → Wireless debugging)."
            )
        # Device picker: respect a serial the user chose in the UI when it's attached.
        if self.serial and self.serial in devs:
            return self.serial
        self.serial = self.choose_device(devs)
        return self.serial

    def device_info(self):
        out = self._shell(
            "getprop ro.product.brand; getprop ro.product.model; "
            "getprop ro.product.manufacturer; getprop ro.build.version.release; "
            "getprop ro.build.version.sdk; df /data | tail -1"
        )
        lines = [l.strip() for l in out.splitlines() if l.strip()]
        vals = (lines + [""] * 6)[:6]
        storage = ""
        storage_used = ""
        storage_pct = 0
        if len(lines) >= 6:
            parts = lines[5].split()
            if len(parts) >= 2:
                storage = parts[1]
            if len(parts) >= 4:
                storage_used = parts[2]
                for tok in parts:  # the Use% column is not always at a fixed index
                    if tok.endswith("%"):
                        try:
                            storage_pct = int(tok.rstrip("%"))
                        except ValueError:
                            storage_pct = 0
                        break
        # df reports 1K-blocks. Keep raw strings (compat) AND clean KB numbers
        # so the UI can show human sizes like "22.1 GB", never raw block counts.
        try:
            total_kb = int(storage)
        except (TypeError, ValueError):
            total_kb = 0
        try:
            used_kb = int(storage_used)
        except (TypeError, ValueError):
            used_kb = 0
        if not storage_pct and total_kb:
            storage_pct = round(used_kb * 100 / total_kb)
        return {
            "brand": vals[0], "model": vals[1], "manufacturer": vals[2],
            "android": vals[3], "sdk": vals[4], "storage_total": storage,
            "storage_used": storage_used, "storage_pct": storage_pct,
            "storage_total_kb": total_kb, "storage_used_kb": used_kb,
            "storage_free_kb": max(total_kb - used_kb, 0),
        }

    # ---- parsing (pure functions, unit-tested) -------------------------
    @staticmethod
    def parse_pm_list(text):
        """pm list packages -f output -> [(package, path)]"""
        out = []
        for line in text.splitlines():
            line = line.strip()
            if line.startswith("package:") and "=" in line:
                path, pkg = line[len("package:"):].rsplit("=", 1)
                out.append((pkg.strip(), path.strip()))
        return out

    @staticmethod
    def parse_du(text):
        """du -sk output -> {path: size_kb}"""
        out = {}
        for line in text.splitlines():
            parts = line.split()
            if len(parts) >= 2 and parts[0].isdigit():
                out[parts[1]] = int(parts[0])
        return out

    @staticmethod
    def parse_dumpsys_packages(text):
        """Bulk dumpsys parse -> {package: dict(codePath, installer, first, last, system)}"""
        out = {}
        blocks = re.split(r"\n\s*Package \[", text)
        for block in blocks[1:]:
            m = re.match(r"([^\]]+)\]", block)
            if not m:
                continue
            pkg = m.group(1).strip()
            # block is truncated at the first blank-ish section end; keep head only
            head = block[:6000]

            def grab(pat):
                mm = re.search(pat, head)
                return mm.group(1).strip() if mm else ""

            flags = grab(r"flags=\[([^\]]*)\]")
            # Older Android dumpsys includes application-label; newer does not.
            label = grab(r"application-label(?:Ref)?='([^']+)'") or grab(r"application-label=(\S+)")
            out[pkg] = {
                "code_path": grab(r"codePath=(\S+)"),
                "installer": grab(r"installerPackageName=(\S+)"),
                "first": grab(r"firstInstallTime=(\S+)"),
                "last": grab(r"lastUpdateTime=(\S+)"),
                "system": "SYSTEM" in flags,
                "label": label,
            }
        return out

    # ---- scan ----------------------------------------------------------
    def scan(self, db: BloatDB, on_app=None, should_cancel=lambda: False):
        """Yield classified AppItems progressively. Batched adb calls only."""
        self.require_device()
        info = self.device_info()
        bkey = brand_key_from(info["brand"], info["model"])
        self.on_log(f"Phone: {info['brand']} {info['model']} (Android {info['android']})")
        brand_entries = getattr(db, "brands", {}).get(bkey, []) if db is not None else []
        if brand_entries:
            self.on_log(f"Detected {info['brand'] or bkey} — using its {len(brand_entries)}-package brand list on top of the UAD base database.")
        else:
            self.on_log(f"Detected {info['brand'] or bkey} — using the generic + UAD base database (no brand-specific list).")

        self.on_log("Listing packages (1 call)...")
        packages = self.parse_pm_list(self._shell("pm list packages -f"))
        if should_cancel():
            return info, []
        self.on_log(f"{len(packages)} packages found. Measuring sizes (1 call)...")
        sizes = self.parse_du(self._shell(
            "for d in $(pm list packages -f | sed 's/^package://; s/=[^=]*$//'); "
            "do du -sk \"$d\" 2>/dev/null; done"
        ))
        if should_cancel():
            return info, []
        self.on_log("Reading install details (1 call)...")
        details = self.parse_dumpsys_packages(self._shell("dumpsys package packages", timeout=300))

        apps = []
        for pkg, path in packages:
            d = details.get(pkg, {})
            app = AppItem(
                package=pkg,
                label=d.get("label", ""),
                path=path or d.get("code_path", ""),
                size_kb=sizes.get(path, 0),
                system=d.get("system", path.startswith(("/system", "/product", "/vendor", "/apex", "/system_ext"))),
                installer=d.get("installer", ""),
                first_install=d.get("first", ""),
                last_update=d.get("last", ""),
            )
            classify(app, db, bkey)
            apps.append(app)
            if on_app:
                on_app(app)
        return info, apps

    # ---- actions -------------------------------------------------------
    @staticmethod
    def clean_pm_error(out):
        """Pull the one useful line out of pm output (skip Java stack traces
        and the generic 'Exception occurred while executing' header line)."""
        lines = [l.strip() for l in (out or "").splitlines() if l.strip()]
        for s in lines:  # strongest signals first
            low = s.lower()
            if any(k in low for k in ("securityexception", "failed", "failure",
                                       "permission denial")):
                return s[:180]
        for s in lines:
            low = s.lower()
            if ("error" in low or "exception" in low) and "exception occurred while" not in low:
                return s[:180]
        return lines[0][:180] if lines else "device refused"

    def disable(self, package):
        out = self._shell(f"pm disable-user --user 0 {package}")
        self.last_action_output = out
        return "disabled" in out.lower() or "Success" in out

    def uninstall_for_user(self, package):
        out = self._shell(f"pm uninstall -k --user 0 {package}")
        self.last_action_output = out
        return "Success" in out

    def restore(self, package):
        out1 = self._shell(f"pm enable {package}")
        out2 = self._shell(f"pm install-existing {package}")
        return "Success" in (out1 + out2) or "enabled" in out1.lower()

    def apply(self, item: AppItem, action: str) -> bool:
        """Disable (or uninstall). If the phone refuses Disable — common for
        persistent apps: 'SecurityException: Shell cannot change component
        state' — automatically fall back to Uninstall-for-user (-k keeps data,
        fully restorable). Sets last_action_output / last_action_effective."""
        self.last_action_output = ""
        self.last_action_effective = action
        if action == "disable":
            if self.disable(item.package):
                item.status = "disabled"
                return True
            refused = self.clean_pm_error(getattr(self, "last_action_output", ""))
            self.on_log(f"{item.package}: disable refused ({refused}) — trying uninstall instead…")
            if self.uninstall_for_user(item.package):
                item.status = "removed"
                self.last_action_effective = "uninstall"
                return True
            return False
        if action == "uninstall":
            if self.uninstall_for_user(item.package):
                item.status = "removed"
                return True
            return False
        if action == "restore":
            ok = self.restore(item.package)
            if ok:
                item.status = "active"
            return ok
        return False
