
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
  ],

  // CIBERSEGURIDAD
  VIEW_CIBERSEGURIDAD: [
    ROLES.ADMIN,
  ],

  BLOQUEAR_IP: [
    ROLES.ADMIN,
  ],

  // INTELIGENCIA ARTIFICIAL
  VIEW_IA: [
    ROLES.ADMIN,
    ROLES.ANALISTA,
  ],

  ENTRENAR_MODELOS: [
    ROLES.ADMIN,
    ROLES.ANALISTA,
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
  ],

  // REPORTES
  VIEW_REPORTES: [
    ROLES.ADMIN,
    ROLES.ANALISTA,
  ],

  EXPORTAR_REPORTES: [
    ROLES.ADMIN,
    ROLES.ANALISTA,
  ],

  // ADMINISTRACIÓN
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
