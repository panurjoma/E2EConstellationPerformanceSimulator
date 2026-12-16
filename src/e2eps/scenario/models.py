"""Pydantic scenario catalogue: nodes with subtypes and link interfaces, RF carriers, MODCOD tables and fixed
impairments per link class (ADR-E2EPS-024, 025). Only structural checks; the Network State Builder applies the physics."""

from enum import Enum
from itertools import pairwise
from typing import Annotated, Literal, Self, TypeVar

from pydantic import BaseModel, ConfigDict, Field, PositiveFloat, model_validator


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class LinkTechnology(str, Enum):
    RF = "rf"
    OPTICAL = "optical"


class LinkClass(str, Enum):
    """Hop class, set by the kinds of its transmitter and receiver; it selects the technology and impairments."""

    USER_UPLINK = "user_uplink"
    USER_DOWNLINK = "user_downlink"
    FEEDER_UPLINK = "feeder_uplink"
    FEEDER_DOWNLINK = "feeder_downlink"
    OPTICAL_FEEDER_UPLINK = "optical_feeder_uplink"
    OPTICAL_FEEDER_DOWNLINK = "optical_feeder_downlink"
    ISL = "isl"


OPTICAL_LINK_CLASSES = frozenset({LinkClass.OPTICAL_FEEDER_UPLINK, LinkClass.OPTICAL_FEEDER_DOWNLINK, LinkClass.ISL})


class AntennaType(str, Enum):
    DISH = "dish"
    PHASED_ARRAY = "phased_array"


class TerminalSubtype(str, Enum):
    FIXED_DISH = "fixed_dish"
    FIXED_PHASED_ARRAY = "fixed_phased_array"
    MARITIME_MOBILE = "maritime_mobile"


class GatewaySubtype(str, Enum):
    RF_GATEWAY = "rf_gateway"
    OPTICAL_GROUND_STATION = "optical_ground_station"


class PayloadType(str, Enum):
    TRANSPARENT = "transparent"
    REGENERATIVE = "regenerative"


class RfAntenna(_Frozen):
    """RF interface. A phased array loses ``-10 * scan_loss_exponent * log10(cos(scan))`` dB and cannot steer past
    ``max_scan_deg``; a dish has no scan loss. ``available_bandwidth_hz`` is the spectrum the antenna can use, for
    bandwidth utilisation (ADR-E2EPS-030); without it only the used bandwidth is reported."""

    antenna_type: AntennaType
    band: str = Field(min_length=1)
    tx_gain_dbi: float
    gt_db_per_k: float
    power_budget_w: float = Field(ge=0)
    scan_loss_exponent: float = Field(default=1.2, ge=0)
    max_scan_deg: float = Field(default=60.0, gt=0, lt=90)
    available_bandwidth_hz: PositiveFloat | None = None


class OpticalTerminal(_Frozen):
    """Optical interface. A hop is up when the received power reaches ``rx_sensitivity_dbm``, and its data rate caps
    the carrier (ADR-E2EPS-025). ``count`` is the number of simultaneous links."""

    wavelength_nm: PositiveFloat
    data_rate_bps: PositiveFloat
    max_range_m: PositiveFloat
    tx_power_w: PositiveFloat
    tx_gain_db: float
    rx_gain_db: float
    pointing_loss_db: float = Field(default=0.0, ge=0)
    rx_sensitivity_dbm: float
    count: int = Field(default=1, ge=1)


class GeodeticPosition(_Frozen):
    lat_deg: float = Field(ge=-90, le=90)
    lon_deg: float = Field(ge=-180, le=180)
    alt_m: float = Field(default=0.0, ge=-500)


class Motion(_Frozen):
    """Constant speed along a constant heading from the position at the run epoch."""

    speed_mps: float = Field(ge=0)
    heading_deg: float = Field(ge=0, lt=360)


class CircularOrbit(_Frozen):
    """Circular orbit; ``arg_latitude_deg`` is the satellite's argument of latitude at the run epoch."""

    altitude_m: PositiveFloat
    inclination_deg: float = Field(ge=0, le=180)
    raan_deg: float = Field(ge=0, lt=360)
    arg_latitude_deg: float = Field(ge=0, lt=360)


class _NodeBase(_Frozen):
    """``loss_rate`` is the packet loss probability of the node (ADR-E2EPS-024)."""

    id: str = Field(min_length=1)
    loss_rate: float = Field(default=0.0, ge=0, le=1)
    processing_delay_s: float = Field(default=0.0, ge=0)


class UserTerminal(_NodeBase):
    """One signal at a time (ADR-E2EPS-022). Maritime terminals move; fixed ones do not."""

    kind: Literal["user_terminal"] = "user_terminal"
    subtype: TerminalSubtype
    position: GeodeticPosition
    antenna: RfAntenna
    min_elevation_deg: float = Field(default=10.0, ge=0, lt=90)
    motion: Motion | None = None

    @model_validator(mode="after")
    def _check_subtype(self) -> Self:
        expected = {
            TerminalSubtype.FIXED_DISH: AntennaType.DISH,
            TerminalSubtype.FIXED_PHASED_ARRAY: AntennaType.PHASED_ARRAY,
        }.get(self.subtype)
        if expected is not None and self.antenna.antenna_type is not expected:
            raise ValueError(f"{self.subtype.value} terminal {self.id} needs a {expected.value} antenna")
        if (self.motion is not None) != (self.subtype is TerminalSubtype.MARITIME_MOBILE):
            raise ValueError(f"terminal {self.id}: motion is required for maritime terminals and only for them")
        return self


