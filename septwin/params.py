"""Design basis for vessel V-101 (proposal Appendix A) plus documented model assumptions.

Every value here is an assumption for a generic vessel, not data from a real station.
Values marked "Appendix A" come from the proposal; the rest are team assumptions
chosen to be physically plausible and are listed in the README.
"""
from dataclasses import dataclass

G = 9.81                 # m/s2
R_GAS = 8.314            # kPa m3 / (kmol K)
SM3_PER_KMOL = 23.64     # standard m3 per kmol at 15 C, 1 atm


@dataclass(frozen=True)
class VesselParams:
    # Geometry and fluids (Appendix A)
    diameter: float = 2.4
    length: float = 7.5
    rho_oil: float = 850.0
    rho_water: float = 1020.0
    level_sp: float = 1.4
    interface_sp: float = 0.6
    dump_capacity_m3h: float = 80.0
    dt: float = 1.0

    # Other outlets and gas (assumed)
    oil_valve_capacity_m3h: float = 200.0
    pressure_sp_kpa: float = 1101.3          # 10 barg
    downstream_kpa: float = 600.0
    temperature_k: float = 313.15
    gor_sm3_per_m3: float = 50.0             # gas per m3 of inlet oil
    gas_valve_cg: float = 1.0e-4             # kmol/s per (kPa) at full open
    valve_tau_s: float = 5.0                 # healthy actuator time constant

    # Carry-over correlation (Appendix A: rises sharply as interface nears 1.05 m; logistic assumed)
    co_base: float = 0.002                   # water fraction in oil outlet, normal
    co_max: float = 0.5
    co_h50: float = 1.10
    co_width: float = 0.035
    # Carry-under (oil in water outlet) when interface is low (assumed)
    cu_base: float = 0.0005
    cu_max: float = 0.3
    cu_h50: float = 0.20
    cu_width: float = 0.03
    # Gas blow-by when total level falls toward the oil outlet (assumed)
    bb_h50: float = 0.45
    bb_width: float = 0.04
    bb_gas_kmol_s: float = 0.05
    # Liquid carry-over into the gas line at high level (assumed)
    lco_h50: float = 2.05
    lco_width: float = 0.04
    lco_max_m3h: float = 20.0

    # Gravity settling (Stokes) used to scale the base carry-over (assumed)
    droplet_water_in_oil_m: float = 300e-6
    mu_oil_pa_s: float = 5e-3
    droplet_oil_in_water_m: float = 200e-6
    mu_water_pa_s: float = 7e-4

    @property
    def radius(self) -> float:
        return self.diameter / 2.0


@dataclass(frozen=True)
class ControllerTuning:
    # Total level controller (LIC-101) on the oil valve, reverse acting on LT
    lic_kc: float = 2.0          # valve fraction per m
    lic_ti: float = 600.0
    # Local interface controller on the water dump valve (pneumatic, not transmitted)
    lc_int_kc: float = 3.0
    lc_int_ti: float = 900.0
    # Pressure controller (PIC-101) on the gas valve
    pic_kc: float = 0.005        # valve fraction per kPa
    pic_ti: float = 300.0


@dataclass(frozen=True)
class NoiseParams:
    level_m: float = 0.01        # Appendix A
    dp_pa: float = 30.0          # Appendix A
    flow_frac: float = 0.02      # Appendix A
    pressure_kpa: float = 2.0
    temperature_k: float = 0.2
    sight_glass_m: float = 0.05
    local_interface_m: float = 0.005


VESSEL = VesselParams()
TUNING = ControllerTuning()
NOISE = NoiseParams()
