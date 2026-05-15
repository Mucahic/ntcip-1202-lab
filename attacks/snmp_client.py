"""Asynchronous SNMP v2c client for the lab.

Pure-Python wrapper around pysnmp's asyncio hlapi. Provides simple
``snmp_get`` / ``snmp_set`` / ``snmp_walk`` coroutines and synchronous
helpers so the attack scripts can be one-liners.
"""
import asyncio

from pysnmp.hlapi.asyncio import (
    SnmpEngine, CommunityData, UdpTransportTarget, ContextData,
    ObjectType, ObjectIdentity, Integer32, OctetString,
    getCmd, setCmd, nextCmd,
)


HOST = ("127.0.0.1", 1161)
RO = "public"
RW = "private"

NTCIP_BASE = "1.3.6.1.4.1.1206.4.2.1.1"

OIDS = {
    "currentPhase":      f"{NTCIP_BASE}.1.0",
    "greenTime":         f"{NTCIP_BASE}.2.0",
    "forceAllRed":       f"{NTCIP_BASE}.3.0",
    "greenLockPhase":    f"{NTCIP_BASE}.4.0",
    "preemptionPhase":   f"{NTCIP_BASE}.5.0",
    "loopSpoofMask":     f"{NTCIP_BASE}.6.0",
    "sysBanner":         f"{NTCIP_BASE}.99.0",
    "screenshotRequest": f"{NTCIP_BASE}.100.0",
}


async def snmp_get(oid, community=RO):
    err_ind, err_st, _, var_binds = await getCmd(
        SnmpEngine(),
        CommunityData(community, mpModel=1),
        UdpTransportTarget(HOST),
        ContextData(),
        ObjectType(ObjectIdentity(oid)),
    )
    if err_ind:
        raise RuntimeError(f"SNMP error: {err_ind}")
    if err_st:
        raise RuntimeError(f"SNMP status: {err_st.prettyPrint()}")
    return var_binds[0][1]


async def snmp_set(oid, value, community=RW):
    if isinstance(value, int):
        v = Integer32(value)
    elif isinstance(value, (bytes, str)):
        v = OctetString(value)
    else:
        v = value
    err_ind, err_st, _, var_binds = await setCmd(
        SnmpEngine(),
        CommunityData(community, mpModel=1),
        UdpTransportTarget(HOST),
        ContextData(),
        ObjectType(ObjectIdentity(oid), v),
    )
    if err_ind:
        raise RuntimeError(f"SNMP error: {err_ind}")
    if err_st:
        raise RuntimeError(f"SNMP set status: {err_st.prettyPrint()}")
    return var_binds[0][1]


async def snmp_walk(base_oid=NTCIP_BASE, community=RO):
    results = []
    for label, oid in OIDS.items():
        try:
            val = await snmp_get(oid, community=community)
            results.append((label, oid, val.prettyPrint()))
        except Exception as e:
            results.append((label, oid, f"<err {e}>"))
    return results


def get_sync(oid):
    return asyncio.run(snmp_get(oid))


def set_sync(oid, value):
    return asyncio.run(snmp_set(oid, value))


def walk_sync(base_oid=NTCIP_BASE):
    return asyncio.run(snmp_walk(base_oid))
