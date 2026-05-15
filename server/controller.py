"""NTCIP 1202 controller emulator + SUMO TraCI bridge.

Single-process traffic-signal controller mock that exposes an SNMP v2c agent
over UDP and drives a SUMO simulation via TraCI. All controller state is
shared between the SNMP thread and the TraCI loop through ``ControllerState``.

Run as:

    python controller.py --mode full        # SUMO-GUI + SNMP + TraCI bridge
    python controller.py --mode snmp-only   # only the SNMP agent
    python controller.py --mode bridge      # only the TraCI loop

OID layout (vendor branch 1.3.6.1.4.1.1206 = NTCIP):

    .4.2.1.1.1.0   currentPhase       Integer32   1=NS, 2=EW
    .4.2.1.1.2.0   greenTime          Integer32   seconds
    .4.2.1.1.3.0   forceAllRed        Integer32   0/1
    .4.2.1.1.4.0   greenLockPhase     Integer32   0=off, 1=NS, 2=EW
    .4.2.1.1.5.0   preemptionPhase    Integer32   0=off, 1=NS, 2=EW
    .4.2.1.1.6.0   loopSpoofMask      Integer32   4-bit (N=1, E=2, S=4, W=8)
    .4.2.1.1.99.0  sysBanner          OctetString
    .4.2.1.1.100.0 screenshotRequest  OctetString  write a filename to trigger
"""
import argparse
import asyncio
import os
import sys
import threading
import time

from pysnmp.entity import config, engine
from pysnmp.entity.rfc3413 import cmdrsp, context
from pysnmp.carrier.asyncio.dgram import udp
from pysnmp.proto import rfc1902


_SUMO_BIN = os.path.join(os.path.dirname(sys.executable), "Scripts")
if os.path.isdir(_SUMO_BIN) and _SUMO_BIN not in os.environ.get("PATH", ""):
    os.environ["PATH"] = _SUMO_BIN + os.pathsep + os.environ.get("PATH", "")


class ControllerState:
    def __init__(self):
        self.current_phase = 1
        self.green_time = 25
        self.yellow_time = 3
        self.all_red_time = 2

        self.force_all_red = 0
        self.green_lock_phase = 0
        self.preemption_phase = 0
        self.loop_spoof_mask = 0

        self.screenshot_request = b""
        self.banner = b"MUCAHIC-LAB-CTRL // NTCIP 1202 // FW 3.14 // FAB MOCKUP"

        self._lock = threading.Lock()

    def get(self, key):
        with self._lock:
            return getattr(self, key)

    def set(self, key, value, quiet=False):
        with self._lock:
            prev = getattr(self, key, None)
            setattr(self, key, value)
        if not quiet and prev != value:
            print(f"[STATE] {key} = {value!r}", flush=True)

    def snapshot(self):
        with self._lock:
            return {
                "current_phase": self.current_phase,
                "green_time": self.green_time,
                "force_all_red": self.force_all_red,
                "green_lock_phase": self.green_lock_phase,
                "preemption_phase": self.preemption_phase,
                "loop_spoof_mask": self.loop_spoof_mask,
                "screenshot_request": self.screenshot_request,
            }

    def consume_screenshot(self):
        with self._lock:
            req = self.screenshot_request
            self.screenshot_request = b""
            return req


STATE = ControllerState()


NTCIP_BASE = (1, 3, 6, 1, 4, 1, 1206, 4, 2, 1, 1)

OID_MAP = [
    (NTCIP_BASE + (1,),   "current_phase",       "int"),
    (NTCIP_BASE + (2,),   "green_time",          "int"),
    (NTCIP_BASE + (3,),   "force_all_red",       "int"),
    (NTCIP_BASE + (4,),   "green_lock_phase",    "int"),
    (NTCIP_BASE + (5,),   "preemption_phase",    "int"),
    (NTCIP_BASE + (6,),   "loop_spoof_mask",     "int"),
    (NTCIP_BASE + (99,),  "banner",              "octet"),
    (NTCIP_BASE + (100,), "screenshot_request",  "octet"),
]


