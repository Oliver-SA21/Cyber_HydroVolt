
import { ROLES } from "./roles.js";

export const PERMISSIONS = {
  // DASHBOARD
  VIEW_DASHBOARD: [
    ROLES.ADMIN,
    ROLES.ANALISTA,
    ROLES.OPERADOR,
  ],

  // MONITOREO
  VIEW_MONITOREO: [
    ROLES.ADMIN,
    ROLES.ANALISTA,
    ROLES.OPERADOR,
  ],

  CONFIGURAR_UMBRALES: [
    ROLES.ADMIN,
    ROLES.ANALISTA,
    ROLES.OPERADOR,
  ],

  // CIBERSEGURIDAD
  VIEW_CIBERSEGURIDAD: [
    ROLES.ADMIN,
    ROLES.ANALISTA,
    ROLES.OPERADOR,
  ],

  BLOQUEAR_IP: [
    ROLES.ADMIN,
    ROLES.ANALISTA,
    ROLES.OPERADOR,
  ],

  // INTELIGENCIA ARTIFICIAL
  VIEW_IA: [
    ROLES.ADMIN,
    ROLES.ANALISTA,
    ROLES.OPERADOR,
  ],

  ENTRENAR_MODELOS: [
    ROLES.ADMIN,
    ROLES.ANALISTA,
    ROLES.OPERADOR,
  ],

  // CENTRO DE ALERTAS
  VIEW_ALERTAS: [
    ROLES.ADMIN,
    ROLES.ANALISTA,
    ROLES.OPERADOR,
  ],

  RECONOCER_ALERTAS: [
    ROLES.ADMIN,
    ROLES.ANALISTA,
    ROLES.OPERADOR,
  ],

  ESCALAR_ALERTAS: [
    ROLES.ADMIN,
    ROLES.ANALISTA,
    ROLES.OPERADOR,
  ],

  // REPORTES
  VIEW_REPORTES: [
    ROLES.ADMIN,
    ROLES.ANALISTA,
    ROLES.OPERADOR,
  ],

  EXPORTAR_REPORTES: [
    ROLES.ADMIN,
    ROLES.ANALISTA,
    ROLES.OPERADOR,
  ],

  // ADMINISTRACIÓN
  // USER-01..04 del backend exigen el rol `admin`; ningún otro rol puede
  // listar ni gestionar cuentas.
  VIEW_USUARIOS: [
    ROLES.ADMIN,
  ],

  GESTIONAR_USUARIOS: [
    ROLES.ADMIN,
  ],
};

export function hasPermission(rol, permiso) {
  const rolesPermitidos = PERMISSIONS[permiso];

  return rolesPermitidos
    ? rolesPermitidos.includes(rol)
    : false;
}

export function hasAllPermissions(rol, permisos) {
  return permisos.every((permiso) =>
    hasPermission(rol, permiso)
  );
}

export function hasAnyPermission(rol, permisos) {
  return permisos.some((permiso) =>
    hasPermission(rol, permiso)
  );
}

export function filterMenuByPermissions(menuItems, rol) {
  return menuItems.filter(
    (item) =>
      !item.permission ||
      hasPermission(rol, item.permission)
  );
}
