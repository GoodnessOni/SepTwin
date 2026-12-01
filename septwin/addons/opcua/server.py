"""Simulated plant OPC UA server for vessel V-101 (all values simulated).

The server plays the role of the flow station's RTU/DCS gateway. Only the plant side of the
simulation updates the values (in-process, not over the wire). Every variable is CurrentRead
only and every session gets the read-only permission ruleset, so no OPC UA client, including
SepTwin, can write a value, call a method or change the address space.

Run on its own (free-running plant, for UaExpert or any OPC UA client):
    python -m septwin.addons.opcua.server --scenario surge --seed 2 --speed 10
"""
from __future__ import annotations

import argparse
import asyncio
import logging
import socket
from pathlib import Path

from asyncua import Server, ua

from .security import LinkSecurity, ReadOnlyRuleset, ReadOnlyUserManager
from .tags import (DEFAULT_ENDPOINT, META_PLANT_TIME, META_SAMPLES, META_SIMULATED,
                   NAMESPACE_URI, TAGS, TAG_NAMES, node_id_string, plant_time_to_datetime)

READ_ONLY_ACCESS = ua.AccessLevel.CurrentRead.mask   # bit 0 only: no CurrentWrite, no HistoryWrite


class PlantOpcServer:
    def __init__(self, endpoint: str = DEFAULT_ENDPOINT, security: LinkSecurity | None = None):
        self.endpoint = endpoint
        self.security = security or LinkSecurity()
        self.server: Server | None = None
        self.ns: int | None = None
        self.nodes: dict[str, object] = {}
        self.samples = 0

    async def start(self):
        sec = self.security
        um = ReadOnlyUserManager(sec.username, sec.password, allow_anonymous=not sec.secure)
        srv = Server(user_manager=um)
        await srv.init()
        self.server = srv
        srv.set_endpoint(self.endpoint)
        srv.set_server_name("SepTwin simulated flow station (V-101), read-only, all values simulated")
        await srv.set_application_uri("urn:septwin:plant-server")
        if sec.secure:
            from asyncua.crypto.cert_gen import setup_self_signed_certificate
            from cryptography.x509.oid import ExtendedKeyUsageOID
            sec.pki_dir.mkdir(parents=True, exist_ok=True)
            key, cert = sec.pki_dir / "server_key.pem", sec.pki_dir / "server_cert.der"
            await setup_self_signed_certificate(key, cert, "urn:septwin:plant-server", socket.gethostname(),
                                                [ExtendedKeyUsageOID.SERVER_AUTH],
                                                {"countryName": "NG", "organizationName": "SepTwin",
                                                 "commonName": "SepTwin plant server"})
            await srv.load_certificate(str(cert))
            await srv.load_private_key(str(key))
            srv.set_security_policy([ua.SecurityPolicyType.Basic256Sha256_SignAndEncrypt],
                                    permission_ruleset=ReadOnlyRuleset())
            srv.set_identity_tokens([ua.UserNameIdentityToken])
        else:
            srv.set_security_policy([ua.SecurityPolicyType.NoSecurity], permission_ruleset=ReadOnlyRuleset())
            srv.set_identity_tokens([ua.AnonymousIdentityToken])
        self.ns = await srv.register_namespace(NAMESPACE_URI)
        station = await srv.nodes.objects.add_folder(ua.NodeId("FlowStation", self.ns), "FlowStation")
        vessel = await station.add_object(ua.NodeId("V-101", self.ns), "V-101")
        for tag, unit, desc in TAGS:
            var = await vessel.add_variable(ua.NodeId(node_id_string(tag), self.ns), tag,
                                            ua.Variant(0.0, ua.VariantType.Double))
            await var.write_attribute(ua.AttributeIds.Description,
                                      ua.DataValue(ua.Variant(ua.LocalizedText(f"{desc} [{unit}] (simulated)"))))
            await self._bad(var, ua.StatusCodes.BadWaitingForInitialData)
            self.nodes[tag] = var
        for name, init, vt in ((META_PLANT_TIME, 0.0, ua.VariantType.Double),
                               (META_SAMPLES, 0, ua.VariantType.UInt64),
                               (META_SIMULATED, True, ua.VariantType.Boolean)):
            var = await vessel.add_variable(ua.NodeId(node_id_string(name), self.ns), name, ua.Variant(init, vt))
            self.nodes[name] = var
        # read-only at the node level too (defence in depth with the permission ruleset)
        for var in self.nodes.values():
            await var.write_attribute(ua.AttributeIds.AccessLevel,
                                      ua.DataValue(ua.Variant(READ_ONLY_ACCESS, ua.VariantType.Byte)))
            await var.write_attribute(ua.AttributeIds.UserAccessLevel,
                                      ua.DataValue(ua.Variant(READ_ONLY_ACCESS, ua.VariantType.Byte)))
        await srv.start()
        return self

    async def _bad(self, var, code):
        await self._set(var.nodeid, ua.DataValue(StatusCode=ua.StatusCode(code)))

    async def _set(self, nodeid, dv):
        # internal write by the plant side; it does not go through the client permission checks
        await self.server.write_attribute_value(nodeid, dv)

    async def publish(self, m) -> None:
        """Publish one measurement packet (plant side). Tags missing from the packet are marked
        BadWaitingForInitialData so a reader can tell 'not published yet' from a real value."""
        unknown = set(m.values) - set(TAG_NAMES)
        if unknown:
            raise KeyError("Measurement has tags the server does not publish: " + ", ".join(sorted(unknown)))
        srv = self.server
        now = plant_time_to_datetime(m.t)
        for tag in TAG_NAMES:
            node = self.nodes[tag]
            if tag in m.values:
                good = m.quality.get(tag, "good") == "good"
                dv = ua.DataValue(ua.Variant(float(m.values[tag]), ua.VariantType.Double),
                                  StatusCode=ua.StatusCode(ua.StatusCodes.Good if good else ua.StatusCodes.Bad),
                                  SourceTimestamp=plant_time_to_datetime(m.stamps[tag]),
                                  ServerTimestamp=now)
            else:
                dv = ua.DataValue(StatusCode=ua.StatusCode(ua.StatusCodes.BadWaitingForInitialData),
                                  ServerTimestamp=now)
            await srv.write_attribute_value(node.nodeid, dv)
        self.samples += 1
        await srv.write_attribute_value(self.nodes[META_SAMPLES].nodeid,
                                        ua.DataValue(ua.Variant(self.samples, ua.VariantType.UInt64),
                                                     SourceTimestamp=now, ServerTimestamp=now))
        # plant time last: a reader that sees the new time also sees the new packet
        await srv.write_attribute_value(self.nodes[META_PLANT_TIME].nodeid,
                                        ua.DataValue(ua.Variant(float(m.t), ua.VariantType.Double),
                                                     SourceTimestamp=now, ServerTimestamp=now))

    async def stop(self):
        if self.server is not None:
            await self.server.stop()
            self.server = None


