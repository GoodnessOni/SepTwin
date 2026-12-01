"""SepTwin's OPC UA reader. It can only read.

This class deliberately has no write, call or add/delete method, and it never touches
Node.write_value, Client.write_values or the Call service. tests/test_additions_opcua.py
checks that statically and at run time, and the server refuses writes anyway.
"""
from __future__ import annotations

import socket

from asyncua import Client, ua

from septwin.field.instruments import Measurement
from .security import LinkSecurity
from .tags import (DEFAULT_ENDPOINT, META_PLANT_TIME, NAMESPACE_URI, TAG_NAMES,
                   datetime_to_plant_time, node_id_string)

NOT_PUBLISHED = (ua.StatusCodes.BadWaitingForInitialData, ua.StatusCodes.BadNoData)


class SepTwinOpcReader:
    def __init__(self, endpoint: str = DEFAULT_ENDPOINT, security: LinkSecurity | None = None,
                 timeout_s: float = 4.0):
        self.endpoint = endpoint
        self.security = security or LinkSecurity()
        self.client = Client(endpoint, timeout=timeout_s)
        self._read_ids: list[ua.NodeId] = []
        self.ns: int | None = None

    async def connect(self):
        c, sec = self.client, self.security
        c.application_uri = "urn:septwin:twin-client"
        if sec.secure:
            from asyncua.crypto.cert_gen import setup_self_signed_certificate
            from cryptography.x509.oid import ExtendedKeyUsageOID
            sec.pki_dir.mkdir(parents=True, exist_ok=True)
            key, cert = sec.pki_dir / "client_key.pem", sec.pki_dir / "client_cert.der"
            await setup_self_signed_certificate(key, cert, c.application_uri, socket.gethostname(),
                                                [ExtendedKeyUsageOID.CLIENT_AUTH],
                                                {"countryName": "NG", "organizationName": "SepTwin",
                                                 "commonName": "SepTwin twin client"})
            await c.set_security_string(f"Basic256Sha256,SignAndEncrypt,{cert},{key}")
            c.set_user(sec.username)
            c.set_password(sec.password)
        await c.connect()
        self.ns = await c.get_namespace_index(NAMESPACE_URI)
        names = [META_PLANT_TIME] + list(TAG_NAMES)
        self._read_ids = [ua.NodeId(node_id_string(n), self.ns) for n in names]
        return self

    async def read_packet(self) -> Measurement:
        """One Read service call for the plant time and every tag. Returns a Measurement."""
        params = ua.ReadParameters()
        params.TimestampsToReturn = ua.TimestampsToReturn.Both
        for nid in self._read_ids:
            rv = ua.ReadValueId()
            rv.NodeId, rv.AttributeId = nid, ua.AttributeIds.Value
            params.NodesToRead.append(rv)
        res = await self.client.uaclient.read(params)
        t = float(res[0].Value.Value)
        values, stamps, quality = {}, {}, {}
        for tag, dv in zip(TAG_NAMES, res[1:]):
            code = dv.StatusCode.value if dv.StatusCode is not None else ua.StatusCodes.Good
            if code in NOT_PUBLISHED or dv.Value is None or dv.Value.Value is None:
                continue
            values[tag] = float(dv.Value.Value)
            stamps[tag] = datetime_to_plant_time(dv.SourceTimestamp)
            quality[tag] = "good" if dv.StatusCode.is_good() else "bad"
        return Measurement(t=t, values=values, stamps=stamps, quality=quality)

    async def disconnect(self):
        try:
            await self.client.disconnect()
        except Exception:
            pass
