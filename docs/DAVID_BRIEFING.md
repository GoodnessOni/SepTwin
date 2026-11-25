# SepTwin briefing for David Gilbert

Hi David. This note is so you can talk about SepTwin confidently, try the
screens, and answer questions alongside Goodness. There is nothing you need to
build, install, or prepare. Read this, click around the dashboard if you have
it running, and ask anything that still feels unclear. The aim is that the
story is already in your head when you are standing next to the screen.

Every number you will see is simulated. We have not connected SepTwin to a
real plant.

## The problem, in one paragraph

At an older flow station the three-phase separator (our vessel is called V-101)
splits a well stream into gas, oil and water. The instruments the operator
actually has are usually just pressure, temperature, the total liquid level,
and the three outlet flows. They do not get a live oil-water interface, a live
water-cut reading, or a live "water in the oil line" number. That means a
serious problem can grow while the board still looks calm. The oil valve can
hold the total level at its setpoint, so LT-101 looks fine, while the hidden
water layer climbs toward the oil outlet. Water then starts leaving with the
oil (carry-over). Operators often only learn this from a grab sample or from a
downstream tank, which can be hours late.

## What SepTwin does

SepTwin is a read-only digital twin: a running model of that separator that
listens to the instruments the station already has, estimates the hidden
conditions, and raises a short, reasoned advisory when something looks wrong.
It never writes to the plant, the controller, or the safety system. The
operator stays in charge. Acknowledge, Hold and Dismiss only change the twin's
own advisory state, not a valve or a setpoint.

The default setup is configuration B: the usual instruments plus one
differential-pressure (DP) transmitter from the bottom to the top of the
vessel. That extra measurement is what lets the twin estimate the interface.
Configuration A is the same station without the DP transmitter. In A, the
twin can still warn about a surge or a dump valve at its limit, but it cannot
reliably track the interface when the inlet water cut changes, so it marks
that estimate as not available.

## How it works, in simple terms

Think of five layers, all stepping once a second.

1. **The plant model.** This is a physics model of V-101: volumes of oil,
   water and gas, the local level and pressure controllers, and the valves.
   We use it as a stand-in for the real station, including faults we want to
   study (a surge, a stuck dump valve, foaming, a frozen signal, and so on).
   In a later pilot this layer would be replaced by live, read-only plant
   data. That connection is planned, not built.

2. **The instruments.** The twin does not see the true plant. It only sees
   published tags, with noise and the same limits a real transmitter would
   have: PT-101, TT-101, LT-101, the three flow transmitters, the level and
   pressure controller outputs, and in configuration B, DPT-101.

3. **The estimator (an extended Kalman filter, or EKF).** This is a standard
   way to combine a physics model with live measurements. Each second the
   model predicts where the interface, the inlet flow and the water cut
   should be. The filter then corrects that prediction using the tags, and it
   keeps an uncertainty band so we can say how sure we are. You will see
   estimated values marked EST on the screens.

4. **Self-checks and advisories.** The twin compares the model with the
   measurements (residuals) and checks that tags are fresh and not frozen. If
   it no longer trusts itself, it raises ADV-106 and withholds the firm
   interface and carry-over advisories, rather than sounding confident on bad
   data. When the estimates are healthy, six rationalised advisories can
   fire, in the style of ISA-18.2 (the usual alarm-management practice:
   priority, on-delay, deadband, and states such as unacknowledged or held).
   The important high-priority one for the story is ADV-102, "Water carry-over
   predicted."

5. **The ML fallback.** A small machine-learning model, trained only on
   simulated runs, predicts how much water is in the oil outlet, and how much
   oil is in the water outlet. We use it only because it beat the physics
   rule of thumb on held-out simulated runs. If confidence is low, the twin
   falls back to the physics correlation and does not lean on the ML number.

A what-if on the dashboard forks a *copy* of the simulated plant and compares
"do nothing", "choke the inlet by about 20%", and "lower the local interface
setpoint." The live run is not changed.

## The six dashboard screens

The page is laid out for a 1920x1080 display. A "SIMULATED" tag stays on
screen. You can change scenario, seed, and speed (1x, 10x or 60x plant time).

