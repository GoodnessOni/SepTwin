# Public datasets checked for SepTwin (downloaded 1 Dec 2026, not committed: re-download from the links)

| Folder | Source | Real or simulated | Licence | Use for SepTwin |
| --- | --- | --- | --- | --- |
| cranfield_pronto/ | PRONTO benchmark, Cranfield University three-phase flow facility. https://zenodo.org/records/1341583 , paper doi:10.1016/j.jprocont.2019.04.009 | Real lab rig, but air and water only (no oil, no oil-water interface) | CC BY 4.0 | Test data-quality checks, noise model and foam detector on real separator level (LI502), pressure (PT501). Cannot test interface estimation. |
| petrobras_3w/ | Petrobras 3W v2.0.0. https://github.com/petrobras/3W | Real and simulated offshore well events (3 real severe-slugging files kept) | Data CC BY 4.0, code Apache 2.0 | Realistic slugging inflow shapes. Well level only, no separator. |
| volve_production/ | Equinor Volve daily production, Open Well Data copy https://zenodo.org/records/24270845 ; original https://www.equinor.com/energy/volve-data-sharing | Real field (reported/allocated) | CC BY-NC-SA 4.0 (copy) | Realistic water cut ranges and day-to-day changes. GOR ~150 for every well suggests allocated values. No separator level data. |
| univpm_multiphase_plant/ | UNIVPM multiphase lab plant https://zenodo.org/records/16978349 | Real lab, water and air | CC BY 4.0 | Tank level noise and fault examples. No oil-water interface. |

Not downloaded: Cranfield 2015 three-phase facility benchmark (MathWorks File Exchange 50938 returned access denied; IEEE DataPort https://ieee-dataport.org/documents/three-phase-flow-facility , doi:10.21227/0b7j-q780, needs a login).
No public dataset with a real oil-water interface reading in a production separator was found.
