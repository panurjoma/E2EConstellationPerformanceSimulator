/**
 * Form fields of the builder. Values are stored in SI units as in the JSON files and shown divided by ``scale``
 * (for example GHz). An optional field left empty is removed, so the backend default applies.
 */
export interface FieldSpec {
  key: string;
  label: string;
  type: "number" | "text" | "select";
  scale?: number;
  optional?: boolean;
  options?: readonly string[];
}

export const TIME_BASE_FIELDS: readonly FieldSpec[] = [
  { key: "epoch_utc", label: "Epoch (UTC)", type: "text" },
  { key: "window_s", label: "Window (s)", type: "number" },
  { key: "step_s", label: "Step (s)", type: "number" },
];

export const CARRIER_FIELDS: readonly FieldSpec[] = [
  { key: "center_frequency_hz", label: "Centre frequency (GHz)", type: "number", scale: 1e9 },
  { key: "bandwidth_hz", label: "Bandwidth (MHz)", type: "number", scale: 1e6 },
  { key: "rolloff", label: "Roll-off", type: "number" },
  { key: "modcod_table_id", label: "MODCOD table", type: "select" },
  { key: "implementation_loss_db", label: "Implementation loss (dB)", type: "number", optional: true },
  { key: "packet_bits", label: "Packet (bits)", type: "number", optional: true },
];

export const RF_ANTENNA_FIELDS: readonly FieldSpec[] = [
  { key: "antenna_type", label: "Antenna type", type: "select", options: ["dish", "phased_array"] },
  { key: "band", label: "Band", type: "text" },
  { key: "tx_gain_dbi", label: "Tx gain (dBi)", type: "number" },
  { key: "gt_db_per_k", label: "G/T (dB/K)", type: "number" },
  { key: "power_budget_w", label: "Power budget (W)", type: "number" },
  { key: "available_bandwidth_hz", label: "Available bandwidth (MHz)", type: "number", scale: 1e6, optional: true },
  { key: "max_scan_deg", label: "Max scan (°)", type: "number", optional: true },
  { key: "scan_loss_exponent", label: "Scan loss exponent", type: "number", optional: true },
];

export const OPTICAL_FIELDS: readonly FieldSpec[] = [
  { key: "wavelength_nm", label: "Wavelength (nm)", type: "number" },
  { key: "data_rate_bps", label: "Data rate (Gbps)", type: "number", scale: 1e9 },
  { key: "max_range_m", label: "Max range (km)", type: "number", scale: 1e3 },
  { key: "tx_power_w", label: "Tx power (W)", type: "number" },
  { key: "tx_gain_db", label: "Tx gain (dB)", type: "number" },
  { key: "rx_gain_db", label: "Rx gain (dB)", type: "number" },
  { key: "rx_sensitivity_dbm", label: "Rx sensitivity (dBm)", type: "number" },
  { key: "pointing_loss_db", label: "Pointing loss (dB)", type: "number", optional: true },
  { key: "count", label: "Terminals (count)", type: "number", optional: true },
];

export const POSITION_FIELDS: readonly FieldSpec[] = [
  { key: "lat_deg", label: "Latitude (°)", type: "number" },
  { key: "lon_deg", label: "Longitude (°)", type: "number" },
  { key: "alt_m", label: "Altitude (m)", type: "number", optional: true },
];

export const GROUND_NODE_FIELDS: readonly FieldSpec[] = [
  { key: "min_elevation_deg", label: "Min elevation (°)", type: "number", optional: true },
  { key: "loss_rate", label: "Loss rate", type: "number", optional: true },
  { key: "processing_delay_s", label: "Processing delay (ms)", type: "number", scale: 1e-3, optional: true },
];

export const SATELLITE_NODE_FIELDS: readonly FieldSpec[] = [
  { key: "payload", label: "Payload", type: "select", options: ["transparent", "regenerative"] },
  { key: "loss_rate", label: "Loss rate", type: "number", optional: true },
  { key: "processing_delay_s", label: "Processing delay (ms)", type: "number", scale: 1e-3, optional: true },
];

export const MOTION_FIELDS: readonly FieldSpec[] = [
  { key: "speed_mps", label: "Speed (m/s)", type: "number" },
  { key: "heading_deg", label: "Heading (°)", type: "number" },
];

export const ORBIT_FIELDS: readonly FieldSpec[] = [
  { key: "altitude_m", label: "Altitude (km)", type: "number", scale: 1e3 },
  { key: "inclination_deg", label: "Inclination (°)", type: "number" },
  { key: "raan_deg", label: "RAAN (°)", type: "number" },
  { key: "arg_latitude_deg", label: "Arg. of latitude (°)", type: "number" },
];

/** Displayed value of a stored one, rounded to 12 significant digits to hide the float noise of the scaling. */
export function toDisplay(value: unknown, scale = 1): string {
  if (typeof value === "number" && Number.isFinite(value)) {
    return String(Number((value / scale).toPrecision(12)));
  }
  return typeof value === "string" ? value : "";
}

/**
 * Stored value of a typed text: ``undefined`` removes an optional field, ``null`` means "not a valid value yet"
 * (the input keeps its text and the draft is unchanged).
 */
export function fromDisplay(spec: FieldSpec, text: string): unknown {
  if (spec.type !== "number") {
    return text;
  }
  if (text.trim() === "") {
    return spec.optional ? undefined : null;
  }
  const value = Number(text);
  return Number.isFinite(value) ? Number((value * (spec.scale ?? 1)).toPrecision(15)) : null;
}

/** Walker generator inputs (``WalkerParams``), all in display units except the altitude in km. */
export const WALKER_FIELDS: readonly FieldSpec[] = [
  { key: "planes", label: "Planes", type: "number" },
  { key: "perPlane", label: "Satellites per plane", type: "number" },
  { key: "altitudeM", label: "Altitude (km)", type: "number", scale: 1e3 },
  { key: "inclinationDeg", label: "Inclination (°)", type: "number" },
  { key: "raanStartDeg", label: "First RAAN (°)", type: "number" },
  { key: "raanSpreadDeg", label: "RAAN spread (°, 180 Star, 360 Delta)", type: "number" },
  { key: "phasing", label: "Phasing F", type: "number" },
];
