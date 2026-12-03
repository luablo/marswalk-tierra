// Dueño: P2 (Ruta).
import type { ModeId, TransportMode } from "./types";
import { IS_EARTH } from "./data/zone";

// SUPUESTOS DEL EQUIPO, no datos de NASA. Declararlos en la app y la presentación.
const MARS_MODES: Record<ModeId, TransportMode> = {
  walk: {
    id: "walk",
    label: "A pie",
    maxSlopeDeg: 15,
    speedKmh: 3,
    rangeKm: 2,
    resourceLabel: "Oxígeno",
    autonomyH: 8,
    shielding: 1,
  },
  open_rover: {
    id: "open_rover",
    label: "Rover abierto",
    maxSlopeDeg: 25,
    speedKmh: 10,
    rangeKm: 20,
    resourceLabel: "Batería",
    autonomyH: 4,
    shielding: 1,
  },
  pressurized_rover: {
    id: "pressurized_rover",
    label: "Presurizado",
    maxSlopeDeg: 18,
    speedKmh: 14,
    rangeKm: 100,
    resourceLabel: "Autonomía",
    autonomyH: 72,
    shielding: 0.5,
  },
};

// Demo Tierra (rama modificacion-luis): evacuación y rescate tras un deslave.
// SUPUESTOS DEL EQUIPO para la demostración, no datos oficiales de Protección Civil.
const EARTH_MODES: Record<ModeId, TransportMode> = {
  walk: {
    id: "walk", label: "A pie", maxSlopeDeg: 25, speedKmh: 4, rangeKm: 10,
    resourceLabel: "Agua", autonomyH: 8, shielding: 1,
  },
  open_rover: {
    id: "open_rover", label: "Vehículo 4x4", maxSlopeDeg: 20, speedKmh: 20, rangeKm: 60,
    resourceLabel: "Combustible", autonomyH: 6, shielding: 1,
  },
  pressurized_rover: {
    id: "pressurized_rover", label: "Ambulancia", maxSlopeDeg: 12, speedKmh: 30, rangeKm: 150,
    resourceLabel: "Combustible", autonomyH: 8, shielding: 1,
  },
};

export const MODES: Record<ModeId, TransportMode> = IS_EARTH ? EARTH_MODES : MARS_MODES;

export const MODE_ORDER: ModeId[] = ["walk", "open_rover", "pressurized_rover"];

/** Tasa promedio en superficie de Gale (MSL RAD). P1 confirma la cifra con la fuente. */
export const RAD_MSV_PER_DAY = IS_EARTH ? 0.0066 : 0.67; // Tierra: fondo natural ~2.4 mSv/año (UNSCEAR)

/** Reserva mínima del recurso al volver a la base */
export const RESERVE_PCT = 20;
