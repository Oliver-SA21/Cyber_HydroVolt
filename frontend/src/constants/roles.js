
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

export function getRoleDisplayName(rol) {
  const rolNormalizado = normalizarRol(rol);

  return ROLE_LABELS[rolNormalizado] || "Rol desconocido";
}