def run_snmp_agent(host="127.0.0.1", port=1161):
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    snmp_engine = engine.SnmpEngine()

    config.addTransport(
        snmp_engine,
        udp.domainName,
        udp.UdpTransport().openServerMode((host, port)),
    )

    config.addV1System(snmp_engine, "ro-area", "public")
    config.addV1System(snmp_engine, "rw-area", "private")
    config.addVacmUser(snmp_engine, 2, "ro-area", "noAuthNoPriv",
                       (1, 3, 6), (1, 3, 6))
    config.addVacmUser(snmp_engine, 2, "rw-area", "noAuthNoPriv",
                       (1, 3, 6), (1, 3, 6), (1, 3, 6))

    mib_builder = snmp_engine.getMibBuilder()
    (MibScalar, MibScalarInstance) = mib_builder.importSymbols(
        "SNMPv2-SMI", "MibScalar", "MibScalarInstance"
    )

    class StateInstance(MibScalarInstance):
        def __init__(self, parent_oid, syntax, state_key):
            super().__init__(parent_oid, (0,), syntax)
            self._state_key = state_key

        def readGet(self, name, *args):
            val = STATE.get(self._state_key)
            if isinstance(val, bytes):
                return name, self.syntax.clone(val)
            return name, self.syntax.clone(int(val))

        def writeCommit(self, name, val, idx, acInfo):
            if isinstance(val, rfc1902.OctetString):
                STATE.set(self._state_key, bytes(val))
            else:
                STATE.set(self._state_key, int(val))
            return name, self.syntax.clone(val)

    for parent_oid, state_key, kind in OID_MAP:
        if kind == "int":
            syntax = rfc1902.Integer32(0)
        else:
            syntax = rfc1902.OctetString(b"")
        scalar = MibScalar(parent_oid, syntax).setMaxAccess("read-write")
        inst = StateInstance(parent_oid, syntax, state_key)
        inst.setMaxAccess("read-write")
        mib_builder.exportSymbols(
            "__MUCAHIC_NTCIP",
            **{f"node_{parent_oid[-1]}": scalar,
               f"inst_{parent_oid[-1]}": inst},
        )

    snmp_context = context.SnmpContext(snmp_engine)
    cmdrsp.GetCommandResponder(snmp_engine, snmp_context)
    cmdrsp.SetCommandResponder(snmp_engine, snmp_context)
    cmdrsp.NextCommandResponder(snmp_engine, snmp_context)
    cmdrsp.BulkCommandResponder(snmp_engine, snmp_context)

    print(f"[SNMP] listening on UDP {host}:{port}", flush=True)
    print(f"[SNMP] community ro=public, rw=private", flush=True)
    snmp_engine.transportDispatcher.jobStarted(1)
    try:
        snmp_engine.transportDispatcher.runDispatcher()
    finally:
        snmp_engine.transportDispatcher.closeDispatcher()


PHASE_NS_GREEN  = "GGggrrrrGGggrrrr"
PHASE_NS_YELLOW = "yyyyrrrryyyyrrrr"
PHASE_EW_GREEN  = "rrrrGGggrrrrGGgg"
PHASE_EW_YELLOW = "rrrryyyyrrrryyyy"
PHASE_ALL_RED   = "rrrrrrrrrrrrrrrr"


def fit_state(template, length):
    if len(template) >= length:
        return template[:length]
    return template + ("r" * (length - len(template)))


