"""Tag list and address-space layout shared by the simulated plant server and the twin client.

The browse path is Objects / FlowStation / V-101 / <tag>. Node ids are strings in the
SepTwin namespace, for example ns=<idx>;s=V-101.PT-101. All values are simulated.
"""
from datetime import datetime, timedelta, timezone

NAMESPACE_URI = "urn:septwin:simulated-flow-station"
DEFAULT_ENDPOINT = "opc.tcp://127.0.0.1:4840/septwin/"

# (tag, engineering unit, description). Order is the read order.
TAGS = (
    ("PT-101", "kPa(a)", "Separator pressure"),
    ("TT-101", "degC", "Separator temperature"),
    ("LT-101", "m", "Total liquid level"),
    ("DPT-101", "Pa", "Bottom-to-top differential pressure (configuration B)"),
    ("FT-101G", "Sm3/h", "Gas outlet flow"),
    ("FT-101O", "m3/h", "Oil outlet flow"),
    ("FT-101W", "m3/h", "Water dump flow"),
    ("LIC-101.OP", "fraction", "Total level controller output (oil valve)"),
    ("PIC-101.OP", "fraction", "Pressure controller output (gas valve)"),
    ("LIC-102.OP", "fraction", "Local interface controller output (water dump valve)"),
    ("LG-101", "m", "Sight glass interface reading entered by the operator"),
    ("WELL-SEL", "count", "Manifold well selection status (announced switches only)"),
)
TAG_NAMES = tuple(t[0] for t in TAGS)
META_PLANT_TIME = "PlantTime_s"      # plant clock of the latest packet, seconds
META_SAMPLES = "SampleCount"
META_SIMULATED = "AllValuesSimulated"

# Plant time t = 0 maps to this source timestamp, so timestamps carry plant seconds exactly.
PLANT_EPOCH = datetime(2026, 12, 3, 0, 0, 0, tzinfo=timezone.utc)


def node_id_string(tag: str) -> str:
    return "V-101." + tag


def plant_time_to_datetime(t_s: float) -> datetime:
    return PLANT_EPOCH + timedelta(seconds=float(t_s))


def datetime_to_plant_time(dt: datetime) -> float:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return (dt - PLANT_EPOCH).total_seconds()
