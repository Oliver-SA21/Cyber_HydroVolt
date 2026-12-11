import {
  LayoutDashboard,
  Activity,
  ShieldCheck,
  BrainCircuit,
  Bell,
  ChartColumn,
  Users,
} from "lucide-react";

import { ROLES } from "../constants/roles.js";

import { filterMenuByPermissions } from "../constants/permissions.js";

const MENUS = {
  dashboard: {
    icon: LayoutDashboard,
    label: "Dashboard",
    section: "dashboard",
    permission: "VIEW_DASHBOARD",
  },

  monitoreo: {
    icon: Activity,
    label: "Monitoreo",
    section: "monitoreo",
    permission: "VIEW_MONITOREO",
  },

  ciberseguridad: {
    icon: ShieldCheck,
    label: "Ciberseguridad",
    section: "ciberseguridad",
    permission: "VIEW_CIBERSEGURIDAD",
  },

  ia: {
    icon: BrainCircuit,
    label: "Inteligencia Artificial",
    section: "inteligencia_artificial",
    permission: "VIEW_IA",
  },

  alertas: {
    icon: Bell,
    label: "Centro de alertas",
    section: "centro_alertas",
    permission: "VIEW_ALERTAS",
  },

  reportes: {
    icon: ChartColumn,
    label: "Reportes",
    section: "reportes",
    permission: "VIEW_REPORTES",
  },

  usuarios: {
    icon: Users,
    label: "Usuarios y roles",
    section: "usuarios",
    permission: "VIEW_USUARIOS",
  },
};

// Se muestran solo las páginas que ya existen en el proyecto.
// "Usuarios y roles" queda reservado para cuando creemos esa vista.
export const menuConfig = {
  [ROLES.ADMIN]: [
    MENUS.dashboard,
    MENUS.monitoreo,
    MENUS.ciberseguridad,
    MENUS.ia,
    MENUS.alertas,
    MENUS.reportes,
  ],

  [ROLES.ANALISTA]: [
    MENUS.dashboard,
    MENUS.monitoreo,
    MENUS.ia,
    MENUS.alertas,
    MENUS.reportes,
  ],

  [ROLES.OPERADOR]: [
    MENUS.dashboard,
    MENUS.monitoreo,
    MENUS.alertas,
  ],
};

export function obtenerMenuPorRol(rol) {
  return filterMenuByPermissions(menuConfig[rol] || [], rol);
}
