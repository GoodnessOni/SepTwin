"""Real public data wired into SepTwin's evaluation (1 Dec 2026, added in new files only).

threew  : Petrobras 3W severe-slugging traces -> slug period, relative amplitude and waveform.
replay  : inflow and station subclasses that replay a slug waveform; scenario builders.
volve   : Equinor Volve daily water cut and gas-oil ratio changes -> scenarios.
univpm  : UNIVPM real tank-level recordings -> data-quality and foam checks.

None of these data sets has an oil-water interface reading, and the SepTwin plant and twin
share the same physics, so every score here is a same-model test on real-shaped inputs.
Nothing in septwin/field, septwin/twin or the demo is changed by this package.
"""
