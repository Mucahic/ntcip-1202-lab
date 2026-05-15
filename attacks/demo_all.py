"""Run every attack in sequence and grab a screenshot for each.

Prerequisite: ``server/controller.py --mode full`` is running so that the
SUMO-GUI window and the SNMP agent are both up.

    Terminal 1:  python ../server/controller.py --mode full
    Terminal 2:  python demo_all.py
"""
import argparse
import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

from snmp_client import OIDS, snmp_set


async def step(label, secs, *snmp_calls, screenshot_name=None):
    print()
    print("=" * 72)
    print(f"  {label}")
    print("=" * 72)
    for oid, val in snmp_calls:
        print(f"  snmpset -> {oid} = {val}")
        await snmp_set(oid, val)
    print(f"  ... waiting {secs}s")
    await asyncio.sleep(secs)
    if screenshot_name:
        await snmp_set(OIDS["screenshotRequest"], screenshot_name)
        print(f"  [+] screenshot triggered: {screenshot_name}")
        await asyncio.sleep(2)


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--baseline-wait", type=int, default=10)
    ap.add_argument("--attack-wait", type=int, default=12)
    args = ap.parse_args()

    print("=" * 72)
    print("  MUCAHIC // LAB - DOSSIER-08 demo orchestrator")
    print("=" * 72)

    await step("RESET // initial", 1,
               (OIDS["forceAllRed"], 0),
               (OIDS["greenLockPhase"], 0),
               (OIDS["preemptionPhase"], 0),
               (OIDS["loopSpoofMask"], 0))

    await step("BASELINE // normal cycle", args.baseline_wait,
               screenshot_name="baseline.png")

    await step("ATTACK // ETERNAL RED (gridlock)", args.attack_wait,
               (OIDS["forceAllRed"], 1),
               screenshot_name="attack_eternal_red.png")
    await step("RESET // clear gridlock", 4,
               (OIDS["forceAllRed"], 0))

    await step("ATTACK // GREEN FOREVER (NS)", args.attack_wait,
               (OIDS["greenLockPhase"], 1),
               screenshot_name="attack_green_forever_ns.png")
    await step("RESET // clear lock", 4,
               (OIDS["greenLockPhase"], 0))

    await step("ATTACK // PREEMPTION SPAM (EW override)", args.attack_wait,
               (OIDS["preemptionPhase"], 2),
               screenshot_name="attack_preemption.png")
    await step("RESET // clear preemption", 4,
               (OIDS["preemptionPhase"], 0))

    await step("ATTACK // LOOP SPOOF (NS mask=0b0101)", args.attack_wait,
               (OIDS["loopSpoofMask"], 5),
               screenshot_name="attack_loop_spoof.png")
    await step("RESET // clear loop spoof", 4,
               (OIDS["loopSpoofMask"], 0))

    print()
    print("=" * 72)
    print("  ALL SCENES DONE // check the captures/ directory")
    print("=" * 72)


if __name__ == "__main__":
    asyncio.run(main())