class Gateway(_NodeBase):
    """Feeder endpoint coupling many carriers through its power: an RF gateway or an optical ground station."""

    kind: Literal["gateway"] = "gateway"
    subtype: GatewaySubtype
    position: GeodeticPosition
    min_elevation_deg: float = Field(default=10.0, ge=0, lt=90)
    rf_antenna: RfAntenna | None = None
    optical_terminal: OpticalTerminal | None = None

    @model_validator(mode="after")
    def _check_subtype(self) -> Self:
        is_rf = self.subtype is GatewaySubtype.RF_GATEWAY
        if (self.rf_antenna is not None) != is_rf or (self.optical_terminal is not None) == is_rf:
            raise ValueError(f"gateway {self.id}: an rf_gateway has only rf_antenna, an optical station only optical_terminal")
        return self


class Satellite(_NodeBase):
    """User beams from ``user_antenna``, RF feeder from ``feeder_antenna``, ISL and optical feeder from
    ``optical_terminal``."""

    kind: Literal["satellite"] = "satellite"
    orbit: CircularOrbit
    payload: PayloadType
    user_antenna: RfAntenna | None = None
    feeder_antenna: RfAntenna | None = None
    optical_terminal: OpticalTerminal | None = None

    @model_validator(mode="after")
    def _check_interfaces(self) -> Self:
        if self.user_antenna is None and self.feeder_antenna is None and self.optical_terminal is None:
            raise ValueError(f"satellite {self.id} needs at least one link interface")
        return self


Node = Annotated[UserTerminal | Gateway | Satellite, Field(discriminator="kind")]


class ModcodTableSpec(_Frozen):
    """MODCOD thresholds with strictly increasing required SINR."""

    id: str = Field(min_length=1)
    required_sinr_db: tuple[float, ...] = Field(min_length=1)
    bits_per_symbol: tuple[PositiveFloat, ...]

    @model_validator(mode="after")
    def _check_table(self) -> Self:
        if len(self.bits_per_symbol) != len(self.required_sinr_db):
            raise ValueError(f"MODCOD table {self.id}: one bits_per_symbol per required_sinr_db")
        if any(low >= high for low, high in pairwise(self.required_sinr_db)):
            raise ValueError(f"MODCOD table {self.id}: required_sinr_db must be strictly increasing")
        return self


class Carrier(_Frozen):
    """RF carrier scheduled by the plan. Optical hops are transport, not carriers (ADR-E2EPS-025)."""

    id: str = Field(min_length=1)
    center_frequency_hz: PositiveFloat
    bandwidth_hz: PositiveFloat
    rolloff: float = Field(ge=0, le=1)
    modcod_table_id: str = Field(min_length=1)
    implementation_loss_db: float = Field(default=0.0, ge=0)
    packet_bits: PositiveFloat = 12_000.0


class LinkImpairment(_Frozen):
    """Fixed impairments of a link class: rain and atmospheric losses in dB, and a fixed C/I added to N+I (RF only)."""

    rain_db: float = Field(default=0.0, ge=0)
    atmospheric_db: float = Field(default=0.0, ge=0)
    c_over_i_db: float | None = None

    @property
    def loss_db(self) -> float:
        return self.rain_db + self.atmospheric_db


def _check_unique(ids: list[str], *, what: str) -> None:
    duplicates = sorted({item for item in ids if ids.count(item) > 1})
    if duplicates:
        raise ValueError(f"duplicate {what} id: {', '.join(duplicates)}")


class Scenario(_Frozen):
    """Minimal catalogue the E2EPS needs to evaluate a plan. Link classes not listed have no impairment.

    ``isl_grazing_altitude_m`` raises the ellipsoid that inter-satellite links must clear (ADR-E2EPS-026, 027).
    """

    scenario_id: str = Field(min_length=1)
    nodes: tuple[Node, ...] = Field(min_length=1)
    carriers: tuple[Carrier, ...] = Field(min_length=1)
    modcod_tables: tuple[ModcodTableSpec, ...] = Field(min_length=1)
    impairments: dict[LinkClass, LinkImpairment] = Field(default_factory=dict)
    isl_grazing_altitude_m: float = Field(default=0.0, ge=0)

    @model_validator(mode="after")
    def _check_catalogue(self) -> Self:
        _check_unique([node.id for node in self.nodes], what="node")
        _check_unique([carrier.id for carrier in self.carriers], what="carrier")
        _check_unique([table.id for table in self.modcod_tables], what="MODCOD table")
        tables = {table.id for table in self.modcod_tables}
        for carrier in self.carriers:
            if carrier.modcod_table_id not in tables:
                raise ValueError(f"carrier {carrier.id} references unknown MODCOD table {carrier.modcod_table_id}")
        for link_class, impairment in self.impairments.items():
            if link_class in OPTICAL_LINK_CLASSES and impairment.c_over_i_db is not None:
                raise ValueError(f"{link_class.value} is optical and takes no c_over_i_db")
        return self

    def node(self, node_id: str) -> UserTerminal | Gateway | Satellite:
        return _find(self.nodes, node_id, what="node")

    def carrier(self, carrier_id: str) -> Carrier:
        return _find(self.carriers, carrier_id, what="carrier")

    def modcod_table(self, table_id: str) -> ModcodTableSpec:
        return _find(self.modcod_tables, table_id, what="MODCOD table")

    def impairment(self, link_class: LinkClass) -> LinkImpairment:
        return self.impairments.get(link_class, LinkImpairment())


_Item = TypeVar("_Item", UserTerminal | Gateway | Satellite, Carrier, ModcodTableSpec)


def _find(items: tuple[_Item, ...], item_id: str, *, what: str) -> _Item:
    for item in items:
        if item.id == item_id:
            return item
    raise KeyError(f"unknown {what} {item_id}")
