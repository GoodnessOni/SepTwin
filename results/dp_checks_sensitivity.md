# DPT-101 drift with operator interface checks (SIMULATED)

Scenario: DPT-101 zero drifts +30 Pa/h for 24 h (assumed). Reading error 5 cm (1 sigma, assumed: no published sight-glass reading accuracy was found). Seeds: 3.

| Routine check every | Operator answers ADV-110 | Interface RMS (m) | Worst error (m) | ADV-101 | ADV-102 | ADV-108 | ADV-110 requests | Readings | Verdict DPT-101 wrong |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| none | no | 0.262 | 0.374 | 3 | 16 | 0 | 3 | 0 | 0 |
| 24 h | no | 0.166 | 0.297 | 4 | 0 | 0 | 6 | 3 | 3 |
| 12 h | no | 0.149 | 0.338 | 2 | 1 | 0 | 6 | 6 | 4 |
| 8 h | no | 0.112 | 0.264 | 2 | 0 | 0 | 7 | 9 | 4 |
| none | yes | 0.072 | 0.165 | 0 | 0 | 0 | 12 | 12 | 5 |
| 24 h | yes | 0.067 | 0.165 | 0 | 0 | 0 | 11 | 13 | 5 |
| 12 h | yes | 0.061 | 0.149 | 0 | 0 | 0 | 10 | 16 | 8 |
| 8 h | yes | 0.058 | 0.150 | 0 | 0 | 1 | 8 | 16 | 4 |

ADV-101 / ADV-102 here are false: the real interface stays at its setpoint (the dump loop holds it); only the DP cell drifts. ADV-108 here would be a false emulsion advisory.
