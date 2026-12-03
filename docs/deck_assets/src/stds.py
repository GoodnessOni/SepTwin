# Standards: plain summary first, then what it made us do. No em dashes.
STDS = [
 ("ISA-18.2", "The alarm management standard: a life cycle for alarms, from an alarm philosophy through rationalising each alarm, design, operation, monitoring and change control, so operators get few, meaningful alarms.",
  "Every advisory has a cause, consequence, operator action, priority and time to respond, with on-delays and deadbands; designed suppression when confidence is low; related advisories grouped under the main one (consequential suppression); 0 advisories in 144 simulated quiet hours after the final fix."),
 ("ISA-101", "The operator screen standard: how to design control-room screens (human-machine interfaces) so problems stand out, with a hierarchy of displays and calm colours.",
  "Screens go Overview, Separator, Trends, Diagnostics; grey when normal, colour only when something is wrong; estimates drawn with their own dashed marker and band."),
 ("ISA/IEC 62443", "The industrial cybersecurity standard: split the control system into zones and allow traffic between them only through defined conduits, each with a target security level.",
  "Three security zones (control, twin, enterprise); SepTwin sits in the twin zone with one read-only conduit over OPC UA; no write path in the code, and write attempts are refused and tested (against a simulated server); no inbound internet."),
 ("ISA-95", "Splits a plant into five levels: 0 the process, 1 sensors and valves, 2 control, 3 operations software, 4 business systems.",
  "SepTwin sits at Level 3, reads Levels 0 to 2 through the control system, never controls, and sends only summaries up to Level 4; tag names follow the equipment hierarchy."),
 ("ISA-84 / IEC 61511", "Functional safety: the plant's last line of defence, separate safety instrumented systems that trip or shut the plant down automatically.",
  "SepTwin stays outside the safety path: advisory only, it takes no risk-reduction credit, and the plant is as safe without it as with it."),
 ("ISA-88", "Batch control: how to structure processes that run in batches, step by step.",
  "Not applicable: a separator is a continuous process. We say so rather than force it."),
]
def qa_text():
    return " ".join(f"{a}: {b} What it made us do: {c}" for a,b,c in STDS) + " We are built to follow these standards; we have not been audited or certified."