1. **Overview.** The operator's first look. Six measured faceplates
   (pressure, temperature, total level, oil, water and gas flows), a simple
   picture of the vessel, the twin's hidden estimates (interface, time to the
   2% water-in-oil limit, inlet flow and water cut, water in oil), and a table
   of active advisories. This is where you start the story: the measured
   totals can look near their setpoints while the estimated interface is the
   thing that is rising.

2. **Separator.** A side-on view of V-101 with the estimated interface and
   its confidence band, the measured tags on one side, the estimated tags on
   the other, and valve positions as indicators only. The water dump valve is
   local and is not transmitted; "at limit" is inferred from the water flow
   sitting at the 80 m3/h capacity.

3. **Trends.** Time plots of measured total level against estimated
   interface, water in oil against the 2% testing limit, a blow-by index, and
   the flows. Use this after an advisory appears, to show that total level
   stayed up while the interface and water in oil were the changing story.

4. **Why it flagged.** The plain-language reason for the top advisory: cause,
   consequence, suggested first actions, time to the 2% limit, and the
   residual chart that shows whether the model still agrees with the
   instruments. Acknowledge, Hold for 30 minutes, and Dismiss live here.
   Stress that those buttons do not move any plant equipment.

5. **What-if.** A model comparison only. It runs the three options above from
   the current plant time and reports peak interface, minutes above 2% water
   in oil, minutes with the dump at limit, and peak water in oil. The live
   station is not written.

6. **Diagnostics.** Instrument health and freshness, model confidence,
   residuals, and the twin's configuration. This is the screen for "what if
   the data are bad?" A comms freeze shows stale tags, low confidence, and
   ADV-106.

## Key simulated results, and what they mean

These figures are from the evaluation campaign in `results/evaluation.md`,
configuration B, six random seeds per scenario. They are the numbers to
remember.

- **0 advisories in 144 hours of quiet running.** In six simulated days of
  normal operation the twin stayed silent. That matters because a tool that
  nags all day will be ignored. The design target was at most one advisory
  per 24 quiet hours. We came in well under that.

- **ADV-102 caught 12 of 12 hidden hazards, median 20.6 minutes early.** The
  hidden-hazard cases are an inflow surge and a stuck water dump valve. In
  all 12 runs, true water in oil later crossed 2%. The twin's carry-over
  advisory was raised in every run, with a median lead time of 20.6 minutes
  before that limit. That is the core claim: the twin can warn while there is
  still time to act.

- **Instruments only: 50%.** If you wait until the water dump flow is visibly
  at 95% of its capacity (something already on the board), you catch only
  half of those 12 runs before the oil is off spec. On a stuck dump valve
  the flow may never show "at capacity" in a useful way, which is why this
  number is not 100%.

- **Grab sample: 0%.** A sample taken every two hours never caught the limit
  in advance on those 12 runs. In the summary the grab-sample "lead time" is
  actually negative: the sample only saw the problem after the oil was
  already off spec. That is the gap SepTwin is meant to close.

- **Water-in-oil error: ML 0.496 vs physics 2.707.** Mean absolute error, in
  percentage points, across the campaign. The machine-learning estimate of
  water in the oil was much closer to the simulated truth than the physics
  rule of thumb, which is why we use it when confidence is normal. It is
  still only as good as the simulated training, not a claim about field data.

- **Interface RMS 0.048 m.** On the quiet and hidden-hazard runs, the typical
  root-mean-square error of the interface estimate was 4.8 cm, with a worst
  maximum of 13.8 cm, inside the targets of 8 cm RMS and 15 cm maximum. On
  foaming, level-transmitter drift and DP drift the error is much larger. On
  foaming and LT drift the twin correctly marks low confidence. DP drift is
  the exception, and is called out below.

## Planned, not built

