"""Security settings for the OPC UA link.

Two modes:
- "none" (default for the laptop demo): SecurityPolicy None, anonymous, bound to 127.0.0.1 only.
  Acceptable only because client and server are on the same machine and the plant is simulated.
- "sign-encrypt": Basic256Sha256 SignAndEncrypt with self-signed application certificates and a
  username/password. Anonymous is refused. This is the mode a real site would start from.

In both modes the server applies a read-only permission ruleset to every session: Write, Call,
AddNodes, DeleteNodes, AddReferences, DeleteReferences and HistoryUpdate are refused with
BadUserAccessDenied, and every variable is CurrentRead only. That is the ISA/IEC 62443 idea of a
one-way conduit from the control zone to the advisory zone, at the protocol level.
"""
from __future__ import annotations

import hmac
import os
from dataclasses import dataclass
from pathlib import Path

from asyncua import ua
from asyncua.crypto.permission_rules import PermissionRuleset, User, UserRole

PKI_DIR = Path(os.environ.get("SEPTWIN_OPC_PKI", Path(__file__).resolve().parents[3] / "addons" / "opcua" / "pki"))

READ_ONLY_REQUESTS = frozenset(ua.NodeId(i) for i in (
    ua.ObjectIds.CreateSessionRequest_Encoding_DefaultBinary,
    ua.ObjectIds.CloseSessionRequest_Encoding_DefaultBinary,
    ua.ObjectIds.ActivateSessionRequest_Encoding_DefaultBinary,
    ua.ObjectIds.GetEndpointsRequest_Encoding_DefaultBinary,
    ua.ObjectIds.FindServersRequest_Encoding_DefaultBinary,
    ua.ObjectIds.ReadRequest_Encoding_DefaultBinary,
    ua.ObjectIds.BrowseRequest_Encoding_DefaultBinary,
    ua.ObjectIds.BrowseNextRequest_Encoding_DefaultBinary,
    ua.ObjectIds.TranslateBrowsePathsToNodeIdsRequest_Encoding_DefaultBinary,
    ua.ObjectIds.RegisterNodesRequest_Encoding_DefaultBinary,
    ua.ObjectIds.UnregisterNodesRequest_Encoding_DefaultBinary,
    ua.ObjectIds.CreateSubscriptionRequest_Encoding_DefaultBinary,
    ua.ObjectIds.ModifySubscriptionRequest_Encoding_DefaultBinary,
    ua.ObjectIds.DeleteSubscriptionsRequest_Encoding_DefaultBinary,
    ua.ObjectIds.CreateMonitoredItemsRequest_Encoding_DefaultBinary,
    ua.ObjectIds.ModifyMonitoredItemsRequest_Encoding_DefaultBinary,
    ua.ObjectIds.DeleteMonitoredItemsRequest_Encoding_DefaultBinary,
    ua.ObjectIds.SetMonitoringModeRequest_Encoding_DefaultBinary,
    ua.ObjectIds.SetPublishingModeRequest_Encoding_DefaultBinary,
    ua.ObjectIds.PublishRequest_Encoding_DefaultBinary,
    ua.ObjectIds.RepublishRequest_Encoding_DefaultBinary,
    ua.ObjectIds.HistoryReadRequest_Encoding_DefaultBinary,
    ua.ObjectIds.CloseSecureChannelRequest_Encoding_DefaultBinary,
))


class ReadOnlyRuleset(PermissionRuleset):
    """Allow browse, read and subscribe only. Everything else is refused for every user."""

    def check_validity(self, user, action_type_id, body):
        return action_type_id in READ_ONLY_REQUESTS


class ReadOnlyUserManager:
    """Username/password check for sign-encrypt mode; anonymous allowed only in mode "none".

    No user is ever given the Admin role, so nobody can change the address space.
    """

    def __init__(self, username: str | None, password: str | None, allow_anonymous: bool):
        self.username, self.password, self.allow_anonymous = username, password, allow_anonymous

    def get_user(self, iserver, username=None, password=None, certificate=None):
        if username is None:
            return User(role=UserRole.User, name="anonymous") if self.allow_anonymous else None
        if self.username is None or self.password is None:
            return None
        ok = hmac.compare_digest(str(username), self.username) and \
            hmac.compare_digest(str(password or ""), self.password)
        return User(role=UserRole.User, name=username) if ok else None


@dataclass
class LinkSecurity:
    mode: str = "none"                 # "none" or "sign-encrypt"
    username: str | None = None
    password: str | None = None
    pki_dir: Path = PKI_DIR

    @classmethod
    def from_env(cls, mode: str | None = None) -> "LinkSecurity":
        mode = (mode or os.environ.get("SEPTWIN_OPC_SECURITY", "none")).strip().lower()
        if mode not in ("none", "sign-encrypt"):
            raise ValueError("SEPTWIN_OPC_SECURITY must be 'none' or 'sign-encrypt'")
        user = os.environ.get("SEPTWIN_OPC_USER") or ("septwin" if mode == "sign-encrypt" else None)
        pw = os.environ.get("SEPTWIN_OPC_PASSWORD")
        if mode == "sign-encrypt" and not pw:
            raise ValueError("sign-encrypt mode needs SEPTWIN_OPC_PASSWORD set (no default password)")
        return cls(mode=mode, username=user, password=pw)

    @property
    def secure(self) -> bool:
        return self.mode == "sign-encrypt"