async def free_run(scenario: str, seed: int, speed: float, endpoint: str, security: LinkSecurity,
                   max_steps: int | None = None):
    """Run the simulated plant on its own clock and publish every 1 s plant step."""
    from septwin.demo.session import _make_scenario
    spec = _make_scenario(scenario)
    station = spec.station(dp_fitted=True, seed=seed)
    ps = await PlantOpcServer(endpoint, security).start()
    print(f"Simulated plant OPC UA server at {endpoint} (security: {security.mode}, read-only). "
          f"Scenario {scenario}, seed {seed}, {speed:g}x. All values simulated. Ctrl+C to stop.")
    loop = asyncio.get_running_loop()
    t_wall0, n = loop.time(), 0
    try:
        while station.t < spec.duration_s and (max_steps is None or n < max_steps):
            await ps.publish(station.step())
            n += 1
            delay = t_wall0 + n / speed - loop.time()
            if delay > 0:
                await asyncio.sleep(delay)
    finally:
        await ps.stop()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--scenario", default="surge")
    ap.add_argument("--seed", type=int, default=2)
    ap.add_argument("--speed", type=float, default=1.0, help="plant seconds per wall second")
    ap.add_argument("--endpoint", default=DEFAULT_ENDPOINT)
    ap.add_argument("--security", choices=("none", "sign-encrypt"), default=None)
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.WARNING)
    try:
        asyncio.run(free_run(a.scenario, a.seed, a.speed, a.endpoint, LinkSecurity.from_env(a.security)))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
