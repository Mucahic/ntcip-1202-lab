"""SNMP recon against the NTCIP controller.

Banner grab, current-phase read, OID walk and a short community-string
evaluation. Run with the controller (``server/controller.py --mode full``
or ``--mode snmp-only``) already listening on UDP/1161.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

from snmp_client import OIDS, NTCIP_BASE, get_sync, walk_sync, RO, RW


def banner(title):
    print()
    print("-" * 72)
    print(f"  {title}")
    print("-" * 72)


def main():
    banner("STEP 1 // SNMP banner grabbing")
    print(f"  target: 127.0.0.1:1161  community: {RO}")
    print(f"  OID   : {OIDS['sysBanner']}  (vendor branch 1.3.6.1.4.1.1206 = NTCIP)")
    val = get_sync(OIDS["sysBanner"])
    print(f"  -> {val.prettyPrint()}")

    banner("STEP 2 // current phase + timing")
    cp = get_sync(OIDS["currentPhase"])
    gt = get_sync(OIDS["greenTime"])
    print(f"  currentPhase = {cp.prettyPrint()}   (1=NS green, 2=EW green)")
    print(f"  greenTime    = {gt.prettyPrint()} s")

    banner("STEP 3 // OID walk (.1.3.6.1.4.1.1206.4.2.1.1)")
    print(f"  {'LABEL':<22} {'OID':<38}  VALUE")
    print(f"  {'-'*22} {'-'*38}  {'-'*24}")
    for label, oid, value in walk_sync(NTCIP_BASE):
        short = value if len(value) < 40 else value[:37] + "..."
        print(f"  {label:<22} {oid:<38}  {short}")

    banner("STEP 4 // community-string evaluation")
    print(f"  read-only  community : '{RO}'   -> all OIDs readable")
    print(f"  read-write community : '{RW}'  -> all OIDs writable")
    print(f"  default in NTCIP 1202 implementations is the same.")
    print(f"  attacker has full control of this controller.")
    print()


if __name__ == "__main__":
    main()