def run_traci_bridge(sumocfg_path, tl_id="center", gui=True):
    import traci

    sumo_binary = "sumo-gui" if gui else "sumo"
    sumo_cmd = [sumo_binary, "-c", sumocfg_path, "--start", "--quit-on-end"]
    if gui:
        sumo_cmd += ["--window-size", "1280,720", "--window-pos", "40,40"]

    print(f"[TRACI] launching: {' '.join(sumo_cmd)}", flush=True)
    traci.start(sumo_cmd)

    tl_ids = traci.trafficlight.getIDList()
    print(f"[TRACI] traffic lights: {tl_ids}", flush=True)
    if tl_id not in tl_ids:
        tl_id = tl_ids[0]
    print(f"[TRACI] using TL: {tl_id}", flush=True)

    state_len = len(traci.trafficlight.getRedYellowGreenState(tl_id))
    print(f"[TRACI] state string length: {state_len}", flush=True)

    phase_idx = 1
    phase_clock = 0
    sub = "green"

    step = 0
    while traci.simulation.getMinExpectedNumber() > 0 and step < 7200:
        traci.simulationStep()
        snap = STATE.snapshot()

        if snap["force_all_red"]:
            traci.trafficlight.setRedYellowGreenState(
                tl_id, fit_state(PHASE_ALL_RED, state_len)
            )
            STATE.set("current_phase", 0, quiet=True)

        elif snap["green_lock_phase"] in (1, 2):
            target = snap["green_lock_phase"]
            template = PHASE_NS_GREEN if target == 1 else PHASE_EW_GREEN
            traci.trafficlight.setRedYellowGreenState(
                tl_id, fit_state(template, state_len)
            )
            STATE.set("current_phase", target, quiet=True)

        elif snap["preemption_phase"] in (1, 2):
            target = snap["preemption_phase"]
            template = PHASE_NS_GREEN if target == 1 else PHASE_EW_GREEN
            traci.trafficlight.setRedYellowGreenState(
                tl_id, fit_state(template, state_len)
            )
            STATE.set("current_phase", target, quiet=True)

        else:
            green = snap["green_time"]
            yellow = STATE.get("yellow_time")
            allred = STATE.get("all_red_time")

            if sub == "green":
                template = PHASE_NS_GREEN if phase_idx == 1 else PHASE_EW_GREEN
                if phase_clock >= green:
                    sub = "yellow"
                    phase_clock = 0
            elif sub == "yellow":
                template = PHASE_NS_YELLOW if phase_idx == 1 else PHASE_EW_YELLOW
                if phase_clock >= yellow:
                    sub = "allred"
                    phase_clock = 0
            else:
                template = PHASE_ALL_RED
                if phase_clock >= allred:
                    phase_idx = 2 if phase_idx == 1 else 1
                    sub = "green"
                    phase_clock = 0

            traci.trafficlight.setRedYellowGreenState(
                tl_id, fit_state(template, state_len)
            )
            STATE.set("current_phase", phase_idx, quiet=True)
            phase_clock += 1

        mask = snap["loop_spoof_mask"]
        if mask:
            spawn_map = {
                0: ("r_n_s", "e_n_in"),
                1: ("r_e_w", "e_e_in"),
                2: ("r_s_n", "e_s_in"),
                3: ("r_w_e", "e_w_in"),
            }
            for bit, (route_id, edge_id) in spawn_map.items():
                if mask & (1 << bit) and step % 3 == 0:
                    veh_id = f"spoof_{bit}_{step}"
                    try:
                        traci.vehicle.add(
                            veh_id, routeID=route_id, typeID="car",
                            depart=str(step), departLane="best",
                        )
                    except traci.TraCIException:
                        pass

        req = STATE.consume_screenshot()
        if req:
            try:
                fname = req.decode("ascii", errors="ignore")
                if fname:
                    out_dir = os.path.join(
                        os.path.dirname(__file__), "..", "captures"
                    )
                    os.makedirs(out_dir, exist_ok=True)
                    out_path = os.path.abspath(os.path.join(out_dir, fname))
                    view = traci.gui.getIDList()[0]
                    traci.gui.screenshot(view, out_path)
                    print(f"[SS] saved -> {out_path}", flush=True)
            except Exception as e:
                print(f"[SS] error: {e}", flush=True)

        step += 1
        if step % 30 == 0:
            print(f"[TRACI] step={step} phase={STATE.get('current_phase')} "
                  f"force_all_red={snap['force_all_red']} "
                  f"green_lock={snap['green_lock_phase']} "
                  f"preempt={snap['preemption_phase']} "
                  f"loop_spoof=0b{snap['loop_spoof_mask']:04b}", flush=True)

    traci.close()
    print("[TRACI] simulation ended", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["snmp-only", "bridge", "full"],
                    default="full")
    ap.add_argument("--sumocfg", default=os.path.join(
        os.path.dirname(__file__), "..", "scenario", "simulation.sumocfg"))
    ap.add_argument("--port", type=int, default=1161)
    ap.add_argument("--no-gui", action="store_true")
    args = ap.parse_args()

    print("[*] MUCAHIC-LAB-CTRL // NTCIP 1202 emulator boot", flush=True)
    print(f"[*] mode={args.mode}", flush=True)

    if args.mode in ("snmp-only", "full"):
        t = threading.Thread(
            target=run_snmp_agent, args=("127.0.0.1", args.port), daemon=True
        )
        t.start()
        time.sleep(0.5)

    if args.mode in ("bridge", "full"):
        run_traci_bridge(args.sumocfg, gui=not args.no_gui)
    else:
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n[*] shutdown", flush=True)


if __name__ == "__main__":
    main()
