
export const ROLES = Object.freeze({
  ADMIN: "ADMIN",
  ANALISTA: "ANALISTA",
  OPERADOR: "OPERADOR",
});

export const ROLE_LABELS = Object.freeze({
  [ROLES.ADMIN]: "Administrador",
  [ROLES.ANALISTA]: "Analista",
  [ROLES.OPERADOR]: "Operador",
});

// Roles de la API FastAPI -> roles de la interfaz.
// `admin_tic` todavía no tiene matriz de permisos detallada en el backend
// (sólo lectura y sin gestión de usuarios), por lo que se representa con el
// perfil de sólo lectura más cercano de la interfaz: ANALISTA.
const ROLES_BACKEND = Object.freeze({
  admin: ROLES.ADMIN,
  admin_tic: ROLES.ANALISTA,
  operator: ROLES.OPERADOR,
});

// Convierte diferentes formatos al rol oficial
export function normalizarRol(rol) {
  if (typeof rol !== "string") return null;

  const valor = rol.trim().toUpperCase();

  const equivalencias = {
    ADMIN: ROLES.ADMIN,
    ADMINISTRADOR: ROLES.ADMIN,
    ANALISTA: ROLES.ANALISTA,
    OPERADOR: ROLES.OPERADOR,
  };

  return equivalencias[valor] || null;
}

// Convierte un rol del backend al rol de la interfaz.
export function normalizarRolBackend(rol) {
  if (typeof rol !== "string") return null;

  return ROLES_BACKEND[rol.trim().toLowerCase()] || normalizarRol(rol);
}

// Elige el rol de mayor privilegio cuando el backend devuelve varios.
export function normalizarRolesBackend(roles) {
  const lista = Array.isArray(roles) ? roles : [roles];
  const prioridad = [ROLES.ADMIN, ROLES.ANALISTA, ROLES.OPERADOR];
  const normalizados = lista.map(normalizarRolBackend).filter(Boolean);

  return prioridad.find((rol) => normalizados.includes(rol)) || null;
}

export function getRoleDisplayName(rol) {
  const rolNormalizado = normalizarRol(rol);

  return ROLE_LABELS[rolNormalizado] || "Rol desconocido";
}

