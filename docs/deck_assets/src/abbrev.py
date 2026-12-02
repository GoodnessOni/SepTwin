import re
NORMALIZE=[("Open Platform Communications Unified Architecture (OPC UA)","OPC UA"),
           ("International Society of Automation (ISA)","ISA"),
           ("International Electrotechnical Commission (IEC)","IEC")]
FT={'G':'Gas','O':'Oil','W':'Water'}
PAT=re.compile(r"ISA/IEC 62443|ISA-\d+(?:\.\d+)?|IEC \d+|\bISA\b|\bIEC\b|\bOPC UA\b|\bOPC\b|\bADV-\d+|\bDPT-101\b|\bLT-101\b|\bPT-101\b|\bTT-101\b|\bFT-101[GOW]\b|\bLG-101\b|\bV-101\b|\bAI\b|\bDP\b|\bEST\b|\bUNACK\b|\bACKED\b|\bNEITI\b|Q&A|\bCPU\b|\bHDMI\b")
def full(m):
    if m=="ISA/IEC 62443": return "International Society of Automation and International Electrotechnical Commission 62443"
    if m.startswith("ISA-"): return "International Society of Automation "+m[4:]
    if m.startswith("IEC "): return "International Electrotechnical Commission "+m[4:]
    if m.startswith("ADV-"): return "Advisory "+m[4:]
    if m.startswith("FT-101"): return "Flow Transmitter 101 "+FT[m[-1]]
    return {"ISA":"International Society of Automation","IEC":"International Electrotechnical Commission",
            "OPC UA":"Open Platform Communications Unified Architecture","OPC":"Open Platform Communications",
            "DPT-101":"Differential Pressure Transmitter 101","LT-101":"Level Transmitter 101","PT-101":"Pressure Transmitter 101",
            "TT-101":"Temperature Transmitter 101","LG-101":"Level Gauge 101","V-101":"Vessel 101","AI":"artificial intelligence",
            "DP":"differential pressure","EST":"estimated","UNACK":"unacknowledged","ACKED":"acknowledged",
            "NEITI":"Nigeria Extractive Industries Transparency Initiative","Q&A":"questions and answers",
            "CPU":"central processing unit","HDMI":"High-Definition Multimedia Interface"}[m]
def segments(text):
    for a,b in NORMALIZE: text=text.replace(a,b)
    out=[]; pos=0
    for mo in PAT.finditer(text):
        if mo.start()>pos: out.append((text[pos:mo.start()],False))
        f=full(mo.group(0))
        before=text[:mo.start()].rstrip()
        if (before=="" or before.endswith(('.',':','"','?'))) and f[0].islower(): f=f[0].upper()+f[1:]
        out.append((f+" (",True)); out.append((mo.group(0),False)); out.append((")",True))
        pos=mo.end()
    if pos<len(text): out.append((text[pos:],False))
    return out
def plain(text): return "".join(t for t,_ in segments(text))
if __name__=="__main__":
    print(plain("It connects over OPC Unified Architecture, the industry's standard. ISA-84 / IEC 61511 and ISA/IEC 62443; ADV-101 to ADV-110; AI-powered; Q&A: x; marked EST; FT-101W; read-only Open Platform Communications Unified Architecture (OPC UA)"))