A slow drift on the DP transmitter (DPT-101) can still look like a real rise
in water cut with the instruments we have. Residuals move, but they stay
below the low-confidence limit, so the twin can raise interface and
carry-over advisories that are really about a drifting sensor. ADV-103
already names both possible causes ("dump valve stuck, or DPT-101
drifting"). A slow-loop check against an occasional laboratory or grab
sample, which would mark low confidence in that case, is planned and is not
in the build yet. If someone asks about DP drift, say that honestly.

Also planned, not built: a read-only connection to a real station (for
example OPC UA), and longer-term historian and cross-check options. Today's
product is the simulation and the advisory screens.

## Likely questions, with short answers

**1. Is this real plant data?**
No. Every number is simulated on a generic vessel we call V-101. We have not
used field data or a company partnership, and we do not claim either.

**2. Does SepTwin open valves or change setpoints?**
No. It is advisory only. There is no write path to the plant, the PLC or the
safety system. Acknowledge, Hold and Dismiss change only the twin's own
alarm state.

**3. If the total level looks fine, why is there a problem?**
Total level is the oil and water together. The oil valve can hold that sum
steady while the water layer underneath climbs toward the oil outlet. That
hidden interface is what the installed instruments usually do not show.

**4. What do you mean by a digital twin?**
A live model of the separator that stays in step with the measurements, fills
in the variables the station does not transmit, and explains itself when it
raises an advisory. It is a decision aid, not a controller and not a second
safety system.

**5. How does the estimator work?**
It is an extended Kalman filter. The physics model predicts the next second.
The filter corrects that prediction with the live tags and keeps an
uncertainty band. If the corrections get large, or the tags go stale, the
twin downgrades its own confidence.

**6. Why do you add a DP transmitter?**
Without it (configuration A), a change in inlet water cut is almost
invisible, and the interface estimate cannot be trusted, so we mark it not
available. With one bottom-to-top DP transmitter (configuration B), the twin
can estimate the interface and predict carry-over. The other instruments stay
as they are.

**7. How do you know it will not cry wolf?**
In 144 simulated hours of quiet operation it raised no advisories at all.
That was a design target, not an afterthought. We also use on-delays and
deadbands so a brief blip does not become an alarm.

**8. How early does it catch the hidden hazards, and how does that compare?**
On the 12 surge and stuck-valve runs that later crossed 2% water in oil,
ADV-102 caught all 12, with a median lead of 20.6 minutes. Watching the
instruments alone (dump at capacity) caught 50% before the limit. A
two-hourly grab sample caught 0% before the limit.

**9. Why use machine learning, and when do you turn it off?**
Only for the water-in-oil and oil-in-water estimates, and only because it
beat the physics correlation on held-out simulated runs (mean absolute error
0.496 against 2.707 percentage points). If confidence is low, we fall back to
the physics correlation and we withhold the firm model-based advisories.

**10. What happens if a signal freezes or looks wrong?**
The twin marks the tag stale or frozen, raises ADV-106 (low confidence), and
does not present a firm interface or carry-over warning. The operator is
told to rely on local readings and samples until the data are healthy again.
You can show this on the Diagnostics screen with the comms-freeze scenario.

**11. What is carry-over, and what is the 2% figure?**
Carry-over is water leaving in the oil outlet, which is off-spec crude and a
real operating problem. The 2% water-in-oil limit is an assumed testing
threshold, not a field specification from a particular company.

**12. What is not built yet?**
A slow-loop sample check for a drifting DP transmitter, which can still look
like a real water-cut rise. Also planned, not built, are a read-only hook-up
to a real station and some later historian and cross-check options. We will
not present the DP-drift case as a solved result.

**13. Could this run on a real separator tomorrow?**
Not as a hook-up. The engineering idea is ready to discuss as a read-only
pilot, but the live data connection is planned, not built. What you can
show today is a faithful simulation of that idea, including how the twin
behaves when the data are bad.

**14. What do Acknowledge, Hold and Dismiss actually do?**
They are the operator's way of managing the advisory on the twin, following
ordinary alarm-management practice. Acknowledge records that it has been
seen. Hold silences it for a time (30 minutes on the screen). Dismiss clears
it from the active list. None of those actions writes to the plant.

**15. Why is the interface sometimes marked not available?**
Because the twin would rather say "I cannot see this" than invent a number.
That happens in configuration A during a water-cut change, and whenever
confidence is low. It is a feature, not a crash.

If a question goes beyond these points, it is better to say we will follow
up than to guess. The rehearsal script in `demo/REHEARSAL.md` is there if
you want to walk the screens in order, but you do not have to run it. The
recorded fallback video is `demo/septwin-fallback.mp4`.
